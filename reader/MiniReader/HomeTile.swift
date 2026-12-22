import SwiftUI

/// One icon with its name: a nano app, or a folder showing what’s inside.
struct HomeTile: View {
    static let iconSize: CGFloat = 64
    let item: HomeItem
    let library: Library
    var isFolderTarget = false
    var showsName = true

    private var isFavorite: Bool { !item.isFolder && library.isFavorite(item.id) }
    private var title: String { item.name ?? library.app(item.id)?.title ?? "" }

    var body: some View {
        VStack(spacing: 6) {
            icon.frame(width: Self.iconSize, height: Self.iconSize)
                .overlay(alignment: .topTrailing) {
                    if isFavorite {
                        Image(systemName: "heart.fill")
                            .font(.system(size: 11, weight: .bold))
                            .foregroundStyle(.white)
                            .frame(width: 22, height: 22)
                            .background(.red, in: .circle)
                            .offset(x: 7, y: -7)
                    }
                }
            Text(title)
                .font(.caption)
                .foregroundStyle(.primary)
                .lineLimit(1)
                .opacity(showsName ? 1 : 0)
        }
        .frame(maxWidth: .infinity)
        .contentShape(.rect)
        .accessibilityElement(children: .ignore)
        .accessibilityLabel(item.isFolder ? "\(title), folder, \(item.apps.count) nano apps" : isFavorite ? "\(title), favorite" : title)
    }

    @ViewBuilder private var icon: some View {
        if item.isFolder {
            folderBackground
                .scaleEffect(isFolderTarget ? 1.25 : 1)
                .overlay {
                    LazyVGrid(columns: Array(repeating: GridItem(.fixed(15), spacing: 3), count: 3), spacing: 3) {
                        ForEach(item.apps.prefix(9), id: \.self) { id in
                            if let app = library.app(id) { MiniAppIcon(app: app, size: 15) }
                        }
                    }
                    .frame(width: 51, height: 51, alignment: .top)
                }
        } else if let app = library.app(item.id) {
            MiniAppIcon(app: app)
                .scaleEffect(isFolderTarget ? 0.7 : 1)
                .background {
                    if isFolderTarget { folderBackground.scaleEffect(1.25).transition(.scale(scale: 0.8).combined(with: .opacity)) }
                }
        }
    }

    private var folderBackground: some View {
        RoundedRectangle(cornerRadius: Self.iconSize * 0.24, style: .continuous).fill(Color(.systemFill))
    }
}

/// A grid of tiles, used for the home screen and for an open folder.
struct HomeGrid: View {
    let items: [HomeItem]
    let editor: HomeEditor
    let isInFolder: Bool
    let onPlay: (MiniApp) -> Void

    private var library: Library { editor.library }

    var body: some View {
        LazyVGrid(columns: [GridItem(.adaptive(minimum: 76), spacing: 12)], spacing: 20) {
            ForEach(items) { item in
                tile(item)
                    .opacity(editor.drag?.id == item.id ? 0 : 1)
                    .onGeometryChange(for: CGRect.self) { $0.frame(in: HomeEditor.space) } action: { setFrame($0, for: item.id) }
                    .onDisappear { setFrame(nil, for: item.id) }
            }
        }
    }

    private func setFrame(_ frame: CGRect?, for id: UUID) {
        if isInFolder { editor.folderFrames[id] = frame } else { editor.homeFrames[id] = frame }
    }

    @ViewBuilder private func tile(_ item: HomeItem) -> some View {
        let isSelected = editor.selection.contains(item.id)
        let icon = HomeTile(item: item, library: library, isFolderTarget: editor.folderTarget == item.id)

        // No buttons in edit mode: `HomeTouches` handles taps and drags together.
        if editor.isEditing {
            icon
                .overlay(alignment: .top) { if !item.isFolder { badge(isSelected: isSelected) } }
                .modifier(Wiggle(seed: item.id.uuid.0))
                .accessibilityAddTraits(isSelected ? [.isButton, .isSelected] : .isButton)
                .accessibilityAction { editor.tap(item.id) }
                .accessibilityActions { if !item.isFolder { Button("Delete") { editor.deleting = [item.id] } } }
        } else {
            Button {
                if item.isFolder { editor.tap(item.id) } else if let app = library.app(item.id) { onPlay(app) }
            } label: { icon }
                .buttonStyle(.plain)
                .contextMenu { menu(item) }
        }
    }

    private func badge(isSelected: Bool) -> some View {
        Image(systemName: isSelected ? "checkmark.circle.fill" : "minus.circle.fill")
            .font(.system(size: 24))
            .symbolRenderingMode(.palette)
            .foregroundStyle(isSelected ? .white : Color(.label), isSelected ? Brand.hot : Color(.systemGray4))
            .frame(width: 44, height: 44)
            .offset(x: -HomeTile.iconSize / 2 + 4, y: -18)
            .accessibilityHidden(true)
    }

    @ViewBuilder private func menu(_ item: HomeItem) -> some View {
        Button("Edit Home Screen", systemImage: "apps.iphone") { editor.edit() }
        if item.isFolder {
            Button("Rename", systemImage: "pencil") { editor.name(item.id) }
        } else if let app = library.app(item.id) {
            let isFavorite = library.isFavorite(item.id)
            Button(isFavorite ? "Remove from Favorites" : "Favorite", systemImage: isFavorite ? "heart.slash" : "heart") {
                withAnimation(.snappy) { library.setFavorite(item.id, !isFavorite) }
            }
            if library.hasAllowedSensors(for: app) {
                Button("Reset Permissions", systemImage: "hand.raised") { library.forgetSensors(for: app) }
            }
            Button("Add to Home Screen", systemImage: "plus.app") { editor.addingToHomeScreen = app }
            Button("Delete", systemImage: "trash", role: .destructive) { editor.deleting = [item.id] }
        }
    }
}

/// The home screen’s edit-mode wiggle. Each icon has its own speed so they don’t move in step.
private struct Wiggle: ViewModifier {
    let seed: UInt8
    @State private var isTilted = false
    @Environment(\.accessibilityReduceMotion) private var reduceMotion

    func body(content: Content) -> some View {
        content
            .animation(.easeInOut(duration: 0.12 + Double(seed % 8) / 200).repeatForever()) { view in
                view.rotationEffect(.degrees(reduceMotion ? 0 : isTilted ? 1.4 : -1.4))
            }
            .onAppear { isTilted = true }
    }
}

/// An open folder: its name above a panel of apps, over the blurred home screen.
struct FolderView: View {
    let folder: HomeItem
    let editor: HomeEditor
    let onPlay: (MiniApp) -> Void
    @State private var name = ""
    @State private var contentHeight: CGFloat = 100
    @FocusState private var isFocused: Bool

    var body: some View {
        VStack(spacing: 20) {
            if editor.isEditing {
                TextField("Folder name", text: $name)
                    .focused($isFocused)
                    .submitLabel(.done)
                    .padding(.vertical, 10)
                    .background(.quaternary, in: .rect(cornerRadius: 14))
            } else {
                Text(folder.name ?? "").lineLimit(1)
            }
            ScrollView {
                HomeGrid(items: folder.apps.map(HomeItem.init(app:)), editor: editor, isInFolder: true, onPlay: onPlay)
                    .padding(20)
                    .onGeometryChange(for: CGFloat.self) { $0.size.height } action: { contentHeight = $0 }
            }
            .scrollBounceBehavior(.basedOnSize)
            .frame(maxHeight: contentHeight)
            .background(.regularMaterial, in: .rect(cornerRadius: 34))
            .clipShape(.rect(cornerRadius: 34))
            .onGeometryChange(for: CGRect.self) { $0.frame(in: HomeEditor.space) } action: { editor.folderPanel = $0 }
        }
        .font(.title.bold())
        .multilineTextAlignment(.center)
        .padding(24)
        .frame(maxWidth: .infinity, maxHeight: .infinity)
        .background {
            Rectangle().fill(.ultraThinMaterial).ignoresSafeArea()
                .onTapGesture { editor.closeFolder() }
                .accessibilityLabel("Close folder")
                .accessibilityAddTraits(.isButton)
        }
        .onAppear {
            name = folder.name ?? ""
            isFocused = editor.isNaming
        }
        .onChange(of: name) { _, new in
            let trimmed = new.trimmingCharacters(in: .whitespacesAndNewlines)
            editor.library.rename(folder.id, to: trimmed.isEmpty ? "Folder" : trimmed)
        }
        .onChange(of: editor.isNaming) { _, new in isFocused = new }
        .accessibilityAction(.escape) { editor.closeFolder() }
    }
}
