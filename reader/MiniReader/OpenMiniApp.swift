import AppIntents
import SwiftUI

/// Carries a request to play an app from Shortcuts or Siri to the home screen.
@Observable
final class Launcher {
    static let shared = Launcher()
    var requested: MiniApp?
}

/// A mini app as Shortcuts sees it.
nonisolated struct MiniAppEntity: AppEntity {
    static let typeDisplayRepresentation: TypeDisplayRepresentation = "Mini App"
    static let defaultQuery = MiniAppQuery()

    let id: String
    let title: String
    let icon: Data?

    var displayRepresentation: DisplayRepresentation {
        DisplayRepresentation(title: "\(title)", image: icon.map { .init(data: $0) })
    }

    @MainActor init(_ app: MiniApp) {
        id = app.storageID.uuidString
        title = app.title
        icon = app.iconImage(size: 60, isSquare: false)?.pngData()
    }
}

nonisolated struct MiniAppQuery: EntityStringQuery {
    @MainActor func entities(for ids: [String]) async -> [MiniAppEntity] {
        ids.compactMap { UUID(uuidString: $0).flatMap(Library.shared.app) }.map(MiniAppEntity.init)
    }

    @MainActor func entities(matching text: String) async -> [MiniAppEntity] {
        Library.shared.apps.filter { $0.title.localizedStandardContains(text) }.map(MiniAppEntity.init)
    }

    @MainActor func suggestedEntities() async -> [MiniAppEntity] {
        Library.shared.apps.map(MiniAppEntity.init)
    }
}

struct OpenMiniApp: AppIntent {
    nonisolated static let title: LocalizedStringResource = "Open Mini App"
    nonisolated static let description = IntentDescription("Opens one of your mini apps in Mini Reader.")
    nonisolated static let openAppWhenRun = true

    @Parameter(title: "Mini App") var app: MiniAppEntity

    nonisolated static var parameterSummary: some ParameterSummary { Summary("Open \(\.$app)") }

    @MainActor func perform() async throws -> some IntentResult {
        guard let found = UUID(uuidString: app.id).flatMap(Library.shared.app) else { throw MissingMiniApp.deleted }
        Launcher.shared.requested = found
        return .result()
    }
}

nonisolated enum MissingMiniApp: Error, CustomLocalizedStringResourceConvertible {
    case deleted
    var localizedStringResource: LocalizedStringResource { "That mini app isn’t in Mini Reader anymore. Scan its code to add it again." }
}

/// Makes the action show up in Shortcuts and Siri without any setup.
struct MiniReaderShortcuts: AppShortcutsProvider {
    nonisolated static var appShortcuts: [AppShortcut] {
        AppShortcut(intent: OpenMiniApp(), phrases: ["Open \(\.$app) in \(.applicationName)", "Open a mini app in \(.applicationName)"],
                    shortTitle: "Open Mini App", systemImageName: "qrcode")
    }
}
