import CoreGraphics
import CoreImage
import Foundation
import Lux
import LuxCapture

/// A Lux code: one still picture of 380 x 380 pixels, up to about 34,000 bytes in the size Bitzy uses. It is not
/// built from QR codes. An experiment, for screens only. `tools/lux.js` makes them, so change both together.
///
/// The reader is the package in `reader/Lux`. This file is what is Bitzy's own about it: the type that marks a
/// picture as a nano app, and the small QR code beside it by which the ordinary camera notices it.
nonisolated enum LuxCode {
    enum Content: Equatable, Sendable {
        /// The packed bytes of a nano app, for `MiniApp(packed:)`.
        case packed(Data)
        /// The picture was read, and holds something else.
        case otherFile
        /// There is a Lux code, but this one picture of it is not enough.
        case unreadable
        case nothing
    }

    /// The type written into the picture. `TYPE` in `tools/lux.js`.
    private static let mediaType = "application/x-bitzy"
    private static let markStart = "miniapp:*lux"

    /// True for the text of the small QR code beside a Lux code. It holds no nano app.
    static func isMarker(_ text: String) -> Bool {
        text.trimmingCharacters(in: .whitespacesAndNewlines).lowercased().hasPrefix(markStart)
    }

    /// The text of the small QR code beside the Lux code that holds these bytes.
    static func marker(for packed: Data) -> String {
        Dense.marker(for: packed).replacingOccurrences(of: "*", with: "*LUX")
    }

    static func content(mediaType type: String, _ content: Data) -> Content {
        type == mediaType ? .packed(content) : .otherFile
    }

    /// Looks for a Lux code in a saved picture.
    static func read(_ file: Data) async -> Content {
        content(await LuxPhoto.read(file))
    }

    /// Looks for a Lux code in a picture the camera took.
    static func read(_ image: CIImage) async -> Content {
        guard let picture = image.cgImage ?? CIContext().createCGImage(image, from: image.extent) else { return .nothing }
        return content(await LuxPhoto.read(picture))
    }

    private static func content(_ outcome: LuxPhoto.Outcome) -> Content {
        switch outcome {
        case .file(_, let type, let bytes): content(mediaType: type, bytes)
        case .unreadable: .unreadable
        case .nothing: .nothing
        }
    }
}

/// How far the reading of a Lux code has come, for the card under the camera.
nonisolated struct LuxProgress: Equatable, Sendable {
    /// How much of what is needed has come through, 0 to 1.
    let signal: Double
    let isInView: Bool
    let tip: String
    /// Such as `L4-4.3-62`: the size of the code, camera pixels to each of its pixels, and the signal as a
    /// percentage. `L0` while none is in view. `reader/TESTING.md` says what to make of it.
    let code: String

    static let firstTip = "Fit the whole picture in the square, all four corners."

    init(_ report: ScanReport) {
        isInView = report.info.outcome != .nothing
        signal = min(1, max(0, report.signal))
        code = isInView
            ? "L\(report.info.classIndex)-\(String(format: "%.1f", report.detail))-\(Int(signal * 100))" : "L0"
        tip = switch report.advice {
        case .aim, .showCorners: Self.firstTip
        case .goCloser: "Come closer, slowly."
        case .useWideView: "Tap 1×, then come closer."
        case .sharpen: "It’s blurred. Hold still, or move back a little."
        case .nightMode: "Turn off Night Shift and True Tone on the other screen."
        case .holdStill: "Hold still."
        case .moreLight: "Turn the other screen’s brightness up, or try from a slightly different place."
        }
    }
}
