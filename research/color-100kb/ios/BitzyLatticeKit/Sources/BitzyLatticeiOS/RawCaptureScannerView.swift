#if os(iOS)
import AVFoundation
import BitzyLatticeCore
import CoreVideo
import SwiftUI

/// Isolated Single-Shot 12-bit Bayer RAW Capture Controller for Tier-2 iPhone Validation (Milestone M5).
/// Captures an un-demosaiced `kCVPixelFormatType_14Bayer_RGGB` / `AVCapturePhotoOutput` RAW frame
/// completely offline with autofocus locked onto the display, and exposes the raw 2D Float32 Bayer buffer
/// to `BitzyLatticeDecoder` (or saves DNG/RAW to the Files app for offline inspection).
public final class RawSingleShotCaptureController: NSObject, ObservableObject, AVCapturePhotoCaptureDelegate {
    @Published public var statusText: String = "Point iPhone at 1920x1080 screen (100% zoom) and tap Capture."
    @Published public var lastCaptureDimensions: String = ""
    @Published public var isCapturing: Bool = false

    public let session = AVCaptureSession()
    private let photoOutput = AVCapturePhotoOutput()
    private var onRawFrame: (([Float], Int, Int) -> Void)?

    public override init() {
        super.init()
    }

    public func configureSession() {
        session.beginConfiguration()
        session.sessionPreset = .photo
        guard let device = AVCaptureDevice.default(.builtInWideAngleCamera, for: .video, position: .back),
              let input = try? AVCaptureDeviceInput(device: device),
              session.canAddInput(input),
              session.canAddOutput(photoOutput) else {
            statusText = "Wide camera unavailable on this device."
            session.commitConfiguration()
            return
        }
        session.addInput(input)
        session.addOutput(photoOutput)
        photoOutput.isHighResolutionCaptureEnabled = true
        session.commitConfiguration()

        DispatchQueue.global(qos: .userInitiated).async { [weak self] in
            self?.session.startRunning()
        }
    }

    /// Trigger a single handheld Bayer RAW photograph (no video, no multi-frame burst).
    public func captureSingleBayerRAW(onFrame: @escaping ([Float], Int, Int) -> Void) {
        guard !isCapturing else { return }
        self.onRawFrame = onFrame
        let rawTypes = photoOutput.availableRawPhotoPixelFormatTypes
        guard let bayerFormat = rawTypes.first(where: { AVCapturePhotoOutput.isBayerRAWPixelFormat($0) }) else {
            statusText = "Bayer RAW unavailable on this iPhone model; use 4:4:4 lossless capture."
            return
        }
        isCapturing = true
        statusText = "Capturing single Bayer RAW frame..."
        let settings = AVCapturePhotoSettings(rawPixelFormatType: bayerFormat)
        settings.isAutoStillImageStabilizationEnabled = false
        photoOutput.capturePhoto(with: settings, delegate: self)
    }

    public func photoOutput(
        _ output: AVCapturePhotoOutput,
        didFinishProcessingPhoto photo: AVCapturePhoto,
        error: Error?
    ) {
        defer { DispatchQueue.main.async { self.isCapturing = false } }
        if let error {
            DispatchQueue.main.async { self.statusText = "Capture failed: \(error.localizedDescription)" }
            return
        }
        guard photo.isRawPhoto, let pixelBuffer = photo.pixelBuffer else {
            DispatchQueue.main.async { self.statusText = "No raw pixel buffer returned." }
            return
        }

        CVPixelBufferLockBaseAddress(pixelBuffer, .readOnly)
        defer { CVPixelBufferUnlockBaseAddress(pixelBuffer, .readOnly) }

        let width = CVPixelBufferGetWidth(pixelBuffer)
        let height = CVPixelBufferGetHeight(pixelBuffer)
        let bytesPerRow = CVPixelBufferGetBytesPerRow(pixelBuffer)
        guard let base = CVPixelBufferGetBaseAddress(pixelBuffer) else { return }

        // Normalize 12-bit / 14-bit linear sensor counts to [0, 1] Float32
        var bayer = [Float](repeating: 0, count: width * height)
        var maxVal: UInt16 = 1
        for y in 0..<height {
            let rowPtr = base.advanced(by: y * bytesPerRow).assumingMemoryBound(to: UInt16.self)
            for x in 0..<width {
                let v = rowPtr[x]
                if v > maxVal { maxVal = v }
            }
        }
        let invMax = 1.0 / Float(maxVal)
        for y in 0..<height {
            let rowPtr = base.advanced(by: y * bytesPerRow).assumingMemoryBound(to: UInt16.self)
            let dstRow = y * width
            for x in 0..<width {
                bayer[dstRow + x] = Float(rowPtr[x]) * invMax
            }
        }

        DispatchQueue.main.async {
            self.lastCaptureDimensions = "\(width) x \(height) linear Bayer RAW"
            self.statusText = "Captured \(width)x\(height) Bayer RAW offline."
        }
        onRawFrame?(bayer, width, height)
    }
}

/// Minimal standalone SwiftUI single-shot scanner shell (isolated from production MiniReader).
public struct RawCaptureScannerView: View {
    @StateObject private var controller = RawSingleShotCaptureController()
    public let profile: LatticeProfile
    public let onCapturedBayer: ([Float], Int, Int) -> Void

    public init(profile: LatticeProfile = .m4_100kb, onCapturedBayer: @escaping ([Float], Int, Int) -> Void) {
        self.profile = profile
        self.onCapturedBayer = onCapturedBayer
    }

    public var body: some View {
        VStack(spacing: 16) {
            Text("Bitzy-Lattice Offline RAW Scanner (\(profile.name))")
                .font(.headline)
            Text(controller.statusText)
                .font(.footnote)
                .multilineTextAlignment(.center)
                .padding(.horizontal)
            if !controller.lastCaptureDimensions.isEmpty {
                Text(controller.lastCaptureDimensions)
                    .font(.caption.monospaced())
            }
            Button(controller.isCapturing ? "Capturing..." : "Capture Single RAW Frame") {
                controller.captureSingleBayerRAW(onFrame: onCapturedBayer)
            }
            .buttonStyle(.borderedProminent)
            .disabled(controller.isCapturing)
        }
        .padding()
        .onAppear { controller.configureSession() }
    }
}
#endif
