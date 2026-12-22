import BitzyLatticeCore
import Foundation

/// macOS CLI tool for offline verification and benchmarking of BitzyLatticeCore on an 8 GB Mac.
///
/// Usage:
///   swift run bitzy-decode verify-vector <vector_dir>
///
/// Reads a Python-exported golden vector directory containing:
///   - meta.json (profile, target_bytes, sha256)
///   - obs.f32   (observed N*N*3 linear RGB modules)
///   - gt_cal.f32 (ground-truth calibration N*N*3 linear RGB)
///   - perm.i32  (interleaver permutation indices)
/// Runs Quadrant-Blended 31-feature 2D MMSE (Accelerate) + QC-LDPC + RS(255,239) + CryptoKit SHA-256
/// and prints timing and bit-exact SHA-256 verification.
@main
struct BitzyDecodeCLI {
    static func main() throws {
        let args = CommandLine.arguments
        guard args.count >= 3, args[1] == "verify-vector" else {
            print("Usage: bitzy-decode verify-vector <vector_dir>")
            return
        }
        let dir = URL(fileURLWithPath: args[2], isDirectory: true)
        let metaData = try Data(contentsOf: dir.appendingPathComponent("meta.json"))
        let meta = try JSONSerialization.jsonObject(with: metaData) as? [String: Any] ?? [:]
        guard let profileName = meta["profile"] as? String,
              let profile = LatticeProfile.named(profileName),
              let expectedSHA = meta["sha256"] as? String else {
            fputs("Invalid meta.json in \(dir.path)\n", stderr)
            exit(1)
        }

        let obsData = try Data(contentsOf: dir.appendingPathComponent("obs.f32"))
        let gtData = try Data(contentsOf: dir.appendingPathComponent("gt_cal.f32"))
        let permData = try Data(contentsOf: dir.appendingPathComponent("perm.i32"))

        let obs: [Float] = obsData.withUnsafeBytes { Array($0.bindMemory(to: Float.self)) }
        let gtCal: [Float] = gtData.withUnsafeBytes { Array($0.bindMemory(to: Float.self)) }
        let perm: [Int] = permData.withUnsafeBytes { $0.bindMemory(to: Int32.self).map { Int($0) } }

        let decoder = BitzyLatticeDecoder()
        let report = decoder.decodeObservedModules(
            obs: obs, gtCal: gtCal, profile: profile,
            interleavePerm: perm, quadrantBlend: true, bayerDirect: true
        )

        let snrStr = report.snrDB.map { String(format: "%.2f", $0) }.joined(separator: ", ")
        print("=== BitzyLatticeCore (Swift / Accelerate / CryptoKit) Offline Verify ===")
        print("Profile:      \(report.profileName) (\(profile.targetBytes) B)")
        print("Decode Time:  \(String(format: "%.1f", report.decodeMs)) ms")
        print("Post-MMSE SNR: [\(snrStr)] dB")
        print("LDPC Blocks:  \(report.fec.ldpcBlocksConverged)/\(report.fec.ldpcBlocksTotal)")
        print("RS Blocks:    \(report.fec.rsBlocksOK)/\(report.fec.rsBlocksTotal) (fixed \(report.fec.rsBytesCorrected) B)")
        print("Expected SHA: \(expectedSHA)")
        print("Actual SHA:   \(report.fec.actualSHA256)")
        print("SHA-256 PASS: \(report.fec.sha256Match && report.fec.actualSHA256 == expectedSHA)")

        if !(report.fec.sha256Match && report.fec.actualSHA256 == expectedSHA) {
            exit(2)
        }
    }
}
