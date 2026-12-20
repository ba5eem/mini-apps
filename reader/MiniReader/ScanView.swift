import AVFoundation
import PhotosUI
import SwiftUI
import VisionKit

/// Camera sheet. Calls `onFound` once, with the first mini app it reads.
struct ScanView: View {
    let onFound: (MiniApp) -> Void

    @State private var cameraAllowed = AVCaptureDevice.authorizationStatus(for: .video) == .authorized
    @State private var photo: PhotosPickerItem?
    @State private var message: String?
    @State private var link: URL?
    @State private var isDone = false
    @Environment(\.dismiss) private var dismiss
    @Environment(\.openURL) private var openURL
    @Environment(\.scenePhase) private var scenePhase

    var body: some View {
        NavigationStack {
            camera
                .frame(maxWidth: .infinity, maxHeight: .infinity)
                .ignoresSafeArea(edges: .bottom)
                .overlay(alignment: .bottom) {
                    Group {
                        if let link {
                            linkCard(link)
                        } else {
                            Text(message ?? "Fill the frame with the code")
                                .font(.subheadline.weight(.medium))
                        }
                    }
                    .multilineTextAlignment(.center)
                    .padding(.horizontal, 16)
                    .padding(.vertical, 10)
                    .background(.regularMaterial, in: .rect(cornerRadius: 22))
                    .padding()
                }
                .navigationTitle("Scan")
                .navigationBarTitleDisplayMode(.inline)
                .toolbar {
                    ToolbarItem(placement: .cancellationAction) {
                        Button("Cancel") { dismiss() }
                    }
                    ToolbarItem(placement: .primaryAction) {
                        PhotosPicker(selection: $photo, matching: .images) {
                            Label("Choose a photo", systemImage: "photo")
                        }
                    }
                }
        }
        .sensoryFeedback(.success, trigger: isDone)
        .task { cameraAllowed = await AVCaptureDevice.requestAccess(for: .video) }
        .onChange(of: photo) { _, item in
            guard let item else { return }
            photo = nil
            Task {
                guard let data = try? await item.loadTransferable(type: Data.self),
                      case let texts = qrTexts(inImage: data), !texts.isEmpty
                else { link = nil; message = "No QR code found in that photo."; return }
                read(texts)
            }
        }
    }

    @ViewBuilder private var camera: some View {
        if !DataScannerViewController.isSupported {
            ContentUnavailableView("No camera here", systemImage: "camera",
                                   description: Text("Use the photo button to scan a saved picture."))
        } else if !cameraAllowed {
            ContentUnavailableView {
                Label("Camera is off", systemImage: "camera")
            } description: {
                Text("Allow the camera in Settings to scan codes.")
            } actions: {
                Button("Open Settings") { openURL(URL(string: UIApplication.openSettingsURLString)!) }
            }
        } else {
            ScannerView(isActive: !isDone && scenePhase == .active, onScan: read)
        }
    }

    /// An ordinary web code. The address shows first, so people can see where it goes.
    private func linkCard(_ url: URL) -> some View {
        VStack(spacing: 8) {
            Text("This is a web link, not a mini app").font(.subheadline.weight(.medium))
            Text(url.host() ?? "").font(.title3.bold()).lineLimit(2)
            Text(url.absoluteString).font(.footnote).foregroundStyle(.secondary).lineLimit(2).truncationMode(.middle)
            Button("Open in Safari", systemImage: "safari") { openURL(url) }
                .buttonStyle(.borderedProminent)
                .buttonBorderShape(.capsule)
                .controlSize(.large)
        }
        .padding(.vertical, 6)
    }

    private func read(_ texts: [String]) {
        guard !isDone else { return }
        link = nil
        switch ScanResult(texts) {
        case .app(let app):
            isDone = true
            onFound(app)
        case .link(let url): link = url
        case .damaged: message = MiniAppError.damaged.localizedDescription
        case .other: message = "This isn’t a mini app. Try it in your iPhone’s Camera app."
        }
    }
}
