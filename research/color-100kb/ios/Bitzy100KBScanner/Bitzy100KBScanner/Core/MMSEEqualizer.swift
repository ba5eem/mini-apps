import Accelerate
import Foundation

/// Quadrant-Blended 31-Feature 2D Spatial-Chromatic MMSE Equalizer powered by Apple Accelerate (LAPACK `dposv_`).
///
/// Features per module (31 dims):
///   - 1 bias term
///   - 3x3 spatial-chromatic neighborhood (27 terms: R, G, B at dr, dc in {-1, 0, +1})
///   - 3 quadratic radiance terms (R^2, G^2, B^2) for non-linear gamma/glare residual cancellation
///
/// Fits 4 quadrant-localized equalizers (TL, TR, BL, BR) on the 4-edge calibration ring
/// (rejecting specular-clipped modules) and bilinearly blends them across the full N x N grid.
public struct MMSEEqualizer: Sendable {
    public static let featureDim = 31

    public init() {}

    /// Build dense (N*N, 31) feature matrix from observed (N*N, 3) linear RGB module array.
    private func buildFeatures(obs: [Float], gridN N: Int) -> [Float] {
        let D = Self.featureDim
        var feats = [Float](repeating: 0, count: N * N * D)
        for r in 0..<N {
            for c in 0..<N {
                let dstBase = (r * N + c) * D
                feats[dstBase] = 1.0
                var k = 1
                for dr in -1...1 {
                    let rr = min(max(r + dr, 0), N - 1)
                    for dc in -1...1 {
                        let cc = min(max(c + dc, 0), N - 1)
                        let src = (rr * N + cc) * 3
                        feats[dstBase + k] = obs[src]
                        feats[dstBase + k + 1] = obs[src + 1]
                        feats[dstBase + k + 2] = obs[src + 2]
                        k += 3
                    }
                }
                let cSrc = (r * N + c) * 3
                let r0 = obs[cSrc], g0 = obs[cSrc + 1], b0 = obs[cSrc + 2]
                feats[dstBase + 28] = r0 * r0
                feats[dstBase + 29] = g0 * g0
                feats[dstBase + 30] = b0 * b0
            }
        }
        return feats
    }

    /// Solve (X^T X + reg * I) W = X^T Y for W (31 x 3) via double-precision Cholesky (`dposv_`).
    private func solveNormalEquations(
        feats: [Float],
        gtCal: [Float],
        indices: [Int]
    ) -> [Float] {
        let D = Self.featureDim
        let M = indices.count
        var xtx = [Double](repeating: 0, count: D * D) // column-major for LAPACK
        var xty = [Double](repeating: 0, count: D * 3) // column-major (31 x 3)

        for idx in indices {
            let fBase = idx * D
            let gBase = idx * 3
            let yr = Double(gtCal[gBase])
            let yg = Double(gtCal[gBase + 1])
            let yb = Double(gtCal[gBase + 2])

            for i in 0..<D {
                let fi = Double(feats[fBase + i])
                xty[i] += fi * yr
                xty[D + i] += fi * yg
                xty[2 * D + i] += fi * yb
                for j in i..<D {
                    xtx[j * D + i] += fi * Double(feats[fBase + j])
                }
            }
        }
        // Symmetrize and add ridge regularization (except bias term 0)
        let reg = 1e-4 * Double(M)
        for i in 0..<D {
            if i > 0 { xtx[i * D + i] += reg }
            for j in (i + 1)..<D {
                xtx[i * D + j] = xtx[j * D + i]
            }
        }

        var uplo: Int8 = Int8(UnicodeScalar("U").value)
        var n = __CLPK_integer(D)
        var nrhs = __CLPK_integer(3)
        var lda = __CLPK_integer(D)
        var ldb = __CLPK_integer(D)
        var info: __CLPK_integer = 0

        dposv_(&uplo, &n, &nrhs, &xtx, &lda, &xty, &ldb, &info)

        // Return row-major W (31 x 3) in Float32
        var W = [Float](repeating: 0, count: D * 3)
        for i in 0..<D {
            W[i * 3] = Float(xty[i])
            W[i * 3 + 1] = Float(xty[D + i])
            W[i * 3 + 2] = Float(xty[2 * D + i])
        }
        return W
    }

    /// Apply Quadrant-Blended 31-feature 2D MMSE equalizer to observed (N*N, 3) modules.
    /// Returns (equalizedRGB, sigmaRGB_3, snrDB_3).
    public func equalize(
        obs: [Float],
        gtCal: [Float],
        zones: [UInt8],
        gridN N: Int,
        quadrantBlend: Bool = true
    ) -> (est: [Float], sigmaRGB: [Float], snrDB: [Float]) {
        let D = Self.featureDim
        let feats = buildFeatures(obs: obs, gridN: N)

        var cleanCal: [Int] = []
        cleanCal.reserveCapacity(N * 32)
        for idx in 0..<(N * N) where zones[idx] == 1 {
            let b = idx * 3
            let clipped = obs[b] > 0.96 && obs[b + 1] > 0.96 && obs[b + 2] > 0.96
            if !clipped { cleanCal.append(idx) }
        }
        if cleanCal.count < 200 {
            cleanCal = (0..<(N * N)).filter { zones[$0] == 1 }
        }

        let wGlobal = solveNormalEquations(feats: feats, gtCal: gtCal, indices: cleanCal)
        var est = [Float](repeating: 0, count: N * N * 3)

        if !quadrantBlend {
            // Fast Accelerate SGEMM: (N*N x 31) * (31 x 3) -> (N*N x 3)
            vDSP_mmul(feats, 1, wGlobal, 1, &est, 1, vDSP_Length(N * N), 3, vDSP_Length(D))
        } else {
            let mid = N / 2
            var qIdx = [[Int]](repeating: [], count: 4)
            for idx in cleanCal {
                let r = idx / N
                let c = idx % N
                let q = (r >= mid ? 2 : 0) + (c >= mid ? 1 : 0)
                qIdx[q].append(idx)
            }
            let wQ: [[Float]] = qIdx.map { $0.count >= 300 ? solveNormalEquations(feats: feats, gtCal: gtCal, indices: $0) : wGlobal }
            var estQ = [[Float]](repeating: [Float](repeating: 0, count: N * N * 3), count: 4)
            for q in 0..<4 {
                vDSP_mmul(feats, 1, wQ[q], 1, &estQ[q], 1, vDSP_Length(N * N), 3, vDSP_Length(D))
            }
            let invN = 1.0 / Float(max(1, N - 1))
            for r in 0..<N {
                let ry = min(max((Float(r) * invN - 0.25) / 0.5, 0.0), 1.0)
                let wy0 = 1.0 - ry
                for c in 0..<N {
                    let rx = min(max((Float(c) * invN - 0.25) / 0.5, 0.0), 1.0)
                    let wx0 = 1.0 - rx
                    let w00 = wy0 * wx0
                    let w01 = wy0 * rx
                    let w10 = ry * wx0
                    let w11 = ry * rx
                    let b = (r * N + c) * 3
                    for ch in 0..<3 {
                        est[b + ch] = w00 * estQ[0][b + ch] + w01 * estQ[1][b + ch] + w10 * estQ[2][b + ch] + w11 * estQ[3][b + ch]
                    }
                }
            }
        }

        // Measure empirical residual noise std on clean calibration modules
        var sumSq = [Double](repeating: 0, count: 3)
        for idx in cleanCal {
            let b = idx * 3
            for ch in 0..<3 {
                let diff = Double(est[b + ch] - gtCal[b + ch])
                sumSq[ch] += diff * diff
            }
        }
        let invM = 1.0 / Double(max(1, cleanCal.count))
        let sigmaRGB = sumSq.map { max(0.015, Float(sqrt($0 * invM))) }
        let sigVar = Double(0.92 * 0.92 / 12.0)
        let snrDB = sigmaRGB.map { s in
            Float(10.0 * log10(sigVar / max(1e-9, Double(s) * Double(s))))
        }
        return (est, sigmaRGB, snrDB)
    }

    /// Convert equalized linear RGB data modules into calibrated soft bit LLRs (positive => bit 0).
    public func demapLLRs(
        est: [Float],
        obs: [Float],
        zones: [UInt8],
        sigmaRGB: [Float],
        constellation: LatticeConstellation
    ) -> [Float] {
        let bMod = constellation.bitsPerModule
        let levels = [constellation.redLevels, constellation.greenLevels, constellation.blueLevels]
        let inv2v = sigmaRGB.map { s -> Float in
            let cs = max(0.02, s)
            return 1.0 / (2.0 * cs * cs)
        }

        var llrs = [Float]()
        llrs.reserveCapacity(zones.count * bMod)

        @inline(__always)
        func logAddExp(_ a: Float, _ b: Float) -> Float {
            let m = max(a, b)
            return m + logf(expf(a - m) + expf(b - m))
        }

        for idx in 0..<zones.count where zones[idx] == 2 {
            let b = idx * 3
            let clipped = obs[b] > 0.96 && obs[b + 1] > 0.96 && obs[b + 2] > 0.96
            let eScale: Float = clipped ? 0.05 : 1.0

            for ch in 0..<3 {
                let x = est[b + ch]
                let lv = levels[ch]
                let k = inv2v[ch]
                if lv.count == 2 {
                    let d0 = x - lv[0]
                    let d1 = x - lv[1]
                    let l = ((d1 * d1) - (d0 * d0)) * k * eScale
                    llrs.append(min(max(l, -20.0), 20.0))
                } else {
                    let d0 = -((x - lv[0]) * (x - lv[0])) * k
                    let d1 = -((x - lv[1]) * (x - lv[1])) * k
                    let d2 = -((x - lv[2]) * (x - lv[2])) * k
                    let d3 = -((x - lv[3]) * (x - lv[3])) * k
                    let l0 = (logAddExp(d0, d1) - logAddExp(d2, d3)) * eScale
                    let l1 = (logAddExp(d0, d3) - logAddExp(d1, d2)) * eScale
                    llrs.append(min(max(l0, -20.0), 20.0))
                    llrs.append(min(max(l1, -20.0), 20.0))
                }
            }
        }
        return llrs
    }
}
