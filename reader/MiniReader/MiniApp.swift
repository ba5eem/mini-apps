import Foundation

/// A web page small enough to live inside one QR code.
nonisolated struct MiniApp: Codable, Identifiable, Equatable, Sendable {
    let title: String
    let html: String
    var id: String { html }
}

nonisolated enum MiniAppError: LocalizedError, Equatable {
    case notAMiniApp
    case damaged

    var errorDescription: String? {
        switch self {
        case .notAMiniApp: "That doesn’t contain a nano app."
        case .damaged: "That nano app looks damaged. Try scanning or copying it again."
        }
    }
}

nonisolated extension MiniApp {
    /// Understands four forms:
    /// - `miniapp:<base64url zlib>` – the compact form, which the iPhone Camera can also open
    /// - `data:text/html;base64,…` – plain, or zlib with `format=gz`
    /// - a web link carrying such a `data:` page after its `#`
    /// - the page's own code, even inside a chat reply with ``` fences around it
    init(qrText: String) throws {
        let text = qrText.trimmingCharacters(in: .whitespacesAndNewlines)
        let payload: String
        let isCompressed: Bool

        if text.lowercased().hasPrefix("miniapp:") {
            payload = String(text.dropFirst("miniapp:".count))
            isCompressed = true
        } else if let start = text.range(of: "data:text/html"),
                  start.lowerBound == text.startIndex || text[..<start.lowerBound].contains("#"),
                  let marker = text.range(of: ";base64,", range: start.upperBound..<text.endIndex) {
            payload = String(text[marker.upperBound...])
            isCompressed = text[start.upperBound..<marker.lowerBound].contains("format=gz")
        } else if let page = Self.page(in: text) {
            self.init(title: Self.title(in: page), html: page)
            return
        } else {
            throw MiniAppError.notAMiniApp
        }

        guard var data = Data(anyBase64: payload), !data.isEmpty else { throw MiniAppError.damaged }
        if isCompressed { data = try data.inflatedZlib() }
        guard let html = String(data: data, encoding: .utf8) else { throw MiniAppError.damaged }
        self.init(title: Self.title(in: html), html: html)
    }

    /// The page from `<!DOCTYPE html>` or `<html>` up to a closing ``` fence, if there is one.
    private static func page(in text: String) -> String? {
        guard let start = text.firstRange(of: /(?i)<!doctype html|<html[\s>]/)?.lowerBound else { return nil }
        let end = text.range(of: "\n```", range: start..<text.endIndex)?.lowerBound ?? text.endIndex
        return text[start..<end].trimmingCharacters(in: .whitespacesAndNewlines)
    }

    private static func title(in html: String) -> String {
        guard let match = html.firstMatch(of: /(?i)<title>([^<]{1,60})/) else { return "Nano app" }
        let title = match.1.trimmingCharacters(in: .whitespacesAndNewlines)
        return title.isEmpty ? "Nano app" : title
    }
}

/// What to do with the codes in view. A nano app wins over a link, because printed nano apps have a
/// small “get the reader” link beside them.
nonisolated enum ScanResult: Equatable {
    case app(MiniApp), link(URL), damaged, other

    init(_ texts: [String]) {
        var result = ScanResult.other
        for text in texts {
            do {
                self = .app(try MiniApp(qrText: text))
                return
            } catch MiniAppError.damaged {
                result = .damaged
            } catch {
                if result == .other, let url = Self.webLink(text) { result = .link(url) }
            }
        }
        self = result
    }

    private static func webLink(_ text: String) -> URL? {
        guard let url = URL(string: text.trimmingCharacters(in: .whitespacesAndNewlines)),
              ["http", "https"].contains(url.scheme?.lowercased()), url.host()?.isEmpty == false else { return nil }
        return url
    }
}

/// A nano app that was just read, and how many characters its code held.
nonisolated struct Found: Identifiable, Equatable, Sendable {
    let app: MiniApp
    let size: Int
    var id: String { app.id }

    init(text: String) throws {
        app = try MiniApp(qrText: text)
        size = text.trimmingCharacters(in: .whitespacesAndNewlines).count
    }

    /// The first nano app among the codes in view, the same one `ScanResult` picks.
    init?(in texts: [String]) {
        for text in texts {
            if let found = try? Found(text: text) {
                self = found
                return
            }
        }
        return nil
    }

    /// Such as “1.4 KB”, counted the way the website counts it.
    var sizeText: String {
        (Double(size) / 1000).formatted(.number.precision(.fractionLength(1))) + " KB"
    }
}

/// Stops a code that was just dealt with from popping up again while it is still in front of the camera.
nonisolated struct ScanPause: Sendable {
    private var id: String?
    private var lastSeen = Date.distantPast
    private static let rest: TimeInterval = 3

    /// The person has finished with this nano app.
    mutating func dismiss(_ id: String, at now: Date = .now) {
        self.id = id
        lastSeen = now
    }

    /// The camera is looking again after something else was in front.
    mutating func resume(at now: Date = .now) {
        if id != nil { lastSeen = now }
    }

    /// True for the code just dismissed, until it has been out of view for three seconds.
    mutating func shouldSkip(_ id: String, at now: Date = .now) -> Bool {
        guard id == self.id, now.timeIntervalSince(lastSeen) < Self.rest else {
            self.id = nil
            return false
        }
        lastSeen = now
        return true
    }
}

private nonisolated extension Data {
    /// Accepts standard and URL-safe base64, with or without padding.
    init?(anyBase64 text: String) {
        var base64 = text.replacingOccurrences(of: "-", with: "+")
            .replacingOccurrences(of: "_", with: "/")
            .replacingOccurrences(of: "=", with: "")
        base64 += String(repeating: "=", count: (4 - base64.count % 4) % 4)
        self.init(base64Encoded: base64)
    }

    /// Foundation's `.zlib` is raw DEFLATE, so drop the 2-byte header and check the
    /// 4-byte Adler-32 trailer ourselves.
    func inflatedZlib() throws -> Data {
        guard count > 6, self[startIndex] == 0x78,
              let data = try? (dropFirst(2).dropLast(4) as NSData).decompressed(using: .zlib) as Data
        else { throw MiniAppError.damaged }

        var a: UInt32 = 1, b: UInt32 = 0
        for byte in data {
            a = (a + UInt32(byte)) % 65521
            b = (b + a) % 65521
        }
        let expected = suffix(4).reduce(UInt32(0)) { $0 << 8 | UInt32($1) }
        guard b << 16 | a == expected else { throw MiniAppError.damaged }
        return data
    }
}
