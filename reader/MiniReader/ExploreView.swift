import SwiftUI
import UIKit

/// One nano app from the library that ships inside Bitzy. `Explore.json` is written by
/// `tools/build-site.js` from the same catalog as the website, so nothing is fetched.
nonisolated struct ExploreApp: Decodable, Identifiable, Equatable, Sendable {
    let title: String
    let emoji: String
    /// The app’s color, as `#rrggbb`.
    let hex: String
    let prefersDarkText: Bool
    let about: String
    /// Such as “1.4”.
    let kb: String
    /// The category with its emoji, such as “🎮 Games”.
    let group: String
    /// The same `miniapp:` text the app’s QR code holds.
    let link: String
    var id: String { link }

    enum CodingKeys: String, CodingKey {
        case title = "t", emoji = "i", hex = "c", prefersDarkText = "d", about = "a", kb, group = "g", link = "l"
    }

    var color: Color {
        let value = UInt32(hex.dropFirst(), radix: 16) ?? 0x333333
        return Color(red: Double(value >> 16 & 0xFF) / 255, green: Double(value >> 8 & 0xFF) / 255, blue: Double(value & 0xFF) / 255)
    }

    static func bundled() -> [ExploreApp] {
        guard let url = Bundle.main.url(forResource: "Explore", withExtension: "json"),
              let data = try? Data(contentsOf: url) else { return [] }
        return (try? JSONDecoder().decode([ExploreApp].self, from: data)) ?? []
    }

    /// Each nano app's category by its title, without the emoji: “Orbit” is in “Games”.
    static func categories() -> [String: String] {
        var categories: [String: String] = [:]
        for app in bundled() {
            let name = app.group.drop { $0 != " " }.dropFirst()
            if !name.isEmpty { categories[app.title] = String(name) }
        }
        return categories
    }
}

/// The library, one nano app to a screen. Swipe up for the next one, like short videos.
struct ExploreView: View {
    let library: Library
    let onPlay: (MiniApp) -> Void
    /// Called with a message when a nano app from the library can’t be read.
    let onProblem: (String) -> Void

    @State private var all: [ExploreApp] = []
    /// The category being shown, or nil for all of them.
    @State private var group: String?
    @State private var current: ExploreApp.ID?
    @State private var hasLoaded = false

    private var shown: [ExploreApp] { group.map { wanted in all.filter { $0.group == wanted } } ?? all }
    /// The categories by name, with the bigger Plus games first.
    private var groups: [String] {
        var seen = Set<String>()
        let names = all.map(\.group).filter { !$0.isEmpty && seen.insert($0).inserted }.sorted { $0.dropFirst(2) < $1.dropFirst(2) }
        return names.filter { $0.hasSuffix(" Plus") } + names.filter { !$0.hasSuffix(" Plus") }
    }
    private var currentApp: ExploreApp? { shown.first { $0.id == current } ?? shown.first }

    var body: some View {
        // The pages fill the whole screen, so each one is told where the status bar and the tab bar are.
        GeometryReader { box in
            ScrollView(.vertical) {
                LazyVStack(spacing: 0) {
                    ForEach(shown) { app in
                        ExploreCard(app: app, library: library, isFirst: app.id == shown.first?.id, insets: box.safeAreaInsets,
                                    onPlay: onPlay, onProblem: onProblem)
                            .containerRelativeFrame([.horizontal, .vertical])
                            .id(app.id)
                    }
                }
                .scrollTargetLayout()
            }
            .scrollTargetBehavior(.paging)
            .scrollIndicators(.hidden)
            .scrollPosition(id: $current)
            .ignoresSafeArea()
        }
        .background((currentApp?.color ?? Brand.ink).ignoresSafeArea())
        .animation(.easeOut(duration: 0.25), value: currentApp?.hex)
        .overlay(alignment: .topTrailing) { if !all.isEmpty { filter } }
        .overlay {
            if hasLoaded && all.isEmpty {
                ContentUnavailableView("The library is missing", systemImage: "square.grid.3x3",
                                       description: Text("This copy of Bitzy was built without it."))
            }
        }
        .task {
            guard !hasLoaded else { return }
            // A new order each time Bitzy starts, so there is always something unseen at the top.
            // The file is well over a megabyte, so it is read off the main thread.
            all = await Task.detached { ExploreApp.bundled().shuffled() }.value
            hasLoaded = true
        }
    }

    private var filter: some View {
        let ink = currentApp?.prefersDarkText == true ? Brand.ink : Color.white
        return Menu {
            Picker("Show", selection: $group) {
                Text("Everything (\(all.count))").tag(String?.none)
                ForEach(groups, id: \.self) { Text($0).tag(String?.some($0)) }
            }
        } label: {
            Label(group ?? "Everything", systemImage: "line.3.horizontal.decrease")
                .font(.subheadline.weight(.semibold))
                .foregroundStyle(ink)
                .padding(.horizontal, 14)
                .frame(minHeight: 44)
                .background(ink.opacity(0.14), in: .capsule)
                .contentShape(.capsule)
        }
        .padding(.horizontal)
        .padding(.top, 4)
        .onChange(of: group) { current = shown.first?.id }
        .accessibilityLabel("Show \(group ?? "everything")")
    }
}

/// One screen of the library, in the nano app’s own color. Nothing runs until Open is tapped.
/// Swiping it to the right installs the nano app, like the button.
private struct ExploreCard: View {
    let app: ExploreApp
    let library: Library
    let isFirst: Bool
    let insets: EdgeInsets
    let onPlay: (MiniApp) -> Void
    let onProblem: (String) -> Void

    /// The nano app itself, unpacked when the card comes into view.
    @State private var unpacked: MiniApp?
    @State private var justInstalled = false
    @State private var heartTaps = 0
    /// How far the finger has pulled the card to the right.
    @State private var pull: CGFloat = 0
    /// How far it has to go before letting go installs.
    private static let enough: CGFloat = 110

    private var ink: Color { app.prefersDarkText ? Brand.ink : .white }
    private var isInstalled: Bool { unpacked.map { library.app($0.storageID) != nil } ?? false }
    private var isFavorite: Bool { unpacked.map { library.isFavorite($0.storageID) } ?? false }
    private var willInstall: Bool { pull >= Self.enough && !isInstalled }
    /// The card follows the finger, then gets heavier. One that is already installed hardly moves.
    private var shift: CGFloat {
        if isInstalled { min(pull * 0.25, 60) } else { min(pull, Self.enough) + max(0, pull - Self.enough) * 0.3 }
    }

    var body: some View {
        card
            .offset(x: shift)
            .background(alignment: .leading) { if shift > 0 { behind } }
            .clipped()
            .gesture(SwipeRight { pull = $0 } onEnd: { finished in
                let installs = finished && willInstall
                withAnimation(.snappy) { pull = 0 }
                if installs { install() }
            })
            .sensoryFeedback(.impact, trigger: willInstall) { _, new in new }
            .sensoryFeedback(.success, trigger: justInstalled) { _, new in new }
            .sensoryFeedback(.selection, trigger: heartTaps)
            .onAppear { if unpacked == nil { unpacked = try? MiniApp(qrText: app.link) } }
    }

    /// What shows beside the card while it is pulled.
    private var behind: some View {
        Image(systemName: isInstalled ? "checkmark" : willInstall ? "arrow.down.circle.fill" : "arrow.down.circle")
            .font(.system(size: 34, weight: .semibold))
            .foregroundStyle(.white)
            .scaleEffect(willInstall ? 1.2 : 1)
            .animation(.snappy(duration: 0.2), value: willInstall)
            .frame(width: shift)
            .frame(maxWidth: .infinity, maxHeight: .infinity, alignment: .leading)
            .background(willInstall ? Brand.hot : Brand.ink)
            .accessibilityHidden(true)
    }

    private var card: some View {
        VStack(alignment: .leading, spacing: 0) {
            Spacer(minLength: 56)
            Text(app.emoji)
                .font(.system(size: 132))
                .frame(maxWidth: .infinity)
                .accessibilityHidden(true)
            Spacer(minLength: 16)
            Text(app.group)
                .font(.footnote.monospaced())
                .padding(.horizontal, 10)
                .padding(.vertical, 5)
                .background(ink.opacity(0.14), in: .capsule)
            Text(app.title)
                .font(Brand.title(40))
                .lineLimit(2)
                .minimumScaleFactor(0.6)
                .padding(.top, 10)
                .accessibilityAddTraits(.isHeader)
            Text(app.about)
                .font(.body)
                .lineLimit(4)
                .padding(.top, 6)
            Text("\(app.kb) KB · works with no signal")
                .font(.footnote.monospaced())
                .opacity(0.8)
                .padding(.top, 10)
            HStack(spacing: 12) {
                if isInstalled {
                    Button { if let unpacked { onPlay(unpacked) } } label: {
                        Text("Open").frame(maxWidth: .infinity)
                    }
                    .buttonStyle(.ink(fill: ink, text: app.color))
                    Label("Installed", systemImage: "checkmark.circle.fill")
                        .font(.subheadline.weight(.semibold))
                        .lineLimit(1)
                        .fixedSize()
                } else {
                    Button(action: install) {
                        Label("Install", systemImage: "arrow.down.circle.fill").frame(maxWidth: .infinity)
                    }
                    .buttonStyle(.ink(fill: ink, text: app.color))
                }
                heart
            }
            .padding(.top, 18)
            Text("Swipe right to install, up for more")
                .font(.footnote.weight(.medium))
                .frame(maxWidth: .infinity)
                .padding(.top, 14)
                .opacity(isFirst ? 0.8 : 0)
                .accessibilityHidden(!isFirst)
        }
        .buttonStyle(.plain)
        .foregroundStyle(ink)
        .padding(.horizontal, 24)
        .padding(.top, insets.top)
        .padding(.bottom, insets.bottom + 16)
        .frame(maxWidth: .infinity, maxHeight: .infinity, alignment: .leading)
        .background(app.color)
    }

    /// Puts the nano app at the top of the home screen, installing it first if it isn't there yet.
    private var heart: some View {
        Button {
            let wanted = !isFavorite
            heartTaps += 1
            install()
            if let unpacked { withAnimation(.snappy) { library.setFavorite(unpacked.storageID, wanted) } }
        } label: {
            Image(systemName: isFavorite ? "heart.fill" : "heart")
                .font(.title3.weight(.semibold))
                .frame(width: 52, height: 52)
                .background(ink.opacity(0.14), in: .circle)
                .contentShape(.circle)
        }
        .accessibilityLabel(isFavorite ? "Remove from favorites" : "Favorite")
        .accessibilityHint(isFavorite ? "" : "Installs it and puts it at the top of your home screen")
    }

    /// Keeps the nano app in the collection. It is the same thing scanning its code would add.
    private func install() {
        guard !isInstalled else { return }
        do {
            let found = try unpacked ?? MiniApp(qrText: app.link)
            unpacked = found
            withAnimation(.snappy) { library.add(found) }
            justInstalled = true
        } catch {
            onProblem(error.localizedDescription)
        }
    }
}

/// A drag to the right. It uses UIKit so that it only starts on a sideways drag, and the pages keep
/// every other one: a SwiftUI drag on a page would stop them from scrolling.
private struct SwipeRight: UIGestureRecognizerRepresentable {
    /// How far the finger has gone, never less than nothing.
    let onMove: (CGFloat) -> Void
    /// Called when the finger lifts. False if iOS stopped the drag instead.
    let onEnd: (Bool) -> Void

    func makeCoordinator(converter: CoordinateSpaceConverter) -> Coordinator { Coordinator() }

    func makeUIGestureRecognizer(context: Context) -> UIPanGestureRecognizer {
        let pan = UIPanGestureRecognizer()
        pan.maximumNumberOfTouches = 1
        pan.delegate = context.coordinator
        return pan
    }

    func handleUIGestureRecognizerAction(_ pan: UIPanGestureRecognizer, context: Context) {
        switch pan.state {
        case .began, .changed: onMove(max(0, pan.translation(in: pan.view).x))
        case .ended: onEnd(true)
        case .cancelled, .failed: onEnd(false)
        default: break
        }
    }

    final class Coordinator: NSObject, UIGestureRecognizerDelegate {
        func gestureRecognizerShouldBegin(_ recognizer: UIGestureRecognizer) -> Bool {
            guard let pan = recognizer as? UIPanGestureRecognizer else { return false }
            let speed = pan.velocity(in: pan.view)
            return speed.x > 0 && speed.x > abs(speed.y) * 1.5
        }

        /// The pages wait until this has seen which way the finger is going.
        func gestureRecognizer(_ recognizer: UIGestureRecognizer, shouldBeRequiredToFailBy other: UIGestureRecognizer) -> Bool {
            other is UIPanGestureRecognizer
        }
    }
}
