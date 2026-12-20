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

    @Test("Ordinary codes are not mini apps",
          arguments: ["", "hello", "https://example.com", "WIFI:S:home;;", "data:image/png;base64,AAAA",
                      "https://example.com/?q=data:text/html;base64,aGk="])
    func rejectsOtherCodes(text: String) {
        #expect(throws: MiniAppError.notAMiniApp) { try MiniApp(qrText: text) }
    }

    @Test("Broken mini apps are reported, not run",
          arguments: ["miniapp:", "miniapp:!!!!", "miniapp:AAAAAAAAAAAA", "miniapp:eNrLyAQAATsA0w",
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
}
