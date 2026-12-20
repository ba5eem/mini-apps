import AVFoundation
import PhotosUI
import SwiftUI
import VisionKit

/// Holds the pause outside SwiftUI’s state, so noting each sighting of a code doesn’t redraw the screen.
final class ScanPauseBox {
    var value = ScanPause()
}

/// The first screen: the camera, looking for codes. It reports the first nano app it reads and
/// explains anything else it sees.
struct ScanScreen: View {
    /// What the camera saw that wasn’t a nano app.
    enum Notice: Equatable {
        case link(URL), damaged, other, noCodeInPhoto
    }

    let library: Library
    /// False while something else is in front, so the camera rests.
    let isActive: Bool
    let pause: ScanPauseBox
    let onFound: (Found) -> Void
    /// Text from the paste button, which may or may not hold a nano app.
    let onPaste: (String) -> Void
    let onCollection: () -> Void

    @State private var cameraStatus = AVCaptureDevice.authorizationStatus(for: .video)
    @State private var photo: PhotosPickerItem?
    @State private var notice: Notice?
    @Environment(\.openURL) private var openURL
    @Environment(\.scenePhase) private var scenePhase

    var body: some View {
        camera
            .frame(maxWidth: .infinity, maxHeight: .infinity)
            .background(.black)
            .ignoresSafeArea()
            .overlay(alignment: .top) { topBar }
            .overlay(alignment: .bottom) {
                VStack(spacing: 12) {
                    if let notice {
                        card(notice).transition(.move(edge: .bottom).combined(with: .opacity))
                    } else if cameraStatus == .authorized && DataScannerViewController.isSupported {
                        Text("Point at a Bitzy code")
                            .font(.subheadline.weight(.medium))
                            .padding(.horizontal, 16)
                            .padding(.vertical, 10)
                            .background(.regularMaterial, in: .capsule)
                    }
                    collectionBar
                }
                .padding()
            }
            .animation(.snappy, value: notice)
            // Asked only once the welcome has gone, so the question has some context.
            .task(id: isActive) {
                guard isActive else { return }
                _ = await AVCaptureDevice.requestAccess(for: .video)
                cameraStatus = AVCaptureDevice.authorizationStatus(for: .video)
            }
            .onChange(of: isActive) { _, active in
                if active { pause.value.resume() }
            }
            .onChange(of: photo) { _, item in
                guard let item else { return }
                photo = nil
                Task {
                    guard let data = try? await item.loadTransferable(type: Data.self),
                          case let texts = qrTexts(inImage: data), !texts.isEmpty
                    else { notice = .noCodeInPhoto; return }
                    read(texts, fromCamera: false)
                }
            }
    }

    @ViewBuilder private var camera: some View {
        if !DataScannerViewController.isSupported {
            ContentUnavailableView("No camera here", systemImage: "camera",
                                   description: Text("Use the photo button to scan a saved picture."))
                .environment(\.colorScheme, .dark)
        } else if cameraStatus == .denied || cameraStatus == .restricted {
            ContentUnavailableView {
                Label("Camera is off", systemImage: "camera")
            } description: {
                Text("Allow the camera in Settings to scan codes.")
            } actions: {
                Button("Open Settings") { openURL(URL(string: UIApplication.openSettingsURLString)!) }
                    .buttonStyle(.ink(fill: .white, text: Brand.ink))
            }
            .environment(\.colorScheme, .dark)
        } else if cameraStatus == .authorized {
            ScannerView(isActive: isActive && scenePhase == .active) { read($0, fromCamera: true) }
        } else {
            Color.black   // not asked yet: the question comes once the welcome has gone
        }
    }

    private var topBar: some View {
        HStack(spacing: 10) {
            Wordmark(color: .white)
                .shadow(color: .black.opacity(0.5), radius: 6)
            Spacer()
            // The system paste button reads the clipboard without a permission prompt.
            PasteButton(payloadType: String.self) { texts in
                Task { @MainActor in onPaste(texts.first ?? "") }
            }
            .labelStyle(.iconOnly)
            .buttonBorderShape(.capsule)
            .tint(Brand.ink)
            PhotosPicker(selection: $photo, matching: .images) {
                Label("Choose a photo", systemImage: "photo")
                    .labelStyle(.iconOnly)
                    .font(.body.weight(.semibold))
                    .foregroundStyle(.white)
                    .frame(width: 44, height: 44)
                    .background(Brand.ink, in: .circle)
            }
        }
        .padding(.horizontal)
        .padding(.top, 4)
    }

    /// Opens the collection, and shows how much is in it.
    private var collectionBar: some View {
        Button(action: onCollection) {
            HStack(spacing: 6) {
                ForEach(library.apps.suffix(5)) { app in
                    RoundedRectangle(cornerRadius: 5, style: .continuous)
                        .fill(app.color)
                        .frame(width: 20, height: 20)
                }
                Text(library.apps.isEmpty ? "Your collection" : "\(library.apps.count) found")
                    .font(.headline)
                    .padding(.leading, library.apps.isEmpty ? 0 : 6)
                Spacer()
                Image(systemName: "chevron.up").font(.headline)
            }
            .padding(.horizontal, 18)
            .frame(minHeight: 56)
            .background(.regularMaterial, in: .rect(cornerRadius: 22))
            .contentShape(.rect(cornerRadius: 22))
        }
        .buttonStyle(.plain)
        .accessibilityLabel(library.apps.isEmpty ? "Your collection, empty" : "Your collection, \(library.apps.count) nano apps")
    }

    /// A solid card over the camera. A link’s address shows before the button, so people can see where it goes.
    private func card(_ notice: Notice) -> some View {
        VStack(spacing: 8) {
            switch notice {
            case .link(let url):
                Text("No app inside this one").font(.headline)
                Text("It’s a web link to").font(.subheadline).foregroundStyle(.secondary)
                Text(url.host() ?? "").font(.title3.bold()).lineLimit(2)
                Text(url.absoluteString).font(.footnote).foregroundStyle(.secondary).lineLimit(2).truncationMode(.middle)
                Button { openURL(url) } label: {
                    Label("Open in Safari", systemImage: "safari").frame(maxWidth: .infinity)
                }
                .buttonStyle(.ink)
                .padding(.top, 6)
            case .damaged:
                Text("This code is damaged").font(.headline)
                Text("Part of the nano app is missing. Try again closer, or in better light.")
                    .font(.subheadline).foregroundStyle(.secondary)
            case .other:
                Text("No app inside this one").font(.headline)
                Text("It isn’t a web link either. Try it in your iPhone’s Camera app.")
                    .font(.subheadline).foregroundStyle(.secondary)
            case .noCodeInPhoto:
                Text("No QR code in that photo").font(.headline)
            }
            Button("Dismiss") { self.notice = nil }
                .font(.subheadline.weight(.semibold))
                .frame(minHeight: 44)
        }
        .multilineTextAlignment(.center)
        .padding(.horizontal, 20)
        .padding(.top, 20)
        .padding(.bottom, 8)
        .frame(maxWidth: .infinity)
        .background(Color(.systemBackground), in: .rect(cornerRadius: 24))
    }

    private func read(_ texts: [String], fromCamera: Bool) {
        guard isActive else { return }
        switch ScanResult(texts) {
        case .app(let app):
            // A code that was just closed stays quiet while it is still in view.
            if fromCamera && pause.value.shouldSkip(app.id) { return }
            notice = nil
            if let found = Found(in: texts) { onFound(found) }
        case .link(let url): notice = .link(url)
        case .damaged: notice = .damaged
        case .other: notice = .other
        }
    }
}
