import Photos
import SwiftUI

/// iOS doesn’t let an app add icons to the home screen, so this saves the picture and gives the steps.
struct AddToHomeScreenView: View {
    let app: MiniApp
    @State private var isSaved = false
    @State private var saveFailed = false
    @Environment(\.dismiss) private var dismiss
    @Environment(\.openURL) private var openURL

    var body: some View {
        NavigationStack {
            ScrollView {
                VStack(spacing: 24) {
                    MiniAppIcon(app: app, size: 96)
                    VStack(alignment: .leading, spacing: 16) {
                        step(1, "Save the icon to your photos.")
                        Button(action: save) {
                            Label(isSaved ? "Icon Saved" : "Save Icon", systemImage: isSaved ? "checkmark" : "square.and.arrow.down")
                                .frame(maxWidth: .infinity)
                        }
                        .disabled(isSaved)
                        step(2, "In Shortcuts, add the action “Open Mini App” and choose \(app.title).")
                        step(3, "Tap \(Image(systemName: "info.circle")) for its details, then tap Add to Home Screen.")
                        step(4, "Name it \(app.title), tap its icon to choose the picture you saved, then tap Add.")
                        Button { openURL(URL(string: "shortcuts://create-shortcut")!) } label: {
                            Label("Open Shortcuts", systemImage: "arrow.up.forward.app").frame(maxWidth: .infinity)
                        }
                    }
                    .buttonStyle(.borderedProminent)
                    .controlSize(.large)
                }
                .padding(24)
            }
            .navigationTitle("Add to Home Screen")
            .navigationBarTitleDisplayMode(.inline)
            .toolbar {
                ToolbarItem(placement: .confirmationAction) { Button("Done") { dismiss() } }
            }
        }
        .sensoryFeedback(.success, trigger: isSaved)
        .alert("Couldn’t save the icon", isPresented: $saveFailed) {
            Button("Open Settings") { openURL(URL(string: UIApplication.openSettingsURLString)!) }
            Button("OK", role: .cancel) {}
        } message: {
            Text("Allow Mini Reader to add photos in Settings, then try again.")
        }
    }

    private func step(_ number: Int, _ text: LocalizedStringKey) -> some View {
        Label { Text(text) } icon: { Image(systemName: "\(number).circle.fill").foregroundStyle(.tint) }
    }

    /// Asks only to add a photo, so Mini Reader never sees the person’s library.
    private func save() {
        guard let png = app.iconImage()?.pngData() else { return saveFailed = true }
        Task {
            do {
                try await Self.addToPhotos(png)
                isSaved = true
            } catch {
                saveFailed = true
            }
        }
    }

    nonisolated private static func addToPhotos(_ png: Data) async throws {
        guard await PHPhotoLibrary.requestAuthorization(for: .addOnly) == .authorized else { throw CocoaError(.userCancelled) }
        try await PHPhotoLibrary.shared().performChanges {
            PHAssetCreationRequest.forAsset().addResource(with: .photo, data: png, options: nil)
        }
    }
}
