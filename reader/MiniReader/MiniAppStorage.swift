import CryptoKit
import WebKit

/// Each mini app gets its own on-device store, so `localStorage` survives closing it
/// and no mini app can read another's data.
extension MiniApp {
    /// Derived from the exact code, so a page can't claim another's data by copying its name.
    nonisolated var storageID: UUID {
        let b = Array(SHA256.hash(data: Data(html.utf8)).prefix(16))
        return UUID(uuid: (b[0], b[1], b[2], b[3], b[4], b[5], b[6], b[7],
                           b[8], b[9], b[10], b[11], b[12], b[13], b[14], b[15]))
    }

    /// Web storage only works at an https address. `.invalid` is reserved and never
    /// exists on the internet, and nothing is fetched from it.
    nonisolated static let pageURL = URL(string: "https://page.miniapp.invalid/")!

    var dataStore: WKWebsiteDataStore { WKWebsiteDataStore(forIdentifier: storageID) }

    func eraseStorage() async {
        // Removing a store crashes if WebKit hasn’t started yet, as when deleting before playing
        // anything. Making any store starts it.
        _ = WKWebsiteDataStore.nonPersistent()
        try? await WKWebsiteDataStore.remove(forIdentifier: storageID)
    }
}
