import CoreGraphics
import Foundation
import ImageIO

/// Diagnostic output from a single-shot offline `BitzyLatticeDecoder` run.
public struct DecodeReport: Sendable {
    public let profileName: String
    public let bayerDirect: Bool
    public let decodeMs: Double
    public let pilotsLocked: Int
    public let pilotsTotal: Int
    public let snrDB: [Float]
    public let fec: ContainerFECResult
    public let geometryError: String?
}

/// Top-level Offline Bitzy-Lattice Decoder for iOS / macOS (Milestone M5).
/// Zero network calls, zero external packages; uses Apple Accelerate + CryptoKit.
public final class BitzyLatticeDecoder: Sendable {
    private let geom = OpticalGeometry()
    private let finder = FinderAndMesh()
    private let mmse = MMSEEqualizer()
    private let fec = ContainerFEC()

    public init() {}

    /// Convert sRGB uint8 [0..255] to linear radiance [0..1] via exact IEC 61966-2-1 EOTF LUT.
    public static let srgbToLinearLUT: [Float] = (0..<256).map { i in
        let c = Float(i) / 255.0
        return c <= 0.04045 ? (c / 12.92) : powf((c + 0.055) / 1.055, 2.4)
    }

    private func failedReport(profile: LatticeProfile, bayerDirect: Bool, ms: Double, message: String) -> DecodeReport {
        DecodeReport(
            profileName: profile.name, bayerDirect: bayerDirect, decodeMs: ms,
            pilotsLocked: 0, pilotsTotal: profile.pilotCenters().count, snrDB: [0, 0, 0],
            fec: ContainerFECResult(
                payload: Data(), sha256Match: false, expectedSHA256: "", actualSHA256: "",
                ldpcBlocksTotal: 0, ldpcBlocksConverged: 0, rsBlocksTotal: 0, rsBlocksOK: 0,
                rsBytesCorrected: 0, error: message
            ),
            geometryError: message
        )
    }

    /// Fully automatic single-shot offline decode from a 2D 12-bit/14-bit RGGB Bayer RAW camera frame.
    /// Zero Python, zero external files: detects corners, tracks 4x4 pilot mesh, reads native RGGB planes,
    /// runs Quadrant-Blended 2D MMSE + QC-LDPC + RS(255,239) + CryptoKit SHA-256.
    public func decodeAuto(
        bayerRGGB: [Float],
        width: Int,
        height: Int,
        profile: LatticeProfile,
        quadrantBlend: Bool = true
    ) -> DecodeReport {
        let t0 = CFAbsoluteTimeGetCurrent()
        // Build fast gamma-encoded grayscale image from green Bayer sites for corner & pilot tracking
        var gray = [UInt8](repeating: 0, count: width * height)
        for y in 0..<height {
            let row = y * width
            let yPair = (y & 1) == 0 ? row : max(0, y - 1) * width
            for x in 0..<width {
                let gVal: Float
                if ((y & 1) == 0 && (x & 1) == 1) || ((y & 1) == 1 && (x & 1) == 0) {
                    gVal = bayerRGGB[row + x]
                } else {
                    let gx = min(width - 1, (x & ~1) + 1)
                    gVal = bayerRGGB[yPair + gx]
                }
                let s = powf(min(max(gVal, 0), 1), 1.0 / 2.2)
                gray[row + x] = UInt8(min(max(Int(round(s * 255.0)), 0), 255))
            }
        }

        let N = profile.gridN
        guard let corners = finder.detectCorners(gray: gray, width: width, height: height, gridN: N) else {
            return failedReport(profile: profile, bayerDirect: true, ms: (CFAbsoluteTimeGetCurrent() - t0) * 1000.0,
                                message: "Could not detect all 4 corner bullseyes. Hold phone steady & frame the whole code.")
        }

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
        let (canonGray, canonSize) = finder.warpCanonicalGray(gray: gray, width: width, height: height, Hinv: Hinv, gridN: N)
        let (dxMod, dyMod, meshStats) = finder.refinePilotMesh(canonGray: canonGray, canonSize: canonSize, profile: profile)

        let obs = geom.extractModulesBayerDirect(
            bayerRGGB: bayerRGGB, width: width, height: height,
            Hinv: Hinv, gridN: N, dxMod: dxMod, dyMod: dyMod
        )
        let zones = profile.buildZones()
        let gtCal = profile.buildCalibrationGroundTruth(zones: zones)
        let (est, sigmaRGB, snrDB) = mmse.equalize(obs: obs, gtCal: gtCal, zones: zones, gridN: N, quadrantBlend: quadrantBlend)
        let llrs = mmse.demapLLRs(est: est, obs: obs, zones: zones, sigmaRGB: sigmaRGB, constellation: profile.constellation)
        let fecRes = fec.decodeLLRs(llrs, targetPayloadBytes: profile.targetBytes, interleavePerm: nil)

        return DecodeReport(
            profileName: profile.name, bayerDirect: true,
            decodeMs: (CFAbsoluteTimeGetCurrent() - t0) * 1000.0,
            pilotsLocked: meshStats.pilotsLocked, pilotsTotal: meshStats.pilotsTotal,
            snrDB: snrDB, fec: fecRes, geometryError: nil
        )
    }

    /// Fully automatic single-shot offline decode from a standard sRGB CGImage (Photos library or non-RAW iPhone fallback).
    public func decodeAuto(
        cgImage: CGImage,
        profile: LatticeProfile,
        quadrantBlend: Bool = true
    ) -> DecodeReport {
        let t0 = CFAbsoluteTimeGetCurrent()
        guard let (linRGB, width, height) = Self.cgImageToLinearRGB(cgImage) else {
            return failedReport(profile: profile, bayerDirect: false, ms: 0, message: "Failed to rasterize CGImage.")
        }
        var gray = [UInt8](repeating: 0, count: width * height)
        for i in 0..<(width * height) {
            let yLin = 0.2126 * linRGB[i * 3] + 0.7152 * linRGB[i * 3 + 1] + 0.0722 * linRGB[i * 3 + 2]
            gray[i] = UInt8(min(max(Int(round(powf(min(max(yLin, 0), 1), 1.0 / 2.2) * 255.0)), 0), 255))
        }

        let N = profile.gridN
        guard let corners = finder.detectCorners(gray: gray, width: width, height: height, gridN: N) else {
            return failedReport(profile: profile, bayerDirect: false, ms: (CFAbsoluteTimeGetCurrent() - t0) * 1000.0,
                                message: "Could not detect all 4 corner bullseyes. Hold phone steady & frame the whole code.")
        }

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
        let (canonGray, canonSize) = finder.warpCanonicalGray(gray: gray, width: width, height: height, Hinv: Hinv, gridN: N)
        let (dxMod, dyMod, meshStats) = finder.refinePilotMesh(canonGray: canonGray, canonSize: canonSize, profile: profile)

        let obs = geom.extractModulesLinearRGB(
            linearRGB: linRGB, width: width, height: height,
            Hinv: Hinv, gridN: N, dxMod: dxMod, dyMod: dyMod
        )
        let zones = profile.buildZones()
        let gtCal = profile.buildCalibrationGroundTruth(zones: zones)
        let (est, sigmaRGB, snrDB) = mmse.equalize(obs: obs, gtCal: gtCal, zones: zones, gridN: N, quadrantBlend: quadrantBlend)
        let llrs = mmse.demapLLRs(est: est, obs: obs, zones: zones, sigmaRGB: sigmaRGB, constellation: profile.constellation)
        let fecRes = fec.decodeLLRs(llrs, targetPayloadBytes: profile.targetBytes, interleavePerm: nil)

        return DecodeReport(
            profileName: profile.name, bayerDirect: false,
            decodeMs: (CFAbsoluteTimeGetCurrent() - t0) * 1000.0,
            pilotsLocked: meshStats.pilotsLocked, pilotsTotal: meshStats.pilotsTotal,
            snrDB: snrDB, fec: fecRes, geometryError: nil
        )
    }

    /// Decode pre-extracted (N * N * 3) linear RGB observations given known calibration ground truth & permutation.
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
            profileName: profile.name, bayerDirect: bayerDirect, decodeMs: ms,
            pilotsLocked: profile.pilotCenters().count, pilotsTotal: profile.pilotCenters().count,
            snrDB: snrDB, fec: fecRes, geometryError: nil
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
