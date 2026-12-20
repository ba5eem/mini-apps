import SwiftUI

/// Your collection, arranged like the iPhone’s home screen: tap an icon to play, hold one to rearrange.
/// It sits over the camera, and `RootView` decides what plays.
struct HomeView: View {
    @Bindable var editor: HomeEditor
    let onPlay: (MiniApp) -> Void
    /// Text from the paste button, which may or may not hold a nano app.
    let onPaste: (String) -> Void
    /// Back to the camera.
    let onScan: () -> Void
    /// Called when the Add to Home Screen sheet has gone, so something waiting behind it can show.
    let onSheetDismiss: () -> Void

    private var library: Library { editor.library }

    var body: some View {
        NavigationStack {
            ZStack {
                ScrollView {
                    HomeGrid(items: library.home, editor: editor, isInFolder: false, onPlay: onPlay)
                        .padding()
                }
                .accessibilityHidden(editor.openFolder != nil)
                if let id = editor.openFolder, let folder = library.item(id) {
                    FolderView(folder: folder, editor: editor, onPlay: onPlay)
                        .id(id)
                        .transition(.scale(scale: 0.9).combined(with: .opacity))
                }
                if let drag = editor.drag {
                    HomeTile(item: library.item(drag.id) ?? HomeItem(app: drag.id), library: library, showsName: false)
                        .frame(width: 80)
                        .scaleEffect(editor.folderTarget == nil ? 1.12 : 0.85)
                        .shadow(color: .black.opacity(0.25), radius: 10, y: 6)
                        .position(x: drag.center.x, y: drag.center.y + 11)   // the name hangs below the icon
                        .allowsHitTesting(false)
                        .accessibilityHidden(true)
                }
            }
            .coordinateSpace(HomeEditor.space)
            .background(HomeTouches(editor: editor, isEditing: editor.isEditing))
            .onGeometryChange(for: CGSize.self) { $0.size } action: { editor.size = $0 }
            .overlay {
                if library.apps.isEmpty {
                    ContentUnavailableView("Nothing found yet", systemImage: "qrcode",
                                           description: Text("Scan a code, or paste one you copied."))
                }
            }
            .navigationTitle(editor.openFolder == nil ? "Collection" : "")
            .toolbar {
                ToolbarItem(placement: .topBarLeading) {
                    Button("Back to Scanning", systemImage: "chevron.down", action: onScan)
                }
                ToolbarItemGroup(placement: .topBarTrailing) {
                    if editor.isEditing {
                        Button("Done") { editor.done() }.bold()
                    } else {
                        if !library.apps.isEmpty {
                            Button("Edit") { editor.edit() }
                        }
                        NavigationLink {
                            SettingsView(library: library)
                        } label: {
                            Label("Settings", systemImage: "gearshape")
                        }
                    }
                }
            }
            .safeAreaInset(edge: .bottom) {
                Group { if editor.isEditing { editBar } else { addBar } }
                    .buttonBorderShape(.capsule)
                    .padding(.bottom, 8)
            }
        }
        .sensoryFeedback(.impact, trigger: editor.drag?.id) { _, new in new != nil }
        .sensoryFeedback(.selection, trigger: editor.folderTarget) { _, new in new != nil }
        .sheet(item: $editor.addingToHomeScreen, onDismiss: onSheetDismiss) { AddToHomeScreenView(app: $0) }
        .alert(deleteTitle, isPresented: .constant(!editor.deleting.isEmpty)) {
            Button("Delete", role: .destructive) { editor.deleteConfirmed() }
            Button("Cancel", role: .cancel) { editor.deleting = [] }
        } message: {
            Text(editor.deleting.count == 1 ? "Its saved data goes too. You’ll need its QR code to add it again."
                                            : "Their saved data goes too. You’ll need their QR codes to add them again.")
        }
    }

    private var deleteTitle: String {
        if editor.deleting.count == 1, let app = editor.deleting.first.flatMap(library.app) { "Delete \(app.title)?" }
        else { "Delete \(editor.deleting.count) nano apps?" }
    }

    private var addBar: some View {
        HStack(spacing: 12) {
            Button(action: onScan) {
                Label("Scan", systemImage: "qrcode.viewfinder").font(.title3.bold())
            }
            .buttonStyle(.ink)
            // The system paste button reads the clipboard without a permission prompt.
            PasteButton(payloadType: String.self) { texts in
                Task { @MainActor in onPaste(texts.first ?? "") }
            }
            .controlSize(.large)
            .tint(.secondary)
        }
    }

    /// Tap icons to select them, then act on all of them at once.
    private var editBar: some View {
        let count = editor.selection.count
        return HStack(spacing: 12) {
            if count == 0 {
                Text("Tap to select, or drag to move")
                    .font(.subheadline.weight(.medium))
                    .padding(.horizontal, 16)
                    .padding(.vertical, 12)
                    .background(.regularMaterial, in: .capsule)
            } else {
                Menu {
                    Button("New Folder", systemImage: "folder.badge.plus") { editor.moveSelectionToNewFolder() }
                    if editor.openFolder != nil {
                        Button("Home Screen", systemImage: "apps.iphone") { editor.moveSelectionToHome() }
                    }
                    ForEach(library.folders.filter { $0.id != editor.openFolder }) { folder in
                        Button(folder.name ?? "", systemImage: "folder") { editor.moveSelection(to: folder.id) }
                    }
                } label: {
                    Label("Move", systemImage: "folder").padding(.horizontal, 8)
                }
                .buttonStyle(.bordered)
                Button(role: .destructive) { editor.deleting = editor.selection } label: {
                    Label("Delete \(count)", systemImage: "trash").padding(.horizontal, 8)
                }
                .buttonStyle(.borderedProminent)
                .tint(.red)
            }
        }
        .controlSize(.large)
        .font(.headline)
    }
}
