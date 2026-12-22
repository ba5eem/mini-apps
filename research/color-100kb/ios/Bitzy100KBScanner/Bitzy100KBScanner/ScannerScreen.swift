import AVFoundation
import CoreVideo
import PhotosUI
import SwiftUI
import UIKit

/// Live AVCaptureVideoPreviewLayer host for SwiftUI.
private struct CameraPreviewView: UIViewRepresentable {
    let session: AVCaptureSession

    final class PreviewUIView: UIView {
        override class var layerClass: AnyClass { AVCaptureVideoPreviewLayer.self }
        var previewLayer: AVCaptureVideoPreviewLayer { layer as! AVCaptureVideoPreviewLayer }
    }

    func makeUIView(context: Context) -> PreviewUIView {
        let view = PreviewUIView()
        view.previewLayer.session = session
        view.previewLayer.videoGravity = .resizeAspectFill
        return view
    }

    func updateUIView(_ uiView: PreviewUIView, context: Context) {}
}

/// Single-shot offline iPhone camera controller supporting 12-bit/14-bit linear Bayer RAW
/// with automatic fallback to high-resolution sRGB photo capture.
final class BitzyCameraController: NSObject, ObservableObject, AVCapturePhotoCaptureDelegate {
    @Published var isBusy = false
    @Published var statusLine = "Align the code inside the square and tap Scan."
    @Published var lastReport: DecodeReport? = nil
    @Published var bayerRawAvailable = false

    let session = AVCaptureSession()
    private let photoOutput = AVCapturePhotoOutput()
    private let decoder = BitzyLatticeDecoder()
    private var activeProfile: LatticeProfile = .m1_25kb

    func start() {
        switch AVCaptureDevice.authorizationStatus(for: .video) {
        case .authorized:
            configureAndRun()
        case .notDetermined:
            AVCaptureDevice.requestAccess(for: .video) { [weak self] granted in
                if granted { self?.configureAndRun() }
                else {
                    DispatchQueue.main.async { self?.statusLine = "Camera permission denied in iOS Settings." }
                }
            }
        default:
            DispatchQueue.main.async { self.statusLine = "Enable Camera access in Settings -> Bitzy 100KB." }
        }
    }

    private func configureAndRun() {
        DispatchQueue.global(qos: .userInitiated).async { [weak self] in
            guard let self else { return }
            if self.session.isRunning { return }
            self.session.beginConfiguration()
            self.session.sessionPreset = .photo
            guard let device = AVCaptureDevice.default(.builtInWideAngleCamera, for: .video, position: .back),
                  let input = try? AVCaptureDeviceInput(device: device),
                  self.session.canAddInput(input),
                  self.session.canAddOutput(self.photoOutput) else {
                self.session.commitConfiguration()
                DispatchQueue.main.async { self.statusLine = "Back wide camera unavailable." }
                return
            }
            self.session.addInput(input)
            self.session.addOutput(self.photoOutput)
            self.session.commitConfiguration()
            self.session.startRunning()

            let hasRaw = self.photoOutput.availableRawPhotoPixelFormatTypes.contains {
                AVCapturePhotoOutput.isBayerRAWPixelFormat($0)
            }
            DispatchQueue.main.async {
                self.bayerRawAvailable = hasRaw
                self.statusLine = hasRaw
                    ? "Ready (12-bit Bayer RAW enabled). Align code & tap Scan."
                    : "Ready (sRGB High-Res mode). Align code & tap Scan."
            }
        }
    }

    func captureAndDecode(profile: LatticeProfile) {
        guard !isBusy else { return }
        activeProfile = profile
        isBusy = true
        lastReport = nil
        statusLine = "Capturing single photograph..."

        let rawFormats = photoOutput.availableRawPhotoPixelFormatTypes
        let settings: AVCapturePhotoSettings
        if let bayerFmt = rawFormats.first(where: { AVCapturePhotoOutput.isBayerRAWPixelFormat($0) }) {
            settings = AVCapturePhotoSettings(rawPixelFormatType: bayerFmt)
        } else {
            settings = AVCapturePhotoSettings()
        }
        photoOutput.capturePhoto(with: settings, delegate: self)
    }

    func decodePickedImage(_ uiImage: UIImage, profile: LatticeProfile) {
        guard !isBusy, let cg = uiImage.cgImage else { return }
        activeProfile = profile
        isBusy = true
        lastReport = nil
        statusLine = "Decoding \(profile.name) offline..."
        DispatchQueue.global(qos: .userInitiated).async { [weak self] in
            guard let self else { return }
            let rep = self.decoder.decodeAuto(cgImage: cg, profile: profile, quadrantBlend: true)
            DispatchQueue.main.async {
                self.lastReport = rep
                self.isBusy = false
                self.statusLine = rep.fec.sha256Match ? "SHA-256 VERIFIED!" : (rep.geometryError ?? rep.fec.error ?? "Decode failed.")
            }
        }
    }

    func photoOutput(_ output: AVCapturePhotoOutput, didFinishProcessingPhoto photo: AVCapturePhoto, error: Error?) {
        if let error {
            DispatchQueue.main.async {
                self.isBusy = false
                self.statusLine = "Capture error: \(error.localizedDescription)"
            }
            return
        }

        let profile = activeProfile
        if photo.isRawPhoto, let pb = photo.pixelBuffer {
            CVPixelBufferLockBaseAddress(pb, .readOnly)
            let width = CVPixelBufferGetWidth(pb)
            let height = CVPixelBufferGetHeight(pb)
            let bpr = CVPixelBufferGetBytesPerRow(pb)
            var bayer = [Float](repeating: 0, count: width * height)
            if let base = CVPixelBufferGetBaseAddress(pb) {
                var maxV: UInt16 = 1
                for y in 0..<height {
                    let row = base.advanced(by: y * bpr).assumingMemoryBound(to: UInt16.self)
                    for x in 0..<width { if row[x] > maxV { maxV = row[x] } }
                }
                let inv = 1.0 / Float(maxV)
                for y in 0..<height {
                    let row = base.advanced(by: y * bpr).assumingMemoryBound(to: UInt16.self)
                    let dst = y * width
                    for x in 0..<width { bayer[dst + x] = Float(row[x]) * inv }
                }
            }
            CVPixelBufferUnlockBaseAddress(pb, .readOnly)

            DispatchQueue.main.async { self.statusLine = "Decoding \(width)×\(height) Bayer RAW (\(profile.name))..." }
            DispatchQueue.global(qos: .userInitiated).async { [weak self] in
                guard let self else { return }
                let rep = self.decoder.decodeAuto(bayerRGGB: bayer, width: width, height: height, profile: profile, quadrantBlend: true)
                DispatchQueue.main.async {
                    self.lastReport = rep
                    self.isBusy = false
                    self.statusLine = rep.fec.sha256Match ? "SHA-256 VERIFIED!" : (rep.geometryError ?? rep.fec.error ?? "Decode failed.")
                }
            }
        } else if let data = photo.fileDataRepresentation(), let uiImg = UIImage(data: data), let cg = uiImg.cgImage {
            DispatchQueue.main.async { self.statusLine = "Decoding sRGB photo (\(profile.name))..." }
            DispatchQueue.global(qos: .userInitiated).async { [weak self] in
                guard let self else { return }
                let rep = self.decoder.decodeAuto(cgImage: cg, profile: profile, quadrantBlend: true)
                DispatchQueue.main.async {
                    self.lastReport = rep
                    self.isBusy = false
                    self.statusLine = rep.fec.sha256Match ? "SHA-256 VERIFIED!" : (rep.geometryError ?? rep.fec.error ?? "Decode failed.")
                }
            }
        } else {
            DispatchQueue.main.async {
                self.isBusy = false
                self.statusLine = "Could not extract image buffer from photo."
            }
        }
    }
}

struct ScannerScreen: View {
    @StateObject private var cam = BitzyCameraController()
    @State private var selectedIdx = 0
    @State private var pickedItem: PhotosPickerItem? = nil

    private let profiles: [(label: String, profile: LatticeProfile)] = [
        ("25 KB", .m1_25kb),
        ("50 KB", .m2_50kb),
        ("75 KB", .m3_75kb),
        ("100 KB", .m4_100kb),
    ]

    var body: some View {
        ZStack {
            CameraPreviewView(session: cam.session)
                .ignoresSafeArea()

            // Square framing reticle
            GeometryReader { geo in
                let side = min(geo.size.width, geo.size.height) * 0.78
                RoundedRectangle(cornerRadius: 12)
                    .stroke(cam.isBusy ? Color.yellow : Color.white.opacity(0.85), lineWidth: 2.5)
                    .frame(width: side, height: side)
                    .position(x: geo.size.width * 0.5, y: geo.size.height * 0.44)
            }
            .allowsHitTesting(false)

            VStack(spacing: 12) {
                // Top bar: profile selector
                VStack(spacing: 8) {
                    Text("Bitzy 100 KB Optical Scanner")
                        .font(.headline)
                    Picker("Profile", selection: $selectedIdx) {
                        ForEach(0..<profiles.count, id: \.self) { i in
                            Text(profiles[i].label).tag(i)
                        }
                    }
                    .pickerStyle(.segmented)
                }
                .padding(12)
                .background(.ultraThinMaterial, in: RoundedRectangle(cornerRadius: 14))
                .padding(.horizontal)

                Spacer()

                // Live result card
                if let rep = cam.lastReport {
                    VStack(alignment: .leading, spacing: 6) {
                        HStack {
                            Image(systemName: rep.fec.sha256Match ? "checkmark.seal.fill" : "xmark.octagon.fill")
                                .foregroundColor(rep.fec.sha256Match ? .green : .red)
                                .font(.title2)
                            Text(rep.fec.sha256Match
                                 ? "SHA-256 MATCH (\(rep.fec.payload.count) B)"
                                 : "DECODE FAILED")
                                .font(.headline)
                                .foregroundColor(rep.fec.sha256Match ? .green : .red)
                            Spacer()
                            Text(String(format: "%.0f ms", rep.decodeMs))
                                .font(.caption.monospaced())
                                .foregroundColor(.secondary)
                        }
                        Text("Mode: \(rep.bayerDirect ? "Bayer RAW" : "sRGB") | Pilots: \(rep.pilotsLocked)/\(rep.pilotsTotal)")
                            .font(.caption.monospaced())
                        Text(String(format: "SNR (R,G,B): %.1f, %.1f, %.1f dB | LDPC: %d/%d | RS: %d/%d",
                                    rep.snrDB[0], rep.snrDB[1], rep.snrDB[2],
                                    rep.fec.ldpcBlocksConverged, rep.fec.ldpcBlocksTotal,
                                    rep.fec.rsBlocksOK, rep.fec.rsBlocksTotal))
                            .font(.caption.monospaced())
                        if rep.fec.sha256Match {
                            Text("SHA-256: \(rep.fec.actualSHA256.prefix(24))...")
                                .font(.caption2.monospaced())
                                .foregroundColor(.green)
                        } else if let err = rep.geometryError ?? rep.fec.error {
                            Text(err).font(.caption).foregroundColor(.orange)
                        }
                    }
                    .padding(12)
                    .background(.ultraThinMaterial, in: RoundedRectangle(cornerRadius: 14))
                    .padding(.horizontal)
                }

                // Bottom controls
                VStack(spacing: 10) {
                    Text(cam.statusLine)
                        .font(.footnote)
                        .multilineTextAlignment(.center)
                    HStack(spacing: 14) {
                        PhotosPicker(selection: $pickedItem, matching: .images) {
                            Label("Photos", systemImage: "photo")
                                .frame(maxWidth: .infinity)
                                .padding(.vertical, 12)
                        }
                        .buttonStyle(.bordered)
                        .disabled(cam.isBusy)

                        Button {
                            cam.captureAndDecode(profile: profiles[selectedIdx].profile)
                        } label: {
                            if cam.isBusy {
                                ProgressView().frame(maxWidth: .infinity).padding(.vertical, 12)
                            } else {
                                Label("Scan", systemImage: "camera.viewfinder")
                                    .fontWeight(.bold)
                                    .frame(maxWidth: .infinity)
                                    .padding(.vertical, 12)
                            }
                        }
                        .buttonStyle(.borderedProminent)
                        .disabled(cam.isBusy)
                    }
                }
                .padding(12)
                .background(.ultraThinMaterial, in: RoundedRectangle(cornerRadius: 16))
                .padding(.horizontal)
                .padding(.bottom, 8)
            }
        }
        .onAppear { cam.start() }
        .onChange(of: pickedItem) { _, newItem in
            guard let newItem else { return }
            Task {
                if let data = try? await newItem.loadTransferable(type: Data.self),
                   let img = UIImage(data: data) {
                    cam.decodePickedImage(img, profile: profiles[selectedIdx].profile)
                }
            }
        }
    }
}
