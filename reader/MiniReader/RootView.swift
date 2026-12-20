import SwiftUI

/// The whole app. The camera comes first; the collection, a nano app that was just found and the
/// welcome are laid over it. This is the one place that decides what plays.
struct RootView: View {
    @State private var editor: HomeEditor
    @State private var playing: MiniApp?
    /// Plays once the sheet in front of it has closed.
    @State private var waiting: MiniApp?
    @State private var found: Found?
    @State private var showsCollection = false
    @State private var pause = ScanPauseBox()
    @State private var problem: String?

    init(library: Library = .shared) { _editor = State(initialValue: HomeEditor(library: library)) }
    private var library: Library { editor.library }

    private var cameraIsFree: Bool {
        !library.needsWelcome && found == nil && playing == nil && !showsCollection
    }

    var body: some View {
        ZStack {
            ScanScreen(library: library, isActive: cameraIsFree, pause: pause, onFound: show, onPaste: open) {
                withAnimation(.snappy) { showsCollection = true }
            }
            .accessibilityHidden(!cameraIsFree)

            if showsCollection {
                HomeView(editor: editor, onPlay: { playing = $0 }, onPaste: open, onScan: closeCollection, onSheetDismiss: playWaiting)
                    .transition(.move(edge: .bottom))
                    .zIndex(1)
                    .accessibilityHidden(found != nil)
            }
            if let found {
                FoundView(found: found, isNew: library.app(found.app.storageID) == nil,
                          onOpen: { finish(found, keep: true, play: true) },
                          onKeep: { finish(found, keep: true, play: false) },
                          onClose: { finish(found, keep: false, play: false) })
                    .id(found.id)
                    .transition(.move(edge: .bottom))
                    .zIndex(2)
            }
            if library.needsWelcome {
                WelcomeView { withAnimation { library.welcomed() } }
                    .transition(.opacity)
                    .zIndex(3)
            }
        }
        .tint(Color.primary)
        .sensoryFeedback(.success, trigger: found?.id) { _, new in new != nil }
        .fullScreenCover(item: $playing) { PlayerView(app: $0, library: library).id($0.id) }
        .onChange(of: Launcher.shared.requested, initial: true) { _, app in
            guard let app else { return }
            Launcher.shared.requested = nil
            play(app)
        }
        .onOpenURL { open($0.absoluteString) }   // from the Camera, or an Add button on a web page
        .alert("Couldn’t open that", isPresented: .constant(problem != nil)) {
            Button("OK") { problem = nil }
        } message: {
            Text(problem ?? "")
        }
    }

    /// Shows what was found, over whatever is on screen. Nothing runs yet.
    private func show(_ new: Found) {
        playing = nil   // a link can arrive while something is playing
        waiting = nil
        editor.done()
        editor.deleting = []
        editor.addingToHomeScreen = nil
        library.welcomed()
        withAnimation(.snappy) { found = new }
    }

    /// Reads pasted text or a `miniapp:` link.
    private func open(_ text: String) {
        do { show(try Found(text: text)) } catch { problem = error.localizedDescription }
    }

    /// Closes the found screen, keeping and playing the nano app if asked.
    private func finish(_ found: Found, keep: Bool, play: Bool) {
        if keep { library.add(found.app) }
        pause.value.dismiss(found.id)
        withAnimation(.snappy) { self.found = nil }
        if play { playing = found.app }
    }

    private func closeCollection() {
        editor.done()
        editor.closeFolder()
        withAnimation(.snappy) { showsCollection = false }
    }

    /// Plays an app asked for from Shortcuts or Siri, closing whatever is in the way first.
    private func play(_ app: MiniApp) {
        editor.done()
        editor.deleting = []
        library.welcomed()
        found = nil
        if editor.addingToHomeScreen != nil {
            waiting = app
            editor.addingToHomeScreen = nil
        } else {
            playing = app
        }
    }

    /// The player can only appear once the sheet has gone.
    private func playWaiting() {
        guard let waiting else { return }
        playing = waiting
        self.waiting = nil
    }
}

@main
struct MiniReaderApp: App {
    init() {
        Library.shared.onChange = { MiniReaderShortcuts.updateAppShortcutParameters() }
        MiniReaderShortcuts.updateAppShortcutParameters()
    }

    var body: some Scene {
        WindowGroup { RootView() }
    }
}
