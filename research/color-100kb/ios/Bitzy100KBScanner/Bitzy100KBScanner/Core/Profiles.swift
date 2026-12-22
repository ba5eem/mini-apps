import Foundation

/// Optical profile definitions matching `research/color-100kb/src/bitzy_lattice.py`.
public enum LatticeConstellation: String, Sendable {
    case ary8 = "8ary"    // 2R x 2G x 2B (3 bits/module)
    case ary32 = "32ary"  // 4R x 4G x 2B (5 bits/module, Bayer-asymmetric)

    public var bitsPerModule: Int {
        switch self {
        case .ary8: return 3
        case .ary32: return 5
        }
    }

    public var redLevels: [Float] {
        switch self {
        case .ary8: return [0.04, 0.96]
        case .ary32: return [0.04, 0.34666667, 0.65333333, 0.96]
        }
    }

    public var greenLevels: [Float] {
        switch self {
        case .ary8: return [0.04, 0.96]
        case .ary32: return [0.04, 0.34666667, 0.65333333, 0.96]
        }
    }

    public var blueLevels: [Float] {
        // Blue remains binary in both 8-ary and 32-ary to match iPhone RGGB Bayer SNR
        return [0.04, 0.96]
    }
}

public struct LatticeProfile: Sendable {
    public let name: String
    public let profileID: UInt8
    public let gridN: Int
    public let pxPerMod: Int
    public let quietMods: Int
    public let calRing: Int
    public let constellation: LatticeConstellation
    public let targetBytes: Int

    public static let finderSize = 14
    public static let pilotStride = 24
    public static let canonScale = 4
    public static let canonPad = 12

    public static let m1_25kb = LatticeProfile(
        name: "M1_25KB_8ARY", profileID: 1, gridN: 336, pxPerMod: 2,
        quietMods: 8, calRing: 8, constellation: .ary8, targetBytes: 25_000
    )
    public static let m2_50kb = LatticeProfile(
        name: "M2_50KB_32ARY", profileID: 2, gridN: 384, pxPerMod: 2,
        quietMods: 8, calRing: 12, constellation: .ary32, targetBytes: 50_000
    )
    public static let m3_75kb = LatticeProfile(
        name: "M3_75KB_32ARY", profileID: 3, gridN: 456, pxPerMod: 2,
        quietMods: 8, calRing: 12, constellation: .ary32, targetBytes: 75_000
    )
    public static let m4_100kb = LatticeProfile(
        name: "M4_100KB_32ARY", profileID: 4, gridN: 520, pxPerMod: 2,
        quietMods: 8, calRing: 8, constellation: .ary32, targetBytes: 100_000
    )

    public static func named(_ name: String) -> LatticeProfile? {
        switch name.uppercased() {
        case "M1_25KB_8ARY": return .m1_25kb
        case "M2_50KB_32ARY": return .m2_50kb
        case "M3_75KB_32ARY": return .m3_75kb
        case "M4_100KB_32ARY": return .m4_100kb
        default: return nil
        }
    }

    /// Return (r, c) centers of all 4x4 blur-proof interior pilot anchors.
    public func pilotCenters() -> [(Int, Int)] {
        var pts: [(Int, Int)] = []
        let fs = Self.finderSize
        for r in stride(from: Self.pilotStride, through: gridN - Self.pilotStride, by: Self.pilotStride) {
            for c in stride(from: Self.pilotStride, through: gridN - Self.pilotStride, by: Self.pilotStride) {
                let inTL = r < fs + 10 && c < fs + 10
                let inTR = r < fs + 10 && c >= gridN - fs - 10
                let inBL = r >= gridN - fs - 10 && c < fs + 10
                let inBR = r >= gridN - fs - 10 && c >= gridN - fs - 10
                if !(inTL || inTR || inBL || inBR) {
                    pts.append((r, c))
                }
            }
        }
        return pts
    }

    /// Build deterministic zone mask: 0 = structural, 1 = 4-edge calibration ring, 2 = payload data.
    public func buildZones() -> [UInt8] {
        let N = gridN
        let ring = calRing
        let fs = Self.finderSize
        var zones = [UInt8](repeating: 2, count: N * N)

        // 3-module perimeter border
        for r in 0..<N {
            for c in 0..<N {
                if r < 3 || r >= N - 3 || c < 3 || c >= N - 3 {
                    zones[r * N + c] = 0
                }
            }
        }
        // 4-edge calibration ring
        for r in 16..<(16 + ring) {
            for c in 3..<(N - 3) { zones[r * N + c] = 1 }
        }
        for r in (N - 16 - ring)..<(N - 16) {
            for c in 3..<(N - 3) { zones[r * N + c] = 1 }
        }
        for r in 16..<(N - 16) {
            for c in 3..<(3 + ring) { zones[r * N + c] = 1 }
            for c in (N - 3 - ring)..<(N - 3) { zones[r * N + c] = 1 }
        }
        // 4 corner bullseyes
        let corners = [(0, 0), (0, N - fs), (N - fs, N - fs), (N - fs, 0)]
        for (r0, c0) in corners {
            for r in r0..<min(N, r0 + fs + 1) {
                for c in c0..<min(N, c0 + fs + 1) {
                    zones[r * N + c] = 0
                }
            }
        }
        // 6x6 orientation beacons
        let beacons = [(4, 16), (16, N - 10), (N - 10, N - 22), (N - 22, 4)]
        for (br, bc) in beacons {
            for r in max(0, br - 1)..<min(N, br + 7) {
                for c in max(0, bc - 1)..<min(N, bc + 7) {
                    zones[r * N + c] = 0
                }
            }
        }
        // 4x4 interior pilots
        for (pr, pc) in pilotCenters() {
            for r in (pr - 2)..<(pr + 2) {
                for c in (pc - 2)..<(pc + 2) {
                    zones[r * N + c] = 0
                }
            }
        }
        return zones
    }

    /// Generate exact SplitMix64 4-edge calibration ground truth (N*N*3 Float32 linear RGB)
    /// matching `bitzy_lattice.py` bit-for-bit with zero external files or Python needed.
    public func buildCalibrationGroundTruth(zones: [UInt8]) -> [Float] {
        let N = gridN
        var gt = [Float](repeating: 0.5, count: N * N * 3)
        let lv4: [Float] = [0.04, 0.34666667, 0.65333333, 0.96]
        let lv2: [Float] = [0.04, 0.96]
        let lvR = (constellation == .ary8) ? lv2 : lv4
        let lvG = (constellation == .ary8) ? lv2 : lv4
        let lvB = (constellation == .ary8) ? lv2 : lv4
        var rng = SplitMix64(seed: UInt64(777_000 + Int(profileID)))
        for idx in 0..<(N * N) where zones[idx] == 1 {
            let b = idx * 3
            gt[b] = lvR[rng.nextInt(upperBound: lvR.count)]
            gt[b + 1] = lvG[rng.nextInt(upperBound: lvG.count)]
            gt[b + 2] = lvB[rng.nextInt(upperBound: lvB.count)]
        }
        return gt
    }
}

/// Fast deterministic SplitMix64 PRNG for cross-language reproducible calibration & interleaving.
public struct SplitMix64: Sendable {
    private var state: UInt64

    public init(seed: UInt64) {
        self.state = seed
    }

    public mutating func next() -> UInt64 {
        state &+= 0x9E3779B97F4A7C15
        var z = state
        z = (z ^ (z >> 30)) &* 0xBF58476D1CE4E5B9
        z = (z ^ (z >> 27)) &* 0x94D049BB133111EB
        return z ^ (z >> 31)
    }

    public mutating func nextInt(upperBound: Int) -> Int {
        Int(next() % UInt64(upperBound))
    }

    public mutating func permutation(count: Int) -> [Int] {
        var arr = Array(0..<count)
        guard count > 1 else { return arr }
        for i in stride(from: count - 1, through: 1, by: -1) {
            let j = nextInt(upperBound: i + 1)
            arr.swapAt(i, j)
        }
        return arr
    }
}
