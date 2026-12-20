import Foundation
import SwiftUI

nonisolated extension MiniApp {
    /// `<meta name=icon content=🪐>`: one emoji, so an icon costs a page about 30 bytes.
    var emoji: String? {
        metaContent("icon").flatMap { $0.first.map(String.init) }
    }

    /// `<meta name=theme-color content=#123>` as red, green and blue from 0 to 1.
    var themeColor: [Double]? {
        guard var hex = metaContent("theme-color"), hex.hasPrefix("#") else { return nil }
        hex.removeFirst()
        if hex.count == 3 { hex = hex.map { "\($0)\($0)" }.joined() }
        guard hex.count == 6, let value = UInt32(hex, radix: 16) else { return nil }
        return [value >> 16, value >> 8, value].map { Double($0 & 0xFF) / 255 }
    }

    /// Steady per-title hue for nano apps that don't pick a color.
    var fallbackHue: Double {
        Double(title.unicodeScalars.reduce(UInt32(7)) { ($0 &* 31 &+ $1.value) % 360 }) / 360
    }

    /// True when black text reads better than white on the app’s color.
    var prefersDarkText: Bool {
        guard let color = themeColor else { return false }
        let linear = color.map { $0 <= 0.04045 ? $0 / 12.92 : pow(($0 + 0.055) / 1.055, 2.4) }
        return 0.2126 * linear[0] + 0.7152 * linear[1] + 0.0722 * linear[2] > 0.179
    }

    private func metaContent(_ name: String) -> String? {
        for tag in html.matches(of: /(?i)<meta\s[^>]*>/) {
            guard let found = tag.0.firstMatch(of: /(?i)\sname=["']?([a-z-]+)/), found.1.lowercased() == name,
                  let content = tag.0.firstMatch(of: /(?i)\scontent=(?:"([^"]*)"|'([^']*)'|([^\s>]+))/)
            else { continue }
            let value = String(content.1 ?? content.2 ?? content.3 ?? "").trimmingCharacters(in: .whitespaces)
            return value.isEmpty ? nil : value
        }
        return nil
    }
}

/// Home screen tile: an app-style icon with the name underneath.
/// The picture alone, at any size.
struct MiniAppIcon: View {
    let app: MiniApp
    var size = HomeTile.iconSize
    var isSquare = false   // iOS rounds the corners of home screen icons itself

    var body: some View {
        RoundedRectangle(cornerRadius: isSquare ? 0 : size * 0.24, style: .continuous)
            .fill(app.color)
            .strokeBorder(.primary.opacity(isSquare ? 0 : 0.12))
            .frame(width: size, height: size)
            .overlay {
                if let emoji = app.emoji {
                    Text(emoji).font(.system(size: size * 0.55))
                } else {
                    Text(app.title.prefix(1).uppercased())
                        .font(.system(size: size * 0.47, weight: .bold, design: .rounded))
                        .foregroundStyle(.white)
                }
            }
    }
}

extension MiniApp {
    /// The app’s own color, or a steady one made from its name.
    var color: Color {
        if let c = themeColor { Color(red: c[0], green: c[1], blue: c[2]) }
        else { Color(hue: fallbackHue, saturation: 0.55, brightness: 0.6) }
    }

    /// The icon as a picture, for the iPhone’s home screen and Shortcuts.
    func iconImage(size: CGFloat = 1024, isSquare: Bool = true) -> UIImage? {
        let renderer = ImageRenderer(content: MiniAppIcon(app: self, size: size, isSquare: isSquare))
        renderer.isOpaque = isSquare
        return renderer.uiImage
    }
}
