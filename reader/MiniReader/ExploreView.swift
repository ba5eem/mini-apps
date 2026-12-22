import SwiftUI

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

    private var ink: Color { app.prefersDarkText ? Brand.ink : .white }
    private var isInstalled: Bool { unpacked.map { library.app($0.storageID) != nil } ?? false }

    var body: some View {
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
                } else {
                    Button(action: install) {
                        Label("Install", systemImage: "arrow.down.circle.fill").frame(maxWidth: .infinity)
                    }
                    .buttonStyle(.ink(fill: ink, text: app.color))
                }
            }
            .padding(.top, 18)
            Label("Swipe up for more", systemImage: "chevron.up")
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
        .sensoryFeedback(.success, trigger: justInstalled) { _, new in new }
        .onAppear { if unpacked == nil { unpacked = try? MiniApp(qrText: app.link) } }
    }

    /// Keeps the nano app in the collection. It is the same thing scanning its code would add.
    private func install() {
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
