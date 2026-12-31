import CoreVideo
import Dispatch
import Foundation

enum ScanClock {
    /// Seconds since boot, not counting sleep.
    static func now() -> TimeInterval {
        TimeInterval(DispatchTime.now().uptimeNanoseconds) / 1_000_000_000
    }
}

/// Hands one pixel buffer to the reader's queue. `CVPixelBuffer` is not `Sendable`; this is safe because only that queue takes the buffer out
/// again. Taking it empties the box, so the reader decides when the camera gets it back.
final class PixelBufferBox: @unchecked Sendable {
    private var pixelBuffer: CVPixelBuffer?

    init(_ pixelBuffer: CVPixelBuffer) {
        self.pixelBuffer = pixelBuffer
    }

    func take() -> CVPixelBuffer? {
        let taken = pixelBuffer
        pixelBuffer = nil
        return taken
    }
}
