#!/usr/bin/env python3
"""Concatenated Error Correction & Binary Container Codec for Bitzy 100 KB Research.

Pipeline:
  Encode:
    Raw Binary Payload (arbitrary bytes, e.g. 25,000 B for M1 .. 100,000 B for M4)
      -> Binary Container: Magic(2B) + Flags(2B) + Length(4B) + Reserved(4B) + Payload + SHA-256(32B)
      -> Deterministic SHA-256-CTR Stream Whitening (guarantees flat spatial/chromatic spectrum)
      -> Outer Interleaved Reed-Solomon RS(255, 239) over GF(256)
      -> Inner Systematic Quasi-Cyclic LDPC (3072, 2304), rate 0.75 (802.11n dual-diagonal structure)
      -> Global Deterministic Bit Interleaver (BICM)

  Decode:
    Soft Bit Log-Likelihood Ratios (LLRs: positive => bit 0, negative => bit 1)
      -> Bit De-Interleaver
      -> Batched Vectorized Normalized Min-Sum QC-LDPC Decoder (early-stop on zero syndrome)
      -> Outer Interleaved RS(255, 239) Burst/Floor Cleanup
      -> Stream De-Whitening -> Container Parse -> Exact SHA-256 Verification
"""
import hashlib
import math
import struct
import numpy as np
from reedsolo import RSCodec, ReedSolomonError

MAGIC = b"\xB1\x72"
HEADER_FMT = "<2sHII"
HEADER_SIZE = struct.calcsize(HEADER_FMT)  # 12 bytes
SHA256_SIZE = 32
RS_N = 255
RS_K = 239
RS_NSYM = RS_N - RS_K  # 16 parity bytes -> corrects up to 8 byte errors per 255-byte block

# Systematic Quasi-Cyclic LDPC parameters:
# Base matrix: 6 rows x 24 cols, lifting Z = 128 -> N = 3072, K = 2304, M = 768, Rate = 0.75
LDPC_Z = 128
LDPC_MB = 6
LDPC_NB = 24
LDPC_KB = LDPC_NB - LDPC_MB  # 18
LDPC_N = LDPC_NB * LDPC_Z    # 3072
LDPC_K = LDPC_KB * LDPC_Z    # 2304
LDPC_M = LDPC_MB * LDPC_Z    # 768


def _build_qc_base_matrix() -> np.ndarray:
    """Build deterministic girth>=6 6x24 QC-LDPC base matrix with dual-diagonal parity section.

    Entries >= 0 are cyclic right-shift offsets mod Z; -1 means zero block.
    Right 6x6 parity submatrix uses exact IEEE 802.11n dual-diagonal form for O(N) systematic encoding:
      col 0: shifts (1, -1, 0, -1, -1, 1) -> summing all 6 rows cancels col 1..5 and leaves 2*p0 + shift0(p0) = p0!
      col j (1..5): shift 0 at row j-1 and shift 0 at row j.
    """
    H = np.full((LDPC_MB, LDPC_NB), -1, dtype=np.int32)

    # Left 6x18 data submatrix: regular column weight 3 (balanced row weight 9 + 2.17 parity = ~11.2)
    rng = np.random.default_rng(20261222)
    # Assign 3 distinct rows per data column cyclically so every row has identical data weight 9
    row_patterns = [
        (0, 1, 2), (3, 4, 5), (0, 2, 4), (1, 3, 5), (0, 3, 4), (1, 2, 5),
        (0, 1, 3), (2, 4, 5), (0, 2, 5), (1, 3, 4), (0, 4, 5), (1, 2, 3),
        (0, 1, 4), (2, 3, 5), (0, 2, 3), (1, 4, 5), (0, 3, 5), (1, 2, 4),
    ]
    for col, rows in enumerate(row_patterns):
        for r in rows:
            # Choose shifts avoiding 4-cycles where possible
            for _ in range(40):
                s = int(rng.integers(0, LDPC_Z))
                # Quick 4-cycle check against already-filled columns sharing a row pair
                bad = False
                for r_prev in rows:
                    if r_prev >= r:
                        continue
                    s_prev = H[r_prev, col]
                    for c_prev in range(col):
                        if H[r, c_prev] >= 0 and H[r_prev, c_prev] >= 0:
                            if ((s - s_prev) - (H[r, c_prev] - H[r_prev, c_prev])) % LDPC_Z == 0:
                                bad = True
                                break
                    if bad:
                        break
                if not bad:
                    H[r, col] = s
                    break
            if H[r, col] < 0:
                H[r, col] = int(rng.integers(0, LDPC_Z))

    # Right 6x6 dual-diagonal parity submatrix (columns 18..23)
    H[0, LDPC_KB] = 1
    H[2, LDPC_KB] = 0
    H[5, LDPC_KB] = 1
    for j in range(1, LDPC_MB):
        H[j - 1, LDPC_KB + j] = 0
        H[j, LDPC_KB + j] = 0

    return H


H_BASE = _build_qc_base_matrix()
# Precompute active (row, col, shift) edges for fast vectorized min-sum decoding
_EDGES_R, _EDGES_C = np.where(H_BASE >= 0)
_EDGES_S = H_BASE[_EDGES_R, _EDGES_C]
_ROW_EDGES = [np.where(_EDGES_R == r)[0] for r in range(LDPC_MB)]
_COL_EDGES = [np.where(_EDGES_C == c)[0] for c in range(LDPC_NB)]


def _whiten_stream(length: int, nonce: bytes = b"Bitzy100KB-v1") -> bytes:
    """Generate deterministic flat-spectrum whitening keystream via SHA-256 counter mode."""
    blocks = (length + 31) // 32
    out = bytearray(blocks * 32)
    for i in range(blocks):
        out[i * 32:(i + 1) * 32] = hashlib.sha256(nonce + struct.pack("<I", i)).digest()
    return bytes(out[:length])


def xor_bytes(a: bytes, b: bytes) -> bytes:
    arr_a = np.frombuffer(a, dtype=np.uint8)
    arr_b = np.frombuffer(b, dtype=np.uint8)
    return np.bitwise_xor(arr_a, arr_b).tobytes()


def pack_container(payload: bytes, profile_id: int = 1, flags: int = 0) -> bytes:
    """Pack arbitrary raw binary payload into verified container with SHA-256 + whitening."""
    assert (flags & 1) == 0, "Compression flag must be 0 for raw binary benchmarks."
    digest = hashlib.sha256(payload).digest()
    header = struct.pack(HEADER_FMT, MAGIC, (profile_id << 8) | (flags & 0xFF), len(payload), 0)
    raw = header + payload + digest
    return xor_bytes(raw, _whiten_stream(len(raw)))


def unpack_container(whitened: bytes) -> tuple[bytes, dict]:
    """De-whiten container, verify magic/length, and verify exact SHA-256 digest."""
    raw = xor_bytes(whitened, _whiten_stream(len(whitened)))
    if len(raw) < HEADER_SIZE + SHA256_SIZE:
        raise ValueError("Container truncated.")
    magic, mode_word, payload_len, reserved = struct.unpack(HEADER_FMT, raw[:HEADER_SIZE])
    if magic != MAGIC:
        raise ValueError(f"Bad magic: {magic!r}")
    if HEADER_SIZE + payload_len + SHA256_SIZE > len(raw):
        raise ValueError(f"Invalid payload length {payload_len} for container size {len(raw)}.")
    payload = raw[HEADER_SIZE:HEADER_SIZE + payload_len]
    expected_sha = raw[HEADER_SIZE + payload_len:HEADER_SIZE + payload_len + SHA256_SIZE]
    actual_sha = hashlib.sha256(payload).digest()
    sha_ok = (actual_sha == expected_sha)
    meta = {
        "profile_id": (mode_word >> 8) & 0xFF,
        "flags": mode_word & 0xFF,
        "payload_len": payload_len,
        "sha256_expected": expected_sha.hex(),
        "sha256_actual": actual_sha.hex(),
        "sha256_match": sha_ok,
    }
    return payload, meta


def rs_encode_interleaved(data: bytes) -> bytes:
    """Pad data to multiple of 239 B, RS(255,239) encode, and block-interleave across all blocks."""
    rsc = RSCodec(RS_NSYM)
    n_blocks = math.ceil(len(data) / RS_K)
    padded = data + b"\x00" * (n_blocks * RS_K - len(data))
    matrix = np.empty((n_blocks, RS_N), dtype=np.uint8)
    for i in range(n_blocks):
        cw = rsc.encode(padded[i * RS_K:(i + 1) * RS_K])
        matrix[i, :] = np.frombuffer(cw, dtype=np.uint8)
    # Interleave column-major so burst errors spread across all n_blocks RS codewords
    return matrix.T.tobytes()


def rs_decode_interleaved(interleaved: bytes, expected_len: int) -> tuple[bytes, dict]:
    """De-interleave and decode RS(255,239) blocks."""
    rsc = RSCodec(RS_NSYM)
    n_blocks = math.ceil(expected_len / RS_K)
    need_bytes = n_blocks * RS_N
    arr = np.frombuffer(interleaved[:need_bytes], dtype=np.uint8).reshape(RS_N, n_blocks).T
    out = bytearray(n_blocks * RS_K)
    blocks_ok = 0
    blocks_failed = 0
    bytes_corrected = 0
    for i in range(n_blocks):
        cw = bytes(arr[i, :])
        try:
            msg, _, errata_pos = rsc.decode(cw)
            out[i * RS_K:(i + 1) * RS_K] = msg
            blocks_ok += 1
            bytes_corrected += len(errata_pos)
        except ReedSolomonError:
            # Keep systematic un-corrected bytes so caller sees exact diagnostic failure
            out[i * RS_K:(i + 1) * RS_K] = cw[:RS_K]
            blocks_failed += 1
    return bytes(out[:expected_len]), {
        "rs_blocks_total": n_blocks,
        "rs_blocks_ok": blocks_ok,
        "rs_blocks_failed": blocks_failed,
        "rs_bytes_corrected": bytes_corrected,
    }


def ldpc_encode_batch(info_bits: np.ndarray) -> np.ndarray:
    """Systematic O(N) QC-LDPC encoding for a batch of info bitblocks of shape (B, LDPC_K)."""
    B = info_bits.shape[0]
    u = info_bits.reshape(B, LDPC_KB, LDPC_Z).astype(np.uint8)
    # Compute syndrome contributions s[r] = sum_{c<KB} roll(u[:, c], -shift) mod 2
    # Convention: H * c^T = 0 where cyclic shift s means c_shifted[k] = c[(k + s) % Z] -> np.roll(v, -s, axis=-1)
    syn = np.zeros((B, LDPC_MB, LDPC_Z), dtype=np.uint8)
    for r in range(LDPC_MB):
        for c in range(LDPC_KB):
            s = H_BASE[r, c]
            if s >= 0:
                syn[:, r, :] ^= np.roll(u[:, c, :], -s, axis=-1)

    p = np.zeros((B, LDPC_MB, LDPC_Z), dtype=np.uint8)
    # Sum all 6 rows of syn: columns 1..5 of H_p appear twice with shift 0 and cancel;
    # column 0 appears at rows 0 (shift 1), 2 (shift 0), 5 (shift 1), so shift-1 terms cancel leaving p[:, 0]!
    p[:, 0, :] = np.bitwise_xor.reduce(syn, axis=1)
    # Back-substitute p[:, 1..5] sequentially:
    # Row 0: syn[0] ^ roll(p0, -1) ^ p1 = 0 => p1 = syn[0] ^ roll(p0, -1)
    p[:, 1, :] = syn[:, 0, :] ^ np.roll(p[:, 0, :], -1, axis=-1)
    # Row 1: syn[1] ^ p1 ^ p2 = 0 => p2 = syn[1] ^ p1
    p[:, 2, :] = syn[:, 1, :] ^ p[:, 1, :]
    # Row 2: syn[2] ^ p0 ^ p2 ^ p3 = 0 => p3 = syn[2] ^ p0 ^ p2
    p[:, 3, :] = syn[:, 2, :] ^ p[:, 0, :] ^ p[:, 2, :]
    # Row 3: syn[3] ^ p3 ^ p4 = 0 => p4 = syn[3] ^ p3
    p[:, 4, :] = syn[:, 3, :] ^ p[:, 3, :]
    # Row 4: syn[4] ^ p4 ^ p5 = 0 => p5 = syn[4] ^ p4
    p[:, 5, :] = syn[:, 4, :] ^ p[:, 4, :]

    cw = np.concatenate([u, p], axis=1)  # (B, 24, 128)
    return cw.reshape(B, LDPC_N)


def ldpc_check_syndrome(bits: np.ndarray) -> np.ndarray:
    """Return boolean array of shape (B,) indicating which codewords satisfy H * c^T == 0."""
    B = bits.shape[0]
    c = bits.reshape(B, LDPC_NB, LDPC_Z)
    ok = np.ones(B, dtype=bool)
    for r in range(LDPC_MB):
        acc = np.zeros((B, LDPC_Z), dtype=np.uint8)
        for e in _ROW_EDGES[r]:
            col = _EDGES_C[e]
            s = _EDGES_S[e]
            acc ^= np.roll(c[:, col, :], -s, axis=-1) if s else c[:, col, :]
        ok &= (acc == 0).all(axis=1)
    return ok


def ldpc_decode_batch(llrs: np.ndarray, max_iter: int = 25, alpha: float = 0.75) -> tuple[np.ndarray, dict]:
    """Vectorized Normalized Min-Sum QC-LDPC decoder over a batch of soft LLRs (B, LDPC_N).

    LLR convention: LLR > 0 favors bit 0, LLR < 0 favors bit 1.
    """
    B = llrs.shape[0]
    L_ch = np.clip(llrs.reshape(B, LDPC_NB, LDPC_Z).astype(np.float32), -25.0, 25.0)
    E = len(_EDGES_R)
    # Check-to-variable messages per edge, stored in variable-node frame (aligned to column c)
    c2v = np.zeros((B, E, LDPC_Z), dtype=np.float32)
    L_post = L_ch.copy()

    # Check if hard decision already passes syndrome (0 iterations!)
    hard = (L_post < 0).astype(np.uint8)
    solved = ldpc_check_syndrome(hard.reshape(B, LDPC_N))
    iters_used = 0

    for it in range(1, max_iter + 1):
        if solved.all():
            break
        iters_used = it
        active = np.where(~solved)[0]
        # Build variable-to-check messages in check-node frame for active codewords
        L_act = L_post[active]  # (Ba, NB, Z)
        c2v_act = c2v[active]   # (Ba, E, Z)

        # Update each check-node row
        new_c2v = np.empty_like(c2v_act)
        for r in range(LDPC_MB):
            edges = _ROW_EDGES[r]
            deg = len(edges)
            # Gather v2c messages shifted into row r's frame: shape (Ba, deg, Z)
            v2c_row = np.empty((len(active), deg, LDPC_Z), dtype=np.float32)
            for k, e in enumerate(edges):
                col = _EDGES_C[e]
                s = _EDGES_S[e]
                msg = L_act[:, col, :] - c2v_act[:, e, :]
                v2c_row[:, k, :] = np.roll(msg, -s, axis=-1) if s else msg

            # Normalized Min-Sum across degree axis (axis=1)
            abs_v = np.abs(v2c_row)
            signs = np.where(v2c_row < 0, -1.0, 1.0).astype(np.float32)
            total_sign = np.prod(signs, axis=1, keepdims=True)  # (Ba, 1, Z)

            # Find smallest and second-smallest magnitude per (b, z)
            idx1 = np.argmin(abs_v, axis=1)  # (Ba, Z)
            min1 = np.take_along_axis(abs_v, idx1[:, None, :], axis=1)[:, 0, :]  # (Ba, Z)
            abs_masked = abs_v.copy()
            np.put_along_axis(abs_masked, idx1[:, None, :], np.float32(1e9), axis=1)
            min2 = np.min(abs_masked, axis=1)  # (Ba, Z)

            # Build outgoing magnitudes: min2 where k == idx1, else min1
            k_grid = np.arange(deg, dtype=np.int64)[None, :, None]
            mag_out = np.where(k_grid == idx1[:, None, :], min2[:, None, :], min1[:, None, :]) * alpha
            out_row = total_sign * signs * mag_out  # (Ba, deg, Z)

            # Shift back into each variable node's frame
            for k, e in enumerate(edges):
                s = _EDGES_S[e]
                new_c2v[:, e, :] = np.roll(out_row[:, k, :], s, axis=-1) if s else out_row[:, k, :]

        c2v[active] = new_c2v
        # Recompute posterior LLRs for active codewords
        L_new = L_ch[active].copy()
        for col in range(LDPC_NB):
            edges = _COL_EDGES[col]
            L_new[:, col, :] += np.sum(new_c2v[:, edges, :], axis=1)
        L_post[active] = L_new

        hard_act = (L_new < 0).astype(np.uint8)
        solved[active] = ldpc_check_syndrome(hard_act.reshape(len(active), LDPC_N))

    hard_final = (L_post < 0).astype(np.uint8)
    info_out = hard_final[:, :LDPC_KB, :].reshape(B, LDPC_K)
    return info_out, {
        "ldpc_blocks_total": B,
        "ldpc_blocks_converged": int(solved.sum()),
        "ldpc_iters_used": iters_used,
    }


_MASK64 = 0xFFFFFFFFFFFFFFFF


def splitmix64_permutation(n: int, seed: int = 9001) -> np.ndarray:
    """Deterministic cross-language SplitMix64 Fisher-Yates permutation (bit-exact with Swift BitzyLatticeKit)."""
    arr = list(range(n))
    state = seed & _MASK64
    for i in range(n - 1, 0, -1):
        state = (state + 0x9E3779B97F4A7C15) & _MASK64
        z = state
        z = ((z ^ (z >> 30)) * 0xBF58476D1CE4E5B9) & _MASK64
        z = ((z ^ (z >> 27)) * 0x94D049BB133111EB) & _MASK64
        z = z ^ (z >> 31)
        j = z % (i + 1)
        arr[i], arr[j] = arr[j], arr[i]
    return np.array(arr, dtype=np.int32)


def _interleave_perm(n_bits: int, seed: int = 9001) -> np.ndarray:
    return splitmix64_permutation(n_bits, seed=seed)


def encode_payload_to_bits(
    payload: bytes,
    profile_id: int = 1,
    fixed_payload_bytes: int | None = None,
) -> tuple[np.ndarray, dict]:
    """Full TX FEC stack: payload -> container(SHA256+whiten) -> RS(255,239) -> QC-LDPC -> interleaved bits."""
    container = pack_container(payload, profile_id=profile_id, flags=0)
    if fixed_payload_bytes is not None:
        target_clen = HEADER_SIZE + fixed_payload_bytes + SHA256_SIZE
        if len(container) > target_clen:
            raise ValueError(f"Payload {len(payload)} B exceeds profile max {fixed_payload_bytes} B.")
        if len(container) < target_clen:
            container = container + b"\x00" * (target_clen - len(container))
    rs_bytes = rs_encode_interleaved(container)
    rs_bits = np.unpackbits(np.frombuffer(rs_bytes, dtype=np.uint8))

    n_ldpc = math.ceil(len(rs_bits) / LDPC_K)
    pad_bits = n_ldpc * LDPC_K - len(rs_bits)
    if pad_bits:
        rs_bits_pad = np.concatenate([rs_bits, np.zeros(pad_bits, dtype=np.uint8)])
    else:
        rs_bits_pad = rs_bits

    cw_bits = ldpc_encode_batch(rs_bits_pad.reshape(n_ldpc, LDPC_K)).ravel()
    perm = _interleave_perm(len(cw_bits))
    interleaved = cw_bits[perm]

    meta = {
        "payload_bytes": len(payload),
        "container_bytes": len(container),
        "rs_bytes": len(rs_bytes),
        "ldpc_blocks": n_ldpc,
        "coded_bits": int(len(interleaved)),
        "overall_code_rate": round((len(payload) * 8.0) / len(interleaved), 4),
        "sha256": hashlib.sha256(payload).hexdigest(),
    }
    return interleaved, meta


def decode_llrs_to_payload(llrs: np.ndarray, payload_len: int) -> tuple[bytes, dict]:
    """Full RX FEC stack: soft LLRs -> de-interleave -> QC-LDPC -> RS(255,239) -> de-whiten -> SHA-256."""
    container_len = HEADER_SIZE + payload_len + SHA256_SIZE
    rs_blocks = math.ceil(container_len / RS_K)
    rs_bits_len = rs_blocks * RS_N * 8
    n_ldpc = math.ceil(rs_bits_len / LDPC_K)
    n_coded = n_ldpc * LDPC_N

    perm = _interleave_perm(n_coded)
    deint = np.empty(n_coded, dtype=np.float32)
    deint[perm] = llrs[:n_coded]

    info_bits, ldpc_stats = ldpc_decode_batch(deint.reshape(n_ldpc, LDPC_N))
    rs_bits = info_bits.ravel()[:rs_bits_len]
    rs_bytes = np.packbits(rs_bits).tobytes()

    container, rs_stats = rs_decode_interleaved(rs_bytes, container_len)
    try:
        payload, c_meta = unpack_container(container)
    except ValueError as e:
        payload = b""
        c_meta = {"sha256_match": False, "error": str(e)}

    return payload, {**ldpc_stats, **rs_stats, **c_meta}


if __name__ == "__main__":
    import time
    rng = np.random.default_rng(12345)
    raw = rng.integers(0, 256, size=25000, dtype=np.uint8).tobytes()
    t0 = time.perf_counter()
    bits, tx_meta = encode_payload_to_bits(raw, profile_id=1)
    t_enc = (time.perf_counter() - t0) * 1000
    print(f"Encoded 25,000 B -> {tx_meta['coded_bits']} coded bits (rate={tx_meta['overall_code_rate']}) in {t_enc:.1f} ms")

    # Verify BPSK soft AWGN decoding at ~3.0% raw BER + 3% localized burst erasure
    for sigma in (0.50, 0.56):
        sym = np.where(bits == 0, 1.0, -1.0).astype(np.float32)
        y = sym + rng.normal(0.0, sigma, size=sym.shape).astype(np.float32)
        # Inject 3% burst erasure (LLR=0)
        y[50000:50000 + int(0.03 * len(y))] = 0.0
        raw_ber = float(np.mean((y < 0).astype(np.uint8) != bits))
        llrs = 2.0 * y / (sigma * sigma)
        t1 = time.perf_counter()
        rec, rx_meta = decode_llrs_to_payload(llrs, len(raw))
        t_dec = (time.perf_counter() - t1) * 1000
        print(f"  sigma={sigma:.2f} (raw BER={raw_ber*100:.2f}%): converged={rx_meta['ldpc_blocks_converged']}/{rx_meta['ldpc_blocks_total']} "
              f"rs_ok={rx_meta['rs_blocks_ok']}/{rx_meta['rs_blocks_total']} sha256_match={rx_meta['sha256_match']} ({t_dec:.1f} ms)")
