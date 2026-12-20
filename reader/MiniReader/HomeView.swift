import SwiftUI

/// Your collection, arranged like the iPhone’s home screen: tap an icon to play, or scan a code to add one.
struct HomeView: View {
    @State private var editor: HomeEditor
    @State private var playing: MiniApp?
    @State private var isScanning = false
    @State private var scanned: MiniApp?
    @State private var linkError: String?

    init(library: Library = .shared) { _editor = State(initialValue: HomeEditor(library: library)) }
    private var library: Library { editor.library }

    var body: some View {
        NavigationStack {
            ZStack {
                ScrollView {
                    HomeGrid(items: library.home, editor: editor, isInFolder: false) { playing = $0 }
                        .padding()
                }
                .accessibilityHidden(editor.openFolder != nil)
                if let id = editor.openFolder, let folder = library.item(id) {
                    FolderView(folder: folder, editor: editor) { playing = $0 }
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
                    ContentUnavailableView("No mini apps yet", systemImage: "qrcode",
                                           description: Text("Scan a code, or paste one you copied."))
                }
            }
            .navigationTitle(editor.openFolder == nil ? "Mini Reader" : "")
            .toolbar {
                if editor.isEditing {
                    Button("Done") { editor.done() }.bold()
                } else if !library.apps.isEmpty {
                    Button("Edit") { editor.edit() }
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
        .sheet(isPresented: $isScanning, onDismiss: playScanned) {
            ScanView { app in
                library.add(app)
                scanned = app
                isScanning = false
            }
        }
        .sheet(item: $editor.addingToHomeScreen, onDismiss: playScanned) { AddToHomeScreenView(app: $0) }
        .fullScreenCover(item: $playing) { PlayerView(app: $0, library: library).id($0.id) }
        .onChange(of: Launcher.shared.requested, initial: true) { _, app in
            guard let app else { return }
            Launcher.shared.requested = nil
            play(app)
        }
        .onOpenURL { open($0.absoluteString) }   // from the Camera, or an Add button on a web page
        .alert(deleteTitle, isPresented: .constant(!editor.deleting.isEmpty)) {
            Button("Delete", role: .destructive) { editor.deleteConfirmed() }
            Button("Cancel", role: .cancel) { editor.deleting = [] }
        } message: {
            Text(editor.deleting.count == 1 ? "Its saved data goes too. You’ll need its QR code to add it again."
                                            : "Their saved data goes too. You’ll need their QR codes to add them again.")
        }
        .alert("Couldn’t open that", isPresented: .constant(linkError != nil)) {
            Button("OK") { linkError = nil }
        } message: {
            Text(linkError ?? "")
        }
    }

    private var deleteTitle: String {
        if editor.deleting.count == 1, let app = editor.deleting.first.flatMap(library.app) { "Delete \(app.title)?" }
        else { "Delete \(editor.deleting.count) mini apps?" }
    }

    private var addBar: some View {
        HStack(spacing: 12) {
            Button { isScanning = true } label: {
                Label("Scan", systemImage: "qrcode.viewfinder")
                    .font(.title3.bold())
                    .padding(.horizontal, 20)
                    .padding(.vertical, 8)
            }
            .buttonStyle(.borderedProminent)
            // The system paste button reads the clipboard without a permission prompt.
            PasteButton(payloadType: String.self) { texts in
                Task { @MainActor in open(texts.first ?? "") }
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

    /// The player can only appear once the sheet has gone.
    private func playScanned() {
        guard let scanned else { return }
        playing = scanned
        self.scanned = nil
    }

    /// Plays an app asked for from outside, closing whatever is in the way first.
    private func play(_ app: MiniApp) {
        editor.done()
        editor.deleting = []
        if isScanning || editor.addingToHomeScreen != nil {
            scanned = app
            isScanning = false
            editor.addingToHomeScreen = nil
        } else {
            playing = app
        }
    }

    private func open(_ text: String) {
        do {
            let app = try MiniApp(qrText: text)
            library.add(app)
            play(app)
        } catch {
            linkError = error.localizedDescription
        }
    }
}

@main
struct MiniReaderApp: App {
    init() {
        Library.shared.onChange = { MiniReaderShortcuts.updateAppShortcutParameters() }
        MiniReaderShortcuts.updateAppShortcutParameters()
    }

    var body: some Scene {
        WindowGroup { HomeView() }
    }
}
