import AVFoundation
import Lux
import LuxCapture
import SwiftUI

/// The camera that reads a Lux code (see `LuxCode`). It takes the ordinary scanner's place, because the reading
/// needs every pixel the camera has: 12 megapixels a frame, no stabilisation, and focus and light that stay put.
struct LuxView: UIViewRepresentable {
    static let zoomSteps = LuxCamera.zoomSteps
    static let firstZoom = LuxCamera.firstZoom

    let zoom: Double
    /// Called for each photo that was looked at.
    let onProgress: (LuxProgress) -> Void
    /// A code was read to its end. It comes once.
    let onRead: (LuxCode.Content) -> Void
    /// The camera didn't start, or stopped for good.
    let onFailure: () -> Void

    func makeCoordinator() -> Coordinator { Coordinator(self) }

    func makeUIView(context: Context) -> Preview {
        let view = Preview(context.coordinator.camera.preview)
        context.coordinator.start { [weak view] in view?.turnUpright() }
        return view
    }

    func updateUIView(_ view: Preview, context: Context) {
        context.coordinator.view = self
        context.coordinator.camera.setZoom(zoom)
    }

    static func dismantleUIView(_ view: Preview, coordinator: Coordinator) {
        coordinator.camera.stop()
    }

    final class Preview: UIView {
        private let preview: AVCaptureVideoPreviewLayer

        init(_ preview: AVCaptureVideoPreviewLayer) {
            self.preview = preview
            super.init(frame: .zero)
            backgroundColor = .black
            clipsToBounds = true
            layer.addSublayer(preview)
        }

        required init?(coder: NSCoder) { fatalError("not used from a storyboard") }

        override func layoutSubviews() {
            super.layoutSubviews()
            // Core Animation would otherwise animate the change of size.
            CATransaction.begin()
            CATransaction.setDisableActions(true)
            preview.frame = bounds
            CATransaction.commit()
        }

        /// The app is upright and the sensor lies on its side. There is no connection to turn before the camera has started.
        func turnUpright() {
            if let connection = preview.connection, connection.isVideoRotationAngleSupported(90) { connection.videoRotationAngle = 90 }
        }
    }

    final class Coordinator {
        /// The newest one, for its callbacks.
        var view: LuxView
        /// The camera reads on queues of its own and hands what it finds over to the main one.
        private(set) lazy var camera = LuxCamera(
            onReport: { [weak self] report in Task { @MainActor [weak self] in self?.take(report) } },
            onEvent: { [weak self] event in
                guard case .stopped = event else { return }
                Task { @MainActor [weak self] in self?.view.onFailure() }
            })

        init(_ view: LuxView) { self.view = view }

        func start(whenRunning: @escaping @MainActor () -> Void) {
            camera.start { result in
                Task { @MainActor [weak self] in
                    if case .success = result { whenRunning() } else { self?.view.onFailure() }
                }
            }
        }

        private func take(_ report: ScanReport) {
            if case .file(let file)? = report.ending {
                view.onRead(LuxCode.content(mediaType: file.mediaType, Data(file.content)))
            } else {
                view.onProgress(LuxProgress(report))
            }
        }
    }
}
