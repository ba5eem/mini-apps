import Accelerate
import CoreGraphics
import Foundation

/// 3x3 Projective Homography & Bayer-Direct Super-Sampled Module Integrator (Milestone M5).
///
/// Maps refined module coordinates directly through H_init^{-1} onto native un-demosaiced
/// 12-bit/16-bit RGGB Bayer sensor planes (R, G1, G2, B) — matching `_extract_modules_bayer_direct`
/// in `bitzy_lattice.py` with zero demosaicing colour-fringing and zero double-warp blur.
public struct OpticalGeometry: Sendable {
    public struct Point2D: Sendable {
        public var x: Double
        public var y: Double
        public init(x: Double, y: Double) { self.x = x; self.y = y }
    }

    public init() {}

    /// Solve 3x3 projective homography mapping 4 source points -> 4 destination points (DLT + LAPACK `dgesv_`).
    public func solveHomography(src: [Point2D], dst: [Point2D]) -> [Double] {
        precondition(src.count == 4 && dst.count == 4)
        var A = [Double](repeating: 0, count: 64) // 8x8 column-major
        var b = [Double](repeating: 0, count: 8)
        for i in 0..<4 {
            let x = src[i].x, y = src[i].y
            let u = dst[i].x, v = dst[i].y
            let r0 = 2 * i
            let r1 = 2 * i + 1
            // Row r0: [x, y, 1, 0, 0, 0, -u*x, -u*y] * h = u
            A[0 * 8 + r0] = x; A[1 * 8 + r0] = y; A[2 * 8 + r0] = 1
            A[6 * 8 + r0] = -u * x; A[7 * 8 + r0] = -u * y
            b[r0] = u
            // Row r1: [0, 0, 0, x, y, 1, -v*x, -v*y] * h = v
            A[3 * 8 + r1] = x; A[4 * 8 + r1] = y; A[5 * 8 + r1] = 1
            A[6 * 8 + r1] = -v * x; A[7 * 8 + r1] = -v * y
            b[r1] = v
        }
        var n = __CLPK_integer(8)
        var nrhs = __CLPK_integer(1)
        var lda = __CLPK_integer(8)
        var ldb = __CLPK_integer(8)
        var ipiv = [__CLPK_integer](repeating: 0, count: 8)
        var info: __CLPK_integer = 0
        dgesv_(&n, &nrhs, &A, &lda, &ipiv, &b, &ldb, &info)
        return [b[0], b[1], b[2], b[3], b[4], b[5], b[6], b[7], 1.0]
    }

    /// Invert a 3x3 row-major matrix.
    public func invert3x3(_ H: [Double]) -> [Double] {
        let a = H[0], b = H[1], c = H[2]
        let d = H[3], e = H[4], f = H[5]
        let g = H[6], h = H[7], i = H[8]
        let c00 = e * i - f * h, c01 = -(d * i - f * g), c02 = d * h - e * g
        let c10 = -(b * i - c * h), c11 = a * i - c * g, c12 = -(a * h - b * g)
        let c20 = b * f - c * e, c21 = -(a * f - c * d), c22 = a * e - b * d
        let det = a * c00 + b * c01 + c * c02
        let invDet = 1.0 / det
        return [
            c00 * invDet, c10 * invDet, c20 * invDet,
            c01 * invDet, c11 * invDet, c21 * invDet,
            c02 * invDet, c12 * invDet, c22 * invDet,
        ]
    }

    /// Bilinear sample of a 2D Float32 plane with edge clamping.
    @inline(__always)
    private func sampleBilinear(_ plane: [Float], width: Int, height: Int, x: Float, y: Float) -> Float {
        let cx = min(max(x, 0), Float(width - 1))
        let cy = min(max(y, 0), Float(height - 1))
        let x0 = Int(cx), y0 = Int(cy)
        let x1 = min(x0 + 1, width - 1)
        let y1 = min(y0 + 1, height - 1)
        let fx = cx - Float(x0)
        let fy = cy - Float(y0)
        let v00 = plane[y0 * width + x0]
        let v01 = plane[y0 * width + x1]
        let v10 = plane[y1 * width + x0]
        let v11 = plane[y1 * width + x1]
        return (1 - fy) * ((1 - fx) * v00 + fx * v01) + fy * ((1 - fx) * v10 + fx * v11)
    }

    /// Bayer-direct super-sampled module readout from a 2D RGGB Bayer sensor array (Float32 in [0, 1]).
    /// Returns flattened (N * N * 3) linear RGB observations.
    public func extractModulesBayerDirect(
        bayerRGGB: [Float],
        width: Int,
        height: Int,
        Hinv: [Double],
        gridN N: Int,
        dxMod: [Float],
        dyMod: [Float]
    ) -> [Float] {
        let hw = width / 2
        let hh = height / 2
        var rPlane = [Float](repeating: 0, count: hw * hh)
        var g1Plane = [Float](repeating: 0, count: hw * hh)
        var g2Plane = [Float](repeating: 0, count: hw * hh)
        var bPlane = [Float](repeating: 0, count: hw * hh)

        for y in 0..<hh {
            let rowE = (2 * y) * width
            let rowO = (2 * y + 1) * width
            let dst = y * hw
            for x in 0..<hw {
                let xe = 2 * x
                rPlane[dst + x] = bayerRGGB[rowE + xe]
                g1Plane[dst + x] = bayerRGGB[rowE + xe + 1]
                g2Plane[dst + x] = bayerRGGB[rowO + xe]
                bPlane[dst + x] = bayerRGGB[rowO + xe + 1]
            }
        }

        let S = Double(LatticeProfile.canonScale)
        let padPx = Double(LatticeProfile.canonPad) * S
        let taps: [Double] = [-0.18 * S, 0.18 * S]
        var obs = [Float](repeating: 0, count: N * N * 3)

        DispatchQueue.concurrentPerform(iterations: N) { r in
            for c in 0..<N {
                let idx = r * N + c
                let cx0 = (Double(c) + 0.5 + Double(dxMod[idx])) * S + padPx
                let cy0 = (Double(r) + 0.5 + Double(dyMod[idx])) * S + padPx
                var accR: Float = 0, accG: Float = 0, accB: Float = 0

                for oy in taps {
                    for ox in taps {
                        let X = cx0 + ox
                        let Y = cy0 + oy
                        let w = Hinv[6] * X + Hinv[7] * Y + Hinv[8]
                        let u = Float((Hinv[0] * X + Hinv[1] * Y + Hinv[2]) / w)
                        let v = Float((Hinv[3] * X + Hinv[4] * Y + Hinv[5]) / w)

                        let ue = u * 0.5, ve = v * 0.5
                        let uo = (u - 1.0) * 0.5, vo = (v - 1.0) * 0.5

                        accR += sampleBilinear(rPlane, width: hw, height: hh, x: ue, y: ve)
                        let g1 = sampleBilinear(g1Plane, width: hw, height: hh, x: uo, y: ve)
                        let g2 = sampleBilinear(g2Plane, width: hw, height: hh, x: ue, y: vo)
                        accG += 0.5 * (g1 + g2)
                        accB += sampleBilinear(bPlane, width: hw, height: hh, x: uo, y: vo)
                    }
                }
                let base = idx * 3
                obs[base] = accR * 0.25
                obs[base + 1] = accG * 0.25
                obs[base + 2] = accB * 0.25
            }
        }
        return obs
    }

    /// Direct super-sampled linear RGB module readout (for PNG / JPEG / BGRA inputs).
    public func extractModulesLinearRGB(
        linearRGB: [Float],
        width: Int,
        height: Int,
        Hinv: [Double],
        gridN N: Int,
        dxMod: [Float],
        dyMod: [Float]
    ) -> [Float] {
        let S = Double(LatticeProfile.canonScale)
        let padPx = Double(LatticeProfile.canonPad) * S
        let taps: [Double] = [-0.18 * S, 0.18 * S]
        var obs = [Float](repeating: 0, count: N * N * 3)

        @inline(__always)
        func sampleRGB(_ x: Float, _ y: Float) -> (Float, Float, Float) {
            let cx = min(max(x, 0), Float(width - 1))
            let cy = min(max(y, 0), Float(height - 1))
            let x0 = Int(cx), y0 = Int(cy)
            let x1 = min(x0 + 1, width - 1)
            let y1 = min(y0 + 1, height - 1)
            let fx = cx - Float(x0), fy = cy - Float(y0)
            let w00 = (1 - fy) * (1 - fx), w01 = (1 - fy) * fx
            let w10 = fy * (1 - fx), w11 = fy * fx
            let i00 = (y0 * width + x0) * 3, i01 = (y0 * width + x1) * 3
            let i10 = (y1 * width + x0) * 3, i11 = (y1 * width + x1) * 3
            let r = w00 * linearRGB[i00] + w01 * linearRGB[i01] + w10 * linearRGB[i10] + w11 * linearRGB[i11]
            let g = w00 * linearRGB[i00 + 1] + w01 * linearRGB[i01 + 1] + w10 * linearRGB[i10 + 1] + w11 * linearRGB[i11 + 1]
            let b = w00 * linearRGB[i00 + 2] + w01 * linearRGB[i01 + 2] + w10 * linearRGB[i10 + 2] + w11 * linearRGB[i11 + 2]
            return (r, g, b)
        }

        DispatchQueue.concurrentPerform(iterations: N) { r in
            for c in 0..<N {
                let idx = r * N + c
                let cx0 = (Double(c) + 0.5 + Double(dxMod[idx])) * S + padPx
                let cy0 = (Double(r) + 0.5 + Double(dyMod[idx])) * S + padPx
                var accR: Float = 0, accG: Float = 0, accB: Float = 0
                for oy in taps {
                    for ox in taps {
                        let X = cx0 + ox, Y = cy0 + oy
                        let w = Hinv[6] * X + Hinv[7] * Y + Hinv[8]
                        let u = Float((Hinv[0] * X + Hinv[1] * Y + Hinv[2]) / w)
                        let v = Float((Hinv[3] * X + Hinv[4] * Y + Hinv[5]) / w)
                        let (rv, gv, bv) = sampleRGB(u, v)
                        accR += rv; accG += gv; accB += bv
                    }
                }
                let base = idx * 3
                obs[base] = accR * 0.25
                obs[base + 1] = accG * 0.25
                obs[base + 2] = accB * 0.25
            }
        }
        return obs
    }
}
