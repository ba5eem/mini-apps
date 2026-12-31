import AVFoundation
import CoreImage
import SwiftUI
import Vision

/// A camera that reads a moving code (see `Beam`). The ordinary scanner sees in grey, so it reads one
/// of the three codes in a colour code. This one looks at each video frame's red, green and blue apart
/// and reads all three, in every code in the frame, at 60 pictures a second where the iPhone can.
struct BeamView: UIViewRepresentable {
    /// The packets read from one video frame, as text.
    let onTexts: ([String]) -> Void

    func makeCoordinator() -> Coordinator { Coordinator() }

    func makeUIView(context: Context) -> Preview {
        let view = Preview()
        view.backgroundColor = .black
        view.preview.videoGravity = .resizeAspectFill
        view.preview.session = context.coordinator.camera.session
        context.coordinator.onTexts = onTexts
        context.coordinator.start()
        return view
    }

    func updateUIView(_ view: Preview, context: Context) {
        context.coordinator.onTexts = onTexts
    }

    static func dismantleUIView(_ view: Preview, coordinator: Coordinator) {
        coordinator.camera.stop()
    }

    /// A view whose own layer shows what the camera sees.
    final class Preview: UIView {
        override class var layerClass: AnyClass { AVCaptureVideoPreviewLayer.self }
        var preview: AVCaptureVideoPreviewLayer { layer as! AVCaptureVideoPreviewLayer }
    }

    final class Coordinator {
        var onTexts: ([String]) -> Void = { _ in }
        let camera = BeamCamera()

        func start() {
            // The camera reads frames on its own queue and hands the texts over to the main one.
            camera.start { [weak self] texts in
                Task { @MainActor [weak self] in self?.onTexts(texts) }
            }
        }
    }
}

/// Runs the camera and reads each video frame. Everything it changes, it changes on its own queue.
nonisolated final class BeamCamera: NSObject, AVCaptureVideoDataOutputSampleBufferDelegate, @unchecked Sendable {
    let session = AVCaptureSession()
    private let queue = DispatchQueue(label: "beam.camera")
    private let context = CIContext()
    private var onTexts: (@Sendable ([String]) -> Void)?
    private var turn = 0
    private var device: AVCaptureDevice?
    /// When a packet was last read, by the clock that counts from when the iPhone started.
    private var lastRead: TimeInterval = 0
    /// True while focus, exposure and white balance are being held where they are.
    private var held = false
    /// True once the code in view has shown itself to be black and white, which takes one look at each
    /// picture and not three. `alike` counts the pictures in a row that said so.
    private var plain = false
    private var alike = 0

    func start(onTexts: @escaping @Sendable ([String]) -> Void) {
        queue.async { [self] in
            self.onTexts = onTexts
            if session.inputs.isEmpty {
                guard let device = AVCaptureDevice.default(.builtInWideAngleCamera, for: .video, position: .back),
                      let input = try? AVCaptureDeviceInput(device: device), session.canAddInput(input) else { return }
                session.beginConfiguration()
                if session.canSetSessionPreset(.hd1920x1080) { session.sessionPreset = .hd1920x1080 }
                session.addInput(input)
                let output = AVCaptureVideoDataOutput()
                // Red, green and blue for every pixel, so the three codes can be told apart.
                output.videoSettings = [kCVPixelBufferPixelFormatTypeKey as String: kCVPixelFormatType_32BGRA]
                // A frame that arrives while the last is still being read is dropped, not queued.
                output.alwaysDiscardsLateVideoFrames = true
                output.setSampleBufferDelegate(self, queue: queue)
                if session.canAddOutput(output) { session.addOutput(output) }
                quicken(device)
                session.commitConfiguration()
                self.device = device
            }
            if !session.isRunning { session.startRunning() }
        }
    }

    func stop() {
        queue.async { [self] in
            onTexts = nil
            hold(false)
            plain = false
            alike = 0
            if session.isRunning { session.stopRunning() }
        }
    }

    /// Sixty pictures a second, where the camera has a plain 1920 by 1080 format that gives them. A moving
    /// code shows a new frame up to 15 times a second, and the camera wants more than one look at each.
    /// Where there is no such format the camera stays as it was, at 30.
    private func quicken(_ device: AVCaptureDevice) {
        let plainKinds = [kCVPixelFormatType_420YpCbCr8BiPlanarVideoRange, kCVPixelFormatType_420YpCbCr8BiPlanarFullRange]
        let top = { (format: AVCaptureDevice.Format) in format.videoSupportedFrameRateRanges.map(\.maxFrameRate).max() ?? 0 }
        let fast = device.formats.filter { format in
            let size = CMVideoFormatDescriptionGetDimensions(format.formatDescription)
            return size.width == 1920 && size.height == 1080 && !format.isVideoBinned
                && plainKinds.contains(CMFormatDescriptionGetMediaSubType(format.formatDescription))
                && format.videoSupportedFrameRateRanges.contains { $0.minFrameRate <= 60 && $0.maxFrameRate >= 60 }
        }
        // Of those, the one whose top speed is lowest: formats made for slow motion give up sharpness.
        guard let format = fast.min(by: { top($0) < top($1) }), (try? device.lockForConfiguration()) != nil else { return }
        device.activeFormat = format
        device.activeVideoMinFrameDuration = CMTime(value: 1, timescale: 60)
        device.activeVideoMaxFrameDuration = CMTime(value: 1, timescale: 60)
        // No blending of two exposures into one picture: a moving code changes between them.
        if format.isVideoHDRSupported {
            device.automaticallyAdjustsVideoHDREnabled = false
            device.isVideoHDREnabled = false
        }
        device.unlockForConfiguration()
    }

    /// Holds focus, exposure and white balance where they are, or lets them go. They are held while
    /// packets are arriving, so the camera doesn't hunt in the middle of a read.
    private func hold(_ on: Bool) {
        guard let device, held != on, (try? device.lockForConfiguration()) != nil else { return }
        if on {
            if device.isFocusModeSupported(.locked) { device.focusMode = .locked }
            if device.isExposureModeSupported(.locked) { device.exposureMode = .locked }
            if device.isWhiteBalanceModeSupported(.locked) { device.whiteBalanceMode = .locked }
        } else {
            if device.isFocusModeSupported(.continuousAutoFocus) { device.focusMode = .continuousAutoFocus }
            if device.isExposureModeSupported(.continuousAutoExposure) { device.exposureMode = .continuousAutoExposure }
            if device.isWhiteBalanceModeSupported(.continuousAutoWhiteBalance) { device.whiteBalanceMode = .continuousAutoWhiteBalance }
        }
        device.unlockForConfiguration()
        held = on
    }

    /// The packets in every QR code one look finds.
    fileprivate static func packets(in handler: VNImageRequestHandler) -> [String] {
        let request = VNDetectBarcodesRequest()
        request.symbologies = [.qr]
        try? handler.perform([request])
        return (request.results ?? []).compactMap(\.payloadStringValue).filter { Beam.isPacket($0) }
    }

    func captureOutput(_ output: AVCaptureOutput, didOutput sampleBuffer: CMSampleBuffer, from connection: AVCaptureConnection) {
        guard let onTexts, let buffer = CMSampleBufferGetImageBuffer(sampleBuffer) else { return }
        turn += 1
        let now = ProcessInfo.processInfo.systemUptime
        var texts: [String] = []
        if plain {
            texts = Self.packets(in: VNImageRequestHandler(cvPixelBuffer: buffer, options: [:]))
            // A second with nothing read: what is in view may be a colour code now.
            if texts.isEmpty && now - lastRead > 1 {
                plain = false
                alike = 0
            }
        } else {
            // The three colours of the picture are read at the same time, each as a grey picture of its own.
            let looks = Looks(greys: ColorCode.greys(of: CIImage(cvPixelBuffer: buffer), turn: turn), context: context)
            DispatchQueue.concurrentPerform(iterations: looks.greys.count) { looks.look(at: $0) }
            let found = looks.all
            texts = found.flatMap { $0 }
            // The very same packets in all three colours means a black-and-white code. After three such
            // pictures in a row, one look at each picture is enough.
            if let first = found.first, !first.isEmpty, found.allSatisfy({ Set($0) == Set(first) }) {
                alike += 1
                if alike >= 3 { plain = true }
            } else if !texts.isEmpty {
                alike = 0
            }
        }
        if texts.isEmpty {
            // A second and a half with nothing read: let the camera find its focus and its light again.
            if held && now - lastRead > 1.5 { hold(false) }
            return
        }
        lastRead = now
        hold(true)
        // A black-and-white code gives each packet three times over. Once is enough.
        onTexts(Array(Set(texts)))
    }
}

/// Three looks at one video frame, made at the same time. Each writes what it found in a place of its own.
nonisolated private final class Looks: @unchecked Sendable {
    let greys: [CIImage]
    private let context: CIContext
    private let lock = NSLock()
    private var found: [[String]]

    init(greys: [CIImage], context: CIContext) {
        self.greys = greys
        self.context = context
        found = [[String]](repeating: [], count: greys.count)
    }

    func look(at index: Int) {
        let texts = BeamCamera.packets(in: VNImageRequestHandler(ciImage: greys[index], options: [.ciContext: context]))
        lock.lock()
        found[index] = texts
        lock.unlock()
    }

    /// What each look found, in the order of the greys.
    var all: [[String]] {
        lock.lock()
        defer { lock.unlock() }
        return found
    }
}
