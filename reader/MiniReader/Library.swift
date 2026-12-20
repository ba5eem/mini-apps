import Foundation
import Observation

/// One spot on the home screen: a nano app, or a folder when it has a name.
nonisolated struct HomeItem: Codable, Identifiable, Equatable, Sendable {
    let id: UUID
    var name: String?
    var apps: [UUID]
    var isFolder: Bool { name != nil }

    init(app: UUID) { (id, apps) = (app, [app]) }
    init(folder name: String, apps: [UUID]) { (id, self.name, self.apps) = (UUID(), name, apps) }
}

/// The nano apps on the phone, and how the person has arranged them.
@Observable
final class Library {
    static let shared = Library()
    private(set) var apps: [MiniApp]
    private(set) var home: [HomeItem]
    private var byID: [UUID: MiniApp]
    private let defaults: UserDefaults
    private static let key = "miniApps"
    private static let homeKey = "homeScreen"

    /// Sensors the person has said yes to, by nano app. Tied to the exact code, so a changed
    /// or copycat app has to ask again.
    private var allowed: [String: [String]]
    private static let allowedKey = "allowedSensors"

    /// True once the person has been past the welcome screen.
    private var isWelcomed: Bool
    private static let welcomedKey = "welcomed"

    init(defaults: UserDefaults = .standard) {
        func load<T: Decodable>(_ key: String) -> [T] {
            defaults.data(forKey: key).flatMap { try? JSONDecoder().decode([T].self, from: $0) } ?? []
        }
        self.defaults = defaults
        isWelcomed = defaults.bool(forKey: Self.welcomedKey)
        allowed = defaults.dictionary(forKey: Self.allowedKey) as? [String: [String]] ?? [:]
        let apps: [MiniApp] = load(Self.key)
        self.apps = apps
        let byID = Dictionary(apps.map { ($0.storageID, $0) }, uniquingKeysWith: { first, _ in first })

        self.byID = byID

        // Every app appears exactly once, even if the saved layout is missing or out of date.
        var unplaced = Set(byID.keys)
        var home: [HomeItem] = load(Self.homeKey)
        for i in home.indices { home[i].apps.removeAll { unplaced.remove($0) == nil } }
        home.removeAll { $0.apps.isEmpty }
        home += apps.map(\.storageID).filter { unplaced.remove($0) != nil }.map(HomeItem.init(app:))
        self.home = home
    }

    func app(_ id: UUID) -> MiniApp? { byID[id] }
    func item(_ id: UUID) -> HomeItem? { home.first { $0.id == id } }
    var folders: [HomeItem] { home.filter(\.isFolder) }

    /// New apps go last, like on the iPhone’s home screen. One that’s already here stays put.
    func add(_ app: MiniApp) {
        let id = app.storageID
        guard byID[id] == nil else { return }
        byID[id] = app
        apps.append(app)
        home.append(HomeItem(app: id))
        save()
    }

    func remove(_ ids: Set<UUID>) {
        apps.removeAll { ids.contains($0.storageID) }
        for id in ids {
            byID[id] = nil
            allowed[id.uuidString] = nil
        }
        takeOut(ids)
        save()
        defaults.set(allowed, forKey: Self.allowedKey)
    }

    // MARK: Welcome

    /// The welcome shows once, and never to someone who already has nano apps.
    var needsWelcome: Bool { !isWelcomed && apps.isEmpty }

    func welcomed() {
        guard !isWelcomed else { return }
        isWelcomed = true
        defaults.set(true, forKey: Self.welcomedKey)
    }

    // MARK: Arranging

    /// Moves an app or folder next to another one, on the home screen or inside a folder.
    func move(_ id: UUID, beside other: UUID, after: Bool) {
        guard id != other else { return }
        if item(other) != nil {
            let moving = item(id) ?? HomeItem(app: id)
            takeOut([id])
            guard let i = home.firstIndex(where: { $0.id == other }) else { return }
            home.insert(moving, at: after ? i + 1 : i)
        } else if item(id)?.isFolder != true, home.contains(where: { $0.apps.contains(other) }) {
            takeOut([id])
            guard let f = home.firstIndex(where: { $0.apps.contains(other) }),
                  let i = home[f].apps.firstIndex(of: other) else { return }
            home[f].apps.insert(id, at: after ? i + 1 : i)
        }
        saveHome()
    }

    /// Puts apps in a folder. If `target` is an app, the two become a new folder in its place.
    @discardableResult
    func put(_ ids: [UUID], into target: UUID) -> UUID? {
        guard let found = item(target) else { return nil }
        let moving = ids.filter { $0 != target && byID[$0] != nil }
        guard !moving.isEmpty else { return nil }
        let folder = found.isFolder ? found : HomeItem(folder: "Folder", apps: [target])
        if let i = home.firstIndex(where: { $0.id == target }) { home[i] = folder }
        // Add before taking out, so a folder whose apps are all “moving” into itself survives.
        if let i = home.firstIndex(where: { $0.id == folder.id }) {
            home[i].apps = home[i].apps.filter { !moving.contains($0) } + moving
        }
        takeOut(Set(moving), except: folder.id)
        saveHome()
        return folder.id
    }

    func newFolder(with ids: [UUID]) -> UUID? {
        let ids = ids.filter { byID[$0] != nil }
        guard !ids.isEmpty else { return nil }
        let folder = HomeItem(folder: "Folder", apps: ids)
        let spot = home.firstIndex { !Set($0.apps).isDisjoint(with: ids) } ?? home.endIndex
        home.insert(folder, at: spot)
        takeOut(Set(ids), except: folder.id)
        saveHome()
        return folder.id
    }

    /// Takes apps out of their folders, leaving them after the folder or at the end.
    func moveToHome(_ ids: [UUID]) {
        for id in ids where item(id) == nil && byID[id] != nil {
            guard let f = home.firstIndex(where: { $0.apps.contains(id) }) else { continue }
            home.insert(HomeItem(app: id), at: f + 1)
            takeOut([id], except: id)
        }
        saveHome()
    }

    func rename(_ folder: UUID, to name: String) {
        guard let i = home.firstIndex(where: { $0.id == folder && $0.isFolder }) else { return }
        home[i].name = name
        saveHome()
    }

    /// Removes things from wherever they are. Folders left empty go away.
    private func takeOut(_ ids: Set<UUID>, except kept: UUID? = nil) {
        for i in home.indices where home[i].id != kept { home[i].apps.removeAll(where: ids.contains) }
        home.removeAll { $0.apps.isEmpty || (ids.contains($0.id) && $0.id != kept) }
    }

    // MARK: Sensors

    func isAllowed(_ sensor: Hardware.Sensor, for app: MiniApp) -> Bool {
        allowed[app.storageID.uuidString]?.contains(sensor.rawValue) ?? false
    }

    func hasAllowedSensors(for app: MiniApp) -> Bool { allowed[app.storageID.uuidString] != nil }

    func allow(_ sensor: Hardware.Sensor, for app: MiniApp) {
        guard !isAllowed(sensor, for: app) else { return }
        allowed[app.storageID.uuidString, default: []].append(sensor.rawValue)
        defaults.set(allowed, forKey: Self.allowedKey)
    }

    func forgetSensors(for app: MiniApp) {
        allowed[app.storageID.uuidString] = nil
        defaults.set(allowed, forKey: Self.allowedKey)
    }

    var hasAnyAllowedSensors: Bool { !allowed.isEmpty }

    /// Every nano app has to ask again.
    func forgetAllSensors() {
        allowed = [:]
        defaults.set(allowed, forKey: Self.allowedKey)
    }

    /// Called when the list of apps changes.
    @ObservationIgnored var onChange: () -> Void = {}

    private func save() {
        defaults.set(try? JSONEncoder().encode(apps), forKey: Self.key)
        saveHome()
        onChange()
    }

    private func saveHome() {
        defaults.set(try? JSONEncoder().encode(home), forKey: Self.homeKey)
    }
}
