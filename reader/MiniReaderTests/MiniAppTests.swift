import Foundation
import Testing
import WebKit
@testable import MiniReader

private final class BundleToken {}

struct MiniAppTests {
    @Test("Every Orbit QR picture scans and unpacks to the game",
          arguments: ["orbit-reader-qr", "orbit-offline-qr", "orbit-qr"])
    func realCodes(name: String) throws {
        let url = try #require(Bundle(for: BundleToken.self).url(forResource: name, withExtension: "png"))
        let text = try #require(qrTexts(inImage: Data(contentsOf: url)).first)
        let app = try MiniApp(qrText: text)
        #expect(app.html.hasPrefix("<!DOCTYPE html>"))
        #expect(app.html.trimmingCharacters(in: .newlines).hasSuffix("</script>"))
        #expect(app.html.contains("ORBIT"))
    }

    @Test func readsTitle() throws {
        let page = Data("<TITLE> Dice </TITLE>hi".utf8).base64EncodedString()
        #expect(try MiniApp(qrText: "data:text/html;base64," + page).title == "Dice")
    }

    @Test func readsAPackedCode() throws {
        // Made by tools/pack.js from "<title>Dice</title>hi".
        let app = try MiniApp(qrText: "miniapp:+R1SLJZTH+TH6HF6HAP5FW69ZTH+TH6HF+$FAM0T2")
        #expect(app.html == "<title>Dice</title>hi")
        #expect(app.title == "Dice")
    }

    @Test func stillReadsTheOlderPackedForm() throws {
        #expect(try MiniApp(qrText: "miniapp:eNqzKcksyUm1c8lMTrXRh7AzMgFUAweu").html == "<title>Dice</title>hi")
    }

    @Test func readsAColorCode() throws {
        // Made by `npm run qr -- apps/tally.html tally-color-qr.png --color`.
        let url = try #require(Bundle(for: BundleToken.self).url(forResource: "tally-color-qr", withExtension: "png"))
        let texts = qrTexts(inImage: try Data(contentsOf: url))
        #expect(texts.count == 1)
        let app = try MiniApp(qrText: try #require(texts.first))
        #expect(app.title == "Tally")
        #expect(app.html.hasPrefix("<!DOCTYPE html>"))
    }

    @Test func joinsColorLayersInAnyOrder() {
        #expect(ColorCode.join(["2/C", "miniapp:3/A", "1/B"]) == "miniapp:ABC")
        #expect(ColorCode.join(["miniapp:3/A", "1/B"]) == nil)
        #expect(ColorCode.missing(from: ["miniapp:3/A", "1/B"]) == ["yellow"])
        #expect(ColorCode.missing(from: []) == ["magenta", "cyan", "yellow"])
        // One layer alone, as the iPhone's Camera would hand it over, is explained and not run.
        #expect(throws: MiniAppError.colorLayer) { try MiniApp(qrText: "miniapp:3/A") }
        #expect(ScanResult(["miniapp:3/A"]) == .damaged)
    }

    @Test("Ordinary codes are not nano apps",
          arguments: ["", "hello", "https://example.com", "WIFI:S:home;;", "data:image/png;base64,AAAA",
                      "https://example.com/?q=data:text/html;base64,aGk="])
    func rejectsOtherCodes(text: String) {
        #expect(throws: MiniAppError.notAMiniApp) { try MiniApp(qrText: text) }
    }

    @Test("Broken nano apps are reported, not run",
          arguments: ["miniapp:", "miniapp:!!!!", "miniapp:AAAAAAAAAAAA", "miniapp:eNrLyAQAATsA0w",
                      "miniapp:+R1SLJZTH+TH6HF6HAP5FW69ZTH+TH6HF+$FAM0T3", "miniapp:+R1SLJZTH+TH6HF6HAP5FW69ZTH+TH7HF+$FAM0T2",
                      "miniapp:+R1SLJZTH+TH6HF6HAP5FW69ZTH+TH6HF",
                      "data:text/html;base64,", "data:text/html;format=gz;base64,aGVsbG8gd29ybGQ="])
    func rejectsDamagedCodes(text: String) {
        #expect(throws: MiniAppError.damaged) { try MiniApp(qrText: text) }
    }

    @Test @MainActor func libraryKeepsOneCopyInPlace() throws {
        let name = "test-\(UUID().uuidString)"
        let defaults = try #require(UserDefaults(suiteName: name))
        defer { defaults.removePersistentDomain(forName: name) }
        let a = MiniApp(title: "A", html: "a"), b = MiniApp(title: "B", html: "b")
        let library = Library(defaults: defaults)
        library.add(a); library.add(b); library.add(a)
        #expect(library.apps == [a, b])
        library.remove([b.storageID])
        #expect(Library(defaults: defaults).apps == [a])
    }

    @Test @MainActor func networkBlockCompiles() async throws {
        let store = try #require(WKContentRuleListStore.default())
        let rules = try await store.compileContentRuleList(
            forIdentifier: "test", encodedContentRuleList: SandboxedWebView.blockNetwork)
        #expect(rules != nil)
    }

    @Test func readsIconAndColor() {
        let app = MiniApp(title: "A", html: "<meta name=viewport content=x><meta name=icon content=🪐><meta content='#f00' name='theme-color'>")
        #expect(app.emoji == "🪐")
        #expect(app.themeColor == [1.0, 0.0, 0.0])
        let plain = MiniApp(title: "A", html: "<meta name=theme-color content=red>")
        #expect(plain.emoji == nil)
        #expect(plain.themeColor == nil)
    }

    @Test func storageIsStableAndSeparate() {
        let a = MiniApp(title: "Same", html: "a"), b = MiniApp(title: "Same", html: "b")
        #expect(a.storageID == MiniApp(title: "Other", html: "a").storageID)
        #expect(a.storageID != b.storageID)
    }

    @Test("Plain code from a chat reply works", arguments: [
        "<!DOCTYPE html><title>Hop</title><p>hi",
        "Here's your game!\n\n```html\n<!doctype html><title>Hop</title><p>hi\n```\nCharacter count: 38",
        "<html lang=en><title>Hop</title><p>hi",
    ])
    func readsPlainCode(text: String) throws {
        let app = try MiniApp(qrText: text)
        #expect(app.title == "Hop")
        #expect(app.html.hasSuffix("<p>hi"))
    }

    @Test @MainActor func remembersSensorsPerAppUntilDeleted() throws {
        let name = "test-\(UUID().uuidString)"
        let defaults = try #require(UserDefaults(suiteName: name))
        defer { defaults.removePersistentDomain(forName: name) }
        let tuner = MiniApp(title: "Tuner", html: "a"), copycat = MiniApp(title: "Tuner", html: "b")
        let library = Library(defaults: defaults)
        library.add(tuner)
        library.allow(.microphone, for: tuner)

        let reopened = Library(defaults: defaults)
        #expect(reopened.isAllowed(.microphone, for: tuner))
        #expect(!reopened.isAllowed(.camera, for: tuner))
        #expect(!reopened.isAllowed(.microphone, for: copycat))

        reopened.remove([tuner.storageID])
        #expect(!Library(defaults: defaults).isAllowed(.microphone, for: tuner))
    }

    @Test @MainActor func favoritesGoToTheTopAndAreRemembered() throws {
        let name = "test-\(UUID().uuidString)"
        let defaults = try #require(UserDefaults(suiteName: name))
        defer { defaults.removePersistentDomain(forName: name) }
        let apps = ["a", "b", "c"].map { MiniApp(title: $0, html: $0) }
        let id = apps.map(\.storageID)
        let library = Library(defaults: defaults)
        apps.forEach(library.add)
        library.put([id[2]], into: id[1])

        library.setFavorite(id[2], true)   // out of its folder
        #expect(library.home.map(\.apps) == [[id[2]], [id[0]], [id[1]]])

        let reopened = Library(defaults: defaults)
        #expect(reopened.isFavorite(id[2]) && !reopened.isFavorite(id[0]))
        reopened.setFavorite(id[2], false)
        #expect(!reopened.isFavorite(id[2]) && reopened.home.first?.id == id[2])
        reopened.setFavorite(id[0], true)
        reopened.remove([id[0]])
        reopened.add(apps[0])
        #expect(!reopened.isFavorite(id[0]))
    }

    @Test @MainActor func organizesByCategoryAndByUseAndUndoes() throws {
        let name = "test-\(UUID().uuidString)"
        let defaults = try #require(UserDefaults(suiteName: name))
        defer { defaults.removePersistentDomain(forName: name) }
        let apps = ["a", "b", "c", "d", "e"].map { MiniApp(title: $0, html: $0) }
        let id = apps.map(\.storageID)
        let library = Library(defaults: defaults)
        apps.forEach(library.add)
        library.setFavorite(id[4], true)
        let before = library.home

        library.organizeByCategory(["a": "Puzzles", "b": "Games", "c": "Puzzles", "e": "Games"])
        #expect(library.home.map(\.name) == [nil, "Puzzles", nil, nil])
        #expect(library.home.map(\.apps) == [[id[4]], [id[0], id[2]], [id[1]], [id[3]]])

        library.undoOrganizing()
        #expect(library.home == before && !library.canUndoOrganizing)

        library.countOpen(of: apps[3]); library.countOpen(of: apps[3]); library.countOpen(of: apps[1])
        library.countOpen(of: MiniApp(title: "x", html: "not installed"))
        let reopened = Library(defaults: defaults)   // the counts are remembered
        reopened.organizeByUse()
        #expect(reopened.home.map(\.id) == [id[4], id[3], id[1], id[0], id[2]])
    }

    @Test func libraryCategoriesHaveNoEmoji() {
        #expect(ExploreApp.categories()["Orbit"] == "Games")
    }

    @Test @MainActor func foldersSurviveReopening() throws {
        let name = "test-\(UUID().uuidString)"
        let defaults = try #require(UserDefaults(suiteName: name))
        defer { defaults.removePersistentDomain(forName: name) }
        let apps = ["a", "b", "c", "d"].map { MiniApp(title: $0, html: $0) }
        let id = apps.map(\.storageID)
        let library = Library(defaults: defaults)
        apps.forEach(library.add)

        library.move(id[3], beside: id[0], after: false)
        #expect(library.home.map(\.id) == [id[3], id[0], id[1], id[2]])
        let folder = try #require(library.put([id[2]], into: id[0]))
        library.rename(folder, to: "Games")
        library.move(id[2], beside: id[0], after: false)

        let reopened = Library(defaults: defaults)
        #expect(reopened.home.map(\.apps) == [[id[3]], [id[2], id[0]], [id[1]]])
        #expect(reopened.item(folder)?.name == "Games")

        reopened.moveToHome([id[2]])
        #expect(reopened.home.map(\.apps) == [[id[3]], [id[0]], [id[2]], [id[1]]])
        reopened.remove([id[0]])
        #expect(reopened.folders.isEmpty)
        #expect(reopened.home.map(\.id) == [id[3], id[2], id[1]])
    }

    @Test func scanningPrefersMiniAppsThenLinks() throws {
        let app = "data:text/html;base64," + Data("<title>Dice</title>hi".utf8).base64EncodedString()
        let link = "https://example.com/menu"
        #expect(ScanResult([link, app]) == .app(try MiniApp(qrText: app)))
        #expect(ScanResult([link]) == .link(try #require(URL(string: link))))
        #expect(ScanResult([link, "miniapp:!!!!"]) == .damaged)
        for other in ["WIFI:S:home;;", "tel:123", "javascript:alert(1)", "file:///etc", "https://", "hello"] {
            #expect(ScanResult([other]) == .other)
        }
    }

    @Test @MainActor func welcomeShowsOnceAndNeverToSomeoneWithApps() throws {
        let name = "test-\(UUID().uuidString)"
        let defaults = try #require(UserDefaults(suiteName: name))
        defer { defaults.removePersistentDomain(forName: name) }
        let library = Library(defaults: defaults)
        #expect(library.needsWelcome)
        library.welcomed()
        #expect(!library.needsWelcome)
        #expect(!Library(defaults: defaults).needsWelcome)

        let other = "test-\(UUID().uuidString)"
        let upgraded = try #require(UserDefaults(suiteName: other))
        defer { upgraded.removePersistentDomain(forName: other) }
        Library(defaults: upgraded).add(MiniApp(title: "A", html: "a"))
        #expect(!Library(defaults: upgraded).needsWelcome)
    }

    @Test @MainActor func resetsEveryPermissionAtOnce() throws {
        let name = "test-\(UUID().uuidString)"
        let defaults = try #require(UserDefaults(suiteName: name))
        defer { defaults.removePersistentDomain(forName: name) }
        let a = MiniApp(title: "A", html: "a"), b = MiniApp(title: "B", html: "b")
        let library = Library(defaults: defaults)
        #expect(!library.hasAnyAllowedSensors)
        library.allow(.camera, for: a)
        library.allow(.location, for: b)
        #expect(library.hasAnyAllowedSensors)
        library.forgetAllSensors()
        let reopened = Library(defaults: defaults)
        #expect(!reopened.hasAnyAllowedSensors)
        #expect(!reopened.isAllowed(.camera, for: a))
        #expect(!reopened.isAllowed(.location, for: b))
    }

    @Test func foundCountsTheCodeAndMatchesTheScanResult() throws {
        let page = "data:text/html;base64," + Data("<title>Dice</title>hi".utf8).base64EncodedString()
        let found = try Found(text: "  " + page + "\n")
        #expect(found.app.title == "Dice")
        #expect(found.size == page.count)
        #expect(Found(in: ["https://example.com", page]) == found)
        #expect(Found(in: ["https://example.com", "hello"]) == nil)
        #expect(throws: MiniAppError.damaged) { try Found(text: "miniapp:!!!!") }
        // A packed code counts its bytes, the way the website does.
        #expect(try Found(text: "miniapp:+R1SLJZTH+TH6HF6HAP5FW69ZTH+TH6HF+$FAM0T2").size == 27)
    }

    @Test func aClosedCodeStaysQuietUntilItLeavesView() {
        // `shouldSkip` changes the pause, so each answer is taken before it is checked.
        var pause = ScanPause()
        let start = Date(timeIntervalSince1970: 0)
        let beforeClosing = pause.shouldSkip("a", at: start)
        #expect(!beforeClosing)
        pause.dismiss("a", at: start)
        let rightAfter = pause.shouldSkip("a", at: start + 1)
        #expect(rightAfter)
        let stillInView = pause.shouldSkip("a", at: start + 3.5)   // each sighting restarts the wait
        #expect(stillInView)
        let afterLeaving = pause.shouldSkip("a", at: start + 7)    // out of view for more than three seconds
        #expect(!afterLeaving)
        pause.dismiss("a", at: start + 8)
        let anotherCode = pause.shouldSkip("b", at: start + 8.5)   // a different code is never held back
        #expect(!anotherCode)
        let afterAnother = pause.shouldSkip("a", at: start + 9)
        #expect(!afterAnother)
        pause.dismiss("a", at: start + 10)
        pause.resume(at: start + 60)                               // back from playing it
        let backFromPlaying = pause.shouldSkip("a", at: start + 61)
        #expect(backFromPlaying)
    }

    @Test func picksTextThatReadsOnTheAppColor() {
        #expect(MiniApp(title: "A", html: "<meta name=theme-color content=#fff>").prefersDarkText)
        #expect(MiniApp(title: "A", html: "<meta name=theme-color content=#f00>").prefersDarkText)
        #expect(!MiniApp(title: "A", html: "<meta name=theme-color content=#123>").prefersDarkText)
        #expect(!MiniApp(title: "A", html: "no color").prefersDarkText)
    }
}
