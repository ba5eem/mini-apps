import CoreGraphics
import Foundation
import ImageIO

/// Diagnostic output from a single-shot offline `BitzyLatticeDecoder` run.
public struct DecodeReport: Sendable {
    public let profileName: String
    public let bayerDirect: Bool
    public let decodeMs: Double
    public let snrDB: [Float]
    public let fec: ContainerFECResult
}

/// Top-level Offline Bitzy-Lattice Decoder for iOS / macOS (Milestone M5).
/// Zero network calls, zero external packages; uses Apple Accelerate + CryptoKit.
public final class BitzyLatticeDecoder: Sendable {
    private let geom = OpticalGeometry()
    private let mmse = MMSEEqualizer()
    private let fec = ContainerFEC()

    public init() {}

    /// Convert sRGB uint8 [0..255] to linear radiance [0..1] via exact IEC 61966-2-1 EOTF LUT.
    public static let srgbToLinearLUT: [Float] = (0..<256).map { i in
        let c = Float(i) / 255.0
        return c <= 0.04045 ? (c / 12.92) : powf((c + 0.055) / 1.055, 2.4)
    }

    /// Decode pre-extracted (N * N * 3) linear RGB observations given known calibration ground truth & permutation.
    /// Useful for both real-camera pipelines and bit-exact cross-language XCTest verification against Python vectors.
    public func decodeObservedModules(
        obs: [Float],
        gtCal: [Float],
        profile: LatticeProfile,
        interleavePerm: [Int]? = nil,
        quadrantBlend: Bool = true,
        bayerDirect: Bool = false
    ) -> DecodeReport {
        let t0 = CFAbsoluteTimeGetCurrent()
        let zones = profile.buildZones()
        let (est, sigmaRGB, snrDB) = mmse.equalize(
            obs: obs, gtCal: gtCal, zones: zones, gridN: profile.gridN, quadrantBlend: quadrantBlend
        )
        let llrs = mmse.demapLLRs(
            est: est, obs: obs, zones: zones, sigmaRGB: sigmaRGB, constellation: profile.constellation
        )
        let fecRes = fec.decodeLLRs(
            llrs, targetPayloadBytes: profile.targetBytes, interleavePerm: interleavePerm
        )
        let ms = (CFAbsoluteTimeGetCurrent() - t0) * 1000.0
        return DecodeReport(
            profileName: profile.name,
            bayerDirect: bayerDirect,
            decodeMs: ms,
            snrDB: snrDB,
            fec: fecRes
        )
    }

    /// Decode a 2D 12-bit/16-bit RGGB Bayer sensor frame given detected corner points [TL, TR, BR, BL]
    /// and optional per-module mesh displacement fields (dxMod, dyMod).
    public func decodeBayerFrame(
        bayerRGGB: [Float],
        width: Int,
        height: Int,
        corners: [OpticalGeometry.Point2D],
        gtCal: [Float],
        profile: LatticeProfile,
        dxMod: [Float]? = nil,
        dyMod: [Float]? = nil,
        interleavePerm: [Int]? = nil,
        quadrantBlend: Bool = true
    ) -> DecodeReport {
        let t0 = CFAbsoluteTimeGetCurrent()
        let N = profile.gridN
        let S = Double(LatticeProfile.canonScale)
        let pad = Double(LatticeProfile.canonPad)
        let cOff = Double(LatticeProfile.finderSize) * 0.5
        let dst = [
            OpticalGeometry.Point2D(x: (cOff + pad) * S, y: (cOff + pad) * S),
            OpticalGeometry.Point2D(x: (Double(N) - cOff + pad) * S, y: (cOff + pad) * S),
            OpticalGeometry.Point2D(x: (Double(N) - cOff + pad) * S, y: (Double(N) - cOff + pad) * S),
            OpticalGeometry.Point2D(x: (cOff + pad) * S, y: (Double(N) - cOff + pad) * S),
        ]
        let Hinit = geom.solveHomography(src: corners, dst: dst)
        let Hinv = geom.invert3x3(Hinit)
        let zeros = [Float](repeating: 0, count: N * N)
        let obs = geom.extractModulesBayerDirect(
            bayerRGGB: bayerRGGB, width: width, height: height,
            Hinv: Hinv, gridN: N, dxMod: dxMod ?? zeros, dyMod: dyMod ?? zeros
        )
        let zones = profile.buildZones()
        let (est, sigmaRGB, snrDB) = mmse.equalize(
            obs: obs, gtCal: gtCal, zones: zones, gridN: N, quadrantBlend: quadrantBlend
        )
        let llrs = mmse.demapLLRs(
            est: est, obs: obs, zones: zones, sigmaRGB: sigmaRGB, constellation: profile.constellation
        )
        let fecRes = fec.decodeLLRs(
            llrs, targetPayloadBytes: profile.targetBytes, interleavePerm: interleavePerm
        )
        let ms = (CFAbsoluteTimeGetCurrent() - t0) * 1000.0
        return DecodeReport(
            profileName: profile.name, bayerDirect: true, decodeMs: ms, snrDB: snrDB, fec: fecRes
        )
    }

    /// Decode an sRGB CGImage (e.g., lossless PNG or JPEG 4:4:4 photo) into linear RGB float32 array.
    public static func cgImageToLinearRGB(_ cgImage: CGImage) -> (rgb: [Float], width: Int, height: Int)? {
        let w = cgImage.width
        let h = cgImage.height
        var rgba = [UInt8](repeating: 0, count: w * h * 4)
        let colorSpace = CGColorSpaceCreateDeviceRGB()
        let bitmapInfo = CGBitmapInfo(rawValue: CGImageAlphaInfo.premultipliedLast.rawValue)
        guard let ctx = CGContext(
            data: &rgba, width: w, height: h, bitsPerComponent: 8, bytesPerRow: w * 4,
            space: colorSpace, bitmapInfo: bitmapInfo.rawValue
        ) else { return nil }
        ctx.draw(cgImage, in: CGRect(x: 0, y: 0, width: w, height: h))

        let lut = Self.srgbToLinearLUT
        var lin = [Float](repeating: 0, count: w * h * 3)
        for i in 0..<(w * h) {
            lin[i * 3] = lut[Int(rgba[i * 4])]
            lin[i * 3 + 1] = lut[Int(rgba[i * 4 + 1])]
            lin[i * 3 + 2] = lut[Int(rgba[i * 4 + 2])]
        }
        return (lin, w, h)
    }
}
