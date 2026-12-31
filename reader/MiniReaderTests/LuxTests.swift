import CoreImage
import Foundation
import Testing
@testable import MiniReader

private final class LuxBundleToken {}

/// Lux codes: the reader in `reader/Lux`, as the app uses it, against a code made by `tools/lux.js`.
/// `lux-screenshot.png` is the Big Arcade's code as a screenshot shows it, two pixels to each of its own.
struct LuxTests {
    private static let mark = "miniapp:*LUX281E"

    private func screenshot() throws -> Data {
        let url = try #require(Bundle(for: LuxBundleToken.self).url(forResource: "lux-screenshot", withExtension: "png"))
        return try Data(contentsOf: url)
    }

    @Test func readsASavedPicture() async throws {
        guard case .packed(let data) = await LuxCode.read(try screenshot()) else {
            Issue.record("the Lux code in the screenshot was not read")
            return
        }
        #expect(data.count > 32_000)
        #expect(LuxCode.marker(for: data) == Self.mark)
        let app = try MiniApp(packed: data)
        #expect(app.title == "Big Arcade")
        #expect(app.html.hasPrefix("<!DOCTYPE html>"))
    }

    @Test func readsAPictureFromTheCamera() async throws {
        let picture = try #require(CIImage(data: try screenshot()))
        guard case .packed = await LuxCode.read(picture) else {
            Issue.record("the Lux code in the picture was not read")
            return
        }
    }

    @Test func noticesTheSmallCodeBesideIt() throws {
        #expect(qrTexts(inImage: try screenshot()) == [Self.mark])
    }

    @Test func findsNothingInOtherPictures() async throws {
        let url = try #require(Bundle(for: LuxBundleToken.self).url(forResource: "orbit-qr", withExtension: "png"))
        #expect(await LuxCode.read(try Data(contentsOf: url)) == .nothing)
        #expect(await LuxCode.read(Data("no picture".utf8)) == .nothing)
    }

    @Test func tellsTheMarkersApart() {
        #expect(LuxCode.isMarker(Self.mark))
        #expect(!Dense.isMarker(Self.mark))
        #expect(!LuxCode.isMarker("miniapp:*281E"))
        #expect(Dense.isMarker("miniapp:*281E"))
        // Alone, as the iPhone's Camera would hand it over, it is explained and not run.
        #expect(throws: MiniAppError.luxPart) { try MiniApp(qrText: Self.mark) }
        #expect(ScanResult([Self.mark]) == .damaged)
    }

    @Test func leavesOtherFilesAlone() {
        #expect(LuxCode.content(mediaType: "text/html", Data("<!DOCTYPE html>".utf8)) == .otherFile)
    }
}
