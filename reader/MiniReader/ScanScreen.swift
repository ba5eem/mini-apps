import AVFoundation
import PhotosUI
import SwiftUI
import VisionKit

/// Holds the pause outside SwiftUI’s state, so noting each sighting of a code doesn’t redraw the screen.
final class ScanPauseBox {
    var value = ScanPause()
}

/// The camera, looking for codes, opened from the home screen. It reports the first nano app it reads and
/// explains anything else it sees.
struct ScanScreen: View {
    /// What the camera saw that wasn’t a nano app.
    enum Notice: Equatable {
        case link(URL), damaged, other, noCodeInPhoto
        /// A colour code that hasn't given all three layers yet. These are the inks of the missing ones.
        case colorMissed([String])
        /// The nano app that was just closed is still in view, so it stays shut until asked for.
        case justClosed(Found)
    }

    /// False while something else is in front, so the camera rests.
    let isActive: Bool
    let pause: ScanPauseBox
    let onFound: (Found) -> Void
    /// Text from the paste button, which may or may not hold a nano app.
    let onPaste: (String) -> Void
    /// Back to the home screen.
    let onClose: () -> Void

    @State private var cameraStatus = AVCaptureDevice.authorizationStatus(for: .video)
    @State private var photo: PhotosPickerItem?
    @State private var notice: Notice?
    @State private var colorRetry = 0
    @State private var colorFresh = 0
    /// The just-closed nano app whose card the person dismissed, so the card doesn't come straight back.
    @State private var hushed: String?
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
                }
                .padding()
            }
            .animation(.snappy, value: notice)
            // Asked the first time the camera is opened, so the question has some context.
            .task(id: isActive) {
                guard isActive else { return }
                _ = await AVCaptureDevice.requestAccess(for: .video)
                cameraStatus = AVCaptureDevice.authorizationStatus(for: .video)
            }
            .onChange(of: isActive) { _, active in
                if active { pause.value.resume() }
            }
            // Coming back from Settings, where the camera may just have been allowed.
            .onChange(of: scenePhase) { _, phase in
                if phase == .active { cameraStatus = AVCaptureDevice.authorizationStatus(for: .video) }
            }
            .onChange(of: photo) { _, item in
                guard let item else { return }
                photo = nil
                Task {
                    guard let data = try? await item.loadTransferable(type: Data.self) else { notice = .noCodeInPhoto; return }
                    // A colour code takes many looks at a full-size photo, so it is read off the main thread.
                    let texts = await Task.detached { qrTexts(inImage: data) }.value
                    guard !texts.isEmpty else { notice = .noCodeInPhoto; return }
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
            ScannerView(isActive: isActive && scenePhase == .active, colorRetry: colorRetry, colorFresh: colorFresh,
                        onScan: { read($0, fromCamera: !$1) },
                        onColorMiss: { if isActive { notice = .colorMissed($0) } })
        } else {
            Color.black   // not asked yet
        }
    }

    private var topBar: some View {
        HStack(spacing: 10) {
            Button("Close Camera", systemImage: "xmark", action: onClose)
                .labelStyle(.iconOnly)
                .font(.body.weight(.bold))
                .foregroundStyle(.white)
                .frame(width: 44, height: 44)
                .background(Brand.ink, in: .circle)
                .contentShape(.circle)
            Spacer()
            // The system paste button reads the clipboard without a permission prompt.
            PasteButton(payloadType: String.self) { texts in
                Task { @MainActor in onPaste(texts.first ?? "") }
            }
            .labelStyle(.iconOnly)
            .buttonBorderShape(.capsule)
            .tint(Brand.ink)
            // Takes a picture and reads a colour code from it, for when the camera doesn't notice one by itself.
            if cameraStatus == .authorized && DataScannerViewController.isSupported {
                Button {
                    notice = nil
                    colorFresh += 1
                } label: {
                    Label("Read a colour code", systemImage: "camera.filters")
                        .labelStyle(.iconOnly)
                        .font(.body.weight(.semibold))
                        .foregroundStyle(.white)
                        .frame(width: 44, height: 44)
                        .background(Brand.ink, in: .circle)
                }
            }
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
            case .colorMissed(let missing):
                Text("Couldn’t read this colour code").font(.headline)
                Text("Bitzy has \(3 - missing.count) of its 3 layers. Missing: \(missing.formatted(.list(type: .and))). Fill the screen with the code, hold still and try again. It keeps the layers it has.")
                    .font(.subheadline).foregroundStyle(.secondary)
                Button {
                    self.notice = nil
                    colorRetry += 1
                } label: {
                    Label("Try again", systemImage: "camera").frame(maxWidth: .infinity)
                }
                .buttonStyle(.ink)
                .padding(.top, 6)
            case .justClosed(let found):
                Text("You just closed \(found.app.title)").font(.headline)
                Text("Its code is still in view.").font(.subheadline).foregroundStyle(.secondary)
                Button {
                    self.notice = nil
                    onFound(found)
                } label: {
                    Label("Open it again", systemImage: "arrow.counterclockwise").frame(maxWidth: .infinity)
                }
                .buttonStyle(.ink)
                .padding(.top, 6)
            }
            Button("Dismiss") {
                if case .justClosed(let found) = notice { hushed = found.id }
                self.notice = nil
            }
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
            if fromCamera && pause.value.shouldSkip(app.id) {
                // Say why nothing opens, with a way to open it anyway.
                if hushed != app.id, let found = Found(in: texts) { notice = .justClosed(found) }
                return
            }
            hushed = nil
            notice = nil
            if let found = Found(in: texts) { onFound(found) }
        case .link(let url): notice = .link(url)
        case .damaged: notice = .damaged
        case .other: notice = .other
        }
    }
}
