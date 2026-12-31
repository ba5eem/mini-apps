import SwiftUI

/// The first screen: a big button for the camera, then your nano apps, arranged like the iPhone’s
/// home screen. Tap an icon to play, hold one to rearrange. `RootView` decides what plays.
struct HomeView: View {
    @Bindable var editor: HomeEditor
    let onPlay: (MiniApp) -> Void
    /// Text from the paste button, which may or may not hold a nano app.
    let onPaste: (String) -> Void
    /// Opens the camera.
    let onScan: () -> Void
    /// Goes to the library.
    let onExplore: () -> Void
    /// Called when the Add to Home Screen sheet has gone, so something waiting behind it can show.
    let onSheetDismiss: () -> Void

    private var library: Library { editor.library }

    var body: some View {
        NavigationStack {
            ZStack {
                ScrollView {
                    VStack(alignment: .leading, spacing: 0) {
                        if !editor.isEditing { scanCard }
                        if library.apps.isEmpty {
                            emptyShelf
                        } else {
                            shelfHeading
                            HomeGrid(items: library.home, editor: editor, isInFolder: false, onPlay: onPlay)
                        }
                    }
                    .padding()
                }
                .background(Color(.systemGroupedBackground))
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
            .navigationTitle(editor.openFolder == nil ? "Home" : "")
            .navigationBarTitleDisplayMode(.inline)
            .toolbar {
                // The name stands where the title would be.
                ToolbarItem(placement: .principal) { Color.clear.frame(width: 1, height: 1).accessibilityHidden(true) }
                wordmark
                ToolbarItemGroup(placement: .topBarTrailing) {
                    if editor.isEditing {
                        Button("Done") { editor.done() }.bold()
                    } else {
                        if !library.apps.isEmpty {
                            editMenu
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
                if editor.isEditing {
                    editBar
                        .buttonBorderShape(.capsule)
                        .padding(.bottom, 8)
                }
            }
        }
        .sensoryFeedback(.impact, trigger: editor.drag?.id) { _, new in new != nil }
        .sensoryFeedback(.selection, trigger: editor.folderTarget) { _, new in new != nil }
        .sheet(item: $editor.addingToHomeScreen, onDismiss: onSheetDismiss) { AddToHomeScreenView(app: $0) }
        .alert(deleteTitle, isPresented: deleteIsAsked) {
            Button("Delete", role: .destructive) { editor.deleteConfirmed() }
            Button("Cancel", role: .cancel) { editor.deleting = [] }
        } message: {
            Text(editor.deleting.count == 1 ? "Its saved data goes too. You’ll need its QR code to add it again."
                                            : "Their saved data goes too. You’ll need their QR codes to add them again.")
        }
    }

    /// The logo and name are not a button, so they go without the glass that iOS 26 puts behind everything
    /// in a toolbar. That glass also left no room for the name, so it is held at its full width.
    @ToolbarContentBuilder private var wordmark: some ToolbarContent {
        #if compiler(>=6.2)
        if #available(iOS 26.0, *) {
            ToolbarItem(placement: .topBarLeading) { Wordmark().fixedSize() }
                .sharedBackgroundVisibility(.hidden)
        } else {
            ToolbarItem(placement: .topBarLeading) { Wordmark().fixedSize() }
        }
        #else
        ToolbarItem(placement: .topBarLeading) { Wordmark().fixedSize() }
        #endif
    }

    private var editMenu: some View {
        Menu("Edit") {
            Button("Move or Delete Apps", systemImage: "hand.tap") { editor.edit() }
            Section("Organize all apps") {
                Button("By Category", systemImage: "folder") { editor.organizeByCategory() }
                Button("Most Used First", systemImage: "chart.bar") { editor.organizeByUse() }
                if library.canUndoOrganizing {
                    Button("Undo Organizing", systemImage: "arrow.uturn.backward") { editor.undoOrganizing() }
                }
            }
        }
    }

    /// Clears the question if iOS closes it without a button. It waits a moment, so the Delete
    /// button still finds what it was asked to delete.
    private var deleteIsAsked: Binding<Bool> {
        Binding(get: { !editor.deleting.isEmpty }, set: { shown in
            if !shown { Task { @MainActor in editor.deleting = [] } }
        })
    }

    private var deleteTitle: String {
        if editor.deleting.count == 1, let app = editor.deleting.first.flatMap(library.app) { "Delete \(app.title)?" }
        else { "Delete \(editor.deleting.count) nano apps?" }
    }

    /// The one lit thing on the screen: it opens the camera. Paste sits beside it for a code that was copied.
    private var scanCard: some View {
        VStack(alignment: .leading, spacing: 14) {
            Button(action: onScan) {
                HStack(spacing: 16) {
                    VStack(alignment: .leading, spacing: 4) {
                        (Text("Scan a ").font(Brand.title(32, relativeTo: .title))
                         + Text("code.").font(Brand.italic(32, relativeTo: .title)))
                        Text("Point the camera at a Bitzy code and the app is yours.")
                            .font(.subheadline)
                            .opacity(0.75)
                            .multilineTextAlignment(.leading)
                    }
                    Spacer(minLength: 0)
                    Image(systemName: "qrcode.viewfinder")
                        .font(.system(size: 30, weight: .semibold))
                        .frame(width: 64, height: 64)
                        .background(Brand.hot, in: .circle)
                        .accessibilityHidden(true)
                }
                .foregroundStyle(.white)
                .padding(20)
                .frame(maxWidth: .infinity, alignment: .leading)
                .background(Brand.ink, in: .rect(cornerRadius: 28, style: .continuous))
                .overlay { RoundedRectangle(cornerRadius: 28, style: .continuous).strokeBorder(.white.opacity(0.12)) }
                .contentShape(.rect(cornerRadius: 28))
            }
            .buttonStyle(.plain)
            .accessibilityLabel("Scan a code")
            .accessibilityHint("Opens the camera")
            HStack(spacing: 10) {
                // The system paste button reads the clipboard without a permission prompt.
                PasteButton(payloadType: String.self) { texts in
                    Task { @MainActor in onPaste(texts.first ?? "") }
                }
                .buttonBorderShape(.capsule)
                .tint(.secondary)
                Text("a code you copied")
                    .font(.subheadline)
                    .foregroundStyle(.secondary)
            }
        }
        .padding(.bottom, 28)
    }

    private var shelfHeading: some View {
        HStack(alignment: .firstTextBaseline) {
            Text("Your nano apps")
                .font(.title3.bold())
                .accessibilityAddTraits(.isHeader)
            Spacer()
            Text("\(library.apps.count) · all offline")
                .font(.footnote.monospaced())
                .foregroundStyle(.secondary)
        }
        .padding(.bottom, 18)
    }

    /// Shown until the first nano app is kept.
    private var emptyShelf: some View {
        VStack(spacing: 0) {
            Mosaic(ink: .primary)
                .frame(width: 120)
            Text("Nothing here yet")
                .font(.title3.bold())
                .padding(.top, 18)
            Text("Scan a code, or pick something from the library. Every app is a few kilobytes and stays on this iPhone.")
                .font(.subheadline)
                .foregroundStyle(.secondary)
                .multilineTextAlignment(.center)
                .padding(.top, 6)
            Button(action: onExplore) {
                Label("Explore the library", systemImage: "sparkles")
            }
            .buttonStyle(.ink)
            .padding(.top, 18)
        }
        .padding(24)
        .frame(maxWidth: .infinity)
        .background(Color(.secondarySystemGroupedBackground), in: .rect(cornerRadius: 28, style: .continuous))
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
