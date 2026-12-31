import AVFoundation
import Lux

/// Reads camera frames, one at a time, on the reader's own queue. A camera frame that arrives while that is busy is dropped, never
/// queued: the next one is newer.
final class LuxScanner: NSObject, AVCaptureVideoDataOutputSampleBufferDelegate, @unchecked Sendable {
    /// While there is no picture in view, reading takes a hundredth of a second. More than ten times a second only makes the phone warm.
    private static let shortestInterval = 0.1

    private let reader = LuxReader.shared
    /// Only touched on the reader's queue.
    private let scan = PictureScan()
    private let onReport: @Sendable (ScanReport) -> Void

    private let lock = NSLock()
    // Everything below is guarded by `lock`.
    private var isBusy = false
    /// False once a file has arrived, until the next scan begins.
    private var isOpen = true
    private var lastStart = -Double.infinity
    private var enlargement = 1.0

    /// `onReport` is called on the reader's queue after each photo, and once more when solving has taken place.
    init(onReport: @escaping @Sendable (ScanReport) -> Void) {
        self.onReport = onReport
        super.init()
    }

    private func locked<Result>(_ work: () -> Result) -> Result {
        lock.lock()
        defer { lock.unlock() }
        return work()
    }

    // MARK: Camera frames

    /// How much of the frames that follow is only enlarged.
    func follow(enlargement: Double) {
        locked { self.enlargement = enlargement }
    }

    // Called on the serial delegate queue.
    func captureOutput(_ output: AVCaptureOutput, didOutput sampleBuffer: CMSampleBuffer, from connection: AVCaptureConnection) {
        guard let pixelBuffer = CMSampleBufferGetImageBuffer(sampleBuffer) else { return }
        take(pixelBuffer)
    }

    /// Hands the frame to the reader if that is idle, or drops it. Returns at once.
    func take(_ pixelBuffer: CVPixelBuffer) {
        let now = ScanClock.now()
        let isWanted = locked {
            guard isOpen, !isBusy, now - lastStart >= LuxScanner.shortestInterval else { return false }
            isBusy = true
            lastStart = now
            return true
        }
        guard isWanted else { return }

        let box = PixelBufferBox(pixelBuffer)
        reader.queue.async { [self] in
            // The camera gets its buffer back before the slow part begins.
            let report = autoreleasepool { () -> ScanReport? in
                guard let pixelBuffer = box.take() else { return nil }
                let enlargement = locked { self.enlargement }
                return FramePlanes.lend(pixelBuffer) { scan.add($0, enlargement: enlargement, at: now) }
            }
            if let report {
                onReport(report)
                if let result = scan.solve() {
                    send(result)
                }
            }
            locked { isBusy = false }
        }
    }

    private func send(_ report: ScanReport) {
        if case .file? = report.ending {
            locked { isOpen = false }
        }
        onReport(report)
    }

    // MARK: Scans

    /// Forgets all photos and reads again.
    func begin() {
        reader.queue.async { [self] in
            scan.begin()
            locked { isOpen = true }
        }
    }

    /// The view has changed all at once, by the zoom for example.
    func viewChanged() {
        reader.queue.async { [self] in
            scan.returnToCamera()
        }
    }
}
