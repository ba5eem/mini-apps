import CryptoKit
import Foundation

/// Full Bitzy-Lattice FEC & Verified Binary Container Decoder.
/// Matches `research/color-100kb/src/fec_codec.py`:
///   LLRs -> De-Interleave -> QC-LDPC(3072,2304) -> Interleaved RS(255,239) -> SHA-256-CTR De-Whiten -> SHA-256 Verify.
public struct ContainerFECResult: Sendable {
    public let payload: Data
    public let sha256Match: Bool
    public let expectedSHA256: String
    public let actualSHA256: String
    public let ldpcBlocksTotal: Int
    public let ldpcBlocksConverged: Int
    public let rsBlocksTotal: Int
    public let rsBlocksOK: Int
    public let rsBytesCorrected: Int
    public let error: String?
}

public struct ContainerFEC: Sendable {
    public static let magic: [UInt8] = [0xB1, 0x72]
    public static let headerSize = 12
    public static let sha256Size = 32
    public static let whitenNonce = Array("Bitzy100KB-v1".utf8)

    private let ldpc = QCLDPC()
    private let rs = ReedSolomon255_239()

    public init() {}

    /// Deterministic SHA-256-CTR stream whitening matching `_whiten_stream` in `fec_codec.py`.
    public static func whitenStream(length: Int) -> [UInt8] {
        let blocks = (length + 31) / 32
        var out = [UInt8]()
        out.reserveCapacity(blocks * 32)
        for i in 0..<UInt32(blocks) {
            var input = whitenNonce
            var le = i.littleEndian
            withUnsafeBytes(of: &le) { input.append(contentsOf: $0) }
            let digest = SHA256.hash(data: input)
            out.append(contentsOf: digest)
        }
        return Array(out.prefix(length))
    }

    public static func sha256Hex(_ data: Data) -> String {
        SHA256.hash(data: data).map { String(format: "%02x", $0) }.joined()
    }

    /// Decode soft bit LLRs using an explicit permutation table (or SplitMix64 default permutation).
    public func decodeLLRs(
        _ llrs: [Float],
        targetPayloadBytes: Int,
        interleavePerm: [Int]? = nil
    ) -> ContainerFECResult {
        let containerLen = Self.headerSize + targetPayloadBytes + Self.sha256Size
        let rsBlocks = (containerLen + ReedSolomon255_239.k - 1) / ReedSolomon255_239.k
        let rsBitsLen = rsBlocks * ReedSolomon255_239.n * 8
        let nLDPC = (rsBitsLen + QCLDPC.K - 1) / QCLDPC.K
        let nCoded = nLDPC * QCLDPC.N

        var perm: [Int]
        if let customPerm = interleavePerm, customPerm.count == nCoded {
            perm = customPerm
        } else {
            var rng = SplitMix64(seed: 9001)
            perm = rng.permutation(count: nCoded)
        }

        var deint = [Float](repeating: 0, count: nCoded)
        for i in 0..<min(nCoded, llrs.count) {
            deint[perm[i]] = llrs[i]
        }

        let (infoBits, ldpcConv, _) = ldpc.decodeBatch(deint, numBlocks: nLDPC)

        // Pack MSB-first bits into bytes (matching numpy.packbits)
        let nBytes = (rsBitsLen + 7) / 8
        var rsBytes = [UInt8](repeating: 0, count: nBytes)
        for b in 0..<nBytes {
            var val: UInt8 = 0
            let base = b * 8
            for bit in 0..<8 {
                let idx = base + bit
                if idx < rsBitsLen && infoBits[idx] != 0 {
                    val |= (1 << (7 - bit))
                }
            }
            rsBytes[b] = val
        }

        let (whitened, rsTot, rsOK, rsCorr) = rs.decodeInterleaved(rsBytes, expectedLen: containerLen)
        let keystream = Self.whitenStream(length: containerLen)
        var raw = [UInt8](repeating: 0, count: containerLen)
        for i in 0..<containerLen { raw[i] = whitened[i] ^ keystream[i] }

        guard raw.count >= Self.headerSize + Self.sha256Size,
              raw[0] == Self.magic[0], raw[1] == Self.magic[1] else {
            return ContainerFECResult(
                payload: Data(), sha256Match: false, expectedSHA256: "", actualSHA256: "",
                ldpcBlocksTotal: nLDPC, ldpcBlocksConverged: ldpcConv,
                rsBlocksTotal: rsTot, rsBlocksOK: rsOK, rsBytesCorrected: rsCorr,
                error: "Invalid container magic bytes."
            )
        }

        let payloadLen = Int(UInt32(raw[4]) | (UInt32(raw[5]) << 8) | (UInt32(raw[6]) << 16) | (UInt32(raw[7]) << 24))
        guard Self.headerSize + payloadLen + Self.sha256Size <= raw.count else {
            return ContainerFECResult(
                payload: Data(), sha256Match: false, expectedSHA256: "", actualSHA256: "",
                ldpcBlocksTotal: nLDPC, ldpcBlocksConverged: ldpcConv,
                rsBlocksTotal: rsTot, rsBlocksOK: rsOK, rsBytesCorrected: rsCorr,
                error: "Invalid payload length \(payloadLen)."
            )
        }

        let payloadData = Data(raw[Self.headerSize..<(Self.headerSize + payloadLen)])
        let expectedBytes = raw[(Self.headerSize + payloadLen)..<(Self.headerSize + payloadLen + Self.sha256Size)]
        let expectedHex = expectedBytes.map { String(format: "%02x", $0) }.joined()
        let actualHex = Self.sha256Hex(payloadData)
        let match = (expectedHex == actualHex)

        return ContainerFECResult(
            payload: payloadData, sha256Match: match,
            expectedSHA256: expectedHex, actualSHA256: actualHex,
            ldpcBlocksTotal: nLDPC, ldpcBlocksConverged: ldpcConv,
            rsBlocksTotal: rsTot, rsBlocksOK: rsOK, rsBytesCorrected: rsCorr,
            error: match ? nil : "SHA-256 mismatch."
        )
    }
}
