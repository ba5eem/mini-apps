import AVFoundation
import CoreImage
import SwiftUI
import Vision

/// A camera that reads a moving code (see `Beam`). The ordinary scanner sees in grey, so it reads one
/// of a frame's three codes. This one looks at each video frame's red, green and blue apart and reads
/// all three.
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
                session.commitConfiguration()
            }
            if !session.isRunning { session.startRunning() }
        }
    }

    func stop() {
        queue.async { [self] in
            onTexts = nil
            if session.isRunning { session.stopRunning() }
        }
    }

    func captureOutput(_ output: AVCaptureOutput, didOutput sampleBuffer: CMSampleBuffer, from connection: AVCaptureConnection) {
        guard let onTexts, let buffer = CMSampleBufferGetImageBuffer(sampleBuffer) else { return }
        turn += 1
        var texts: [String] = []
        for grey in ColorCode.greys(of: CIImage(cvPixelBuffer: buffer), turn: turn) {
            let request = VNDetectBarcodesRequest()
            request.symbologies = [.qr]
            try? VNImageRequestHandler(ciImage: grey, options: [.ciContext: context]).perform([request])
            texts += (request.results ?? []).compactMap(\.payloadStringValue).filter { Beam.isPacket($0) }
        }
        if !texts.isEmpty { onTexts(texts) }
    }
}
