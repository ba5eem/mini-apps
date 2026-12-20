import SwiftUI

/// Bitzy’s colors, lettering and symbol.
enum Brand {
    /// Orange, for the one lit thing on a screen.
    static let hot = Color(red: 1, green: 0.302, blue: 0.102)
    static let ink = Color(red: 0.043, green: 0.047, blue: 0.055)

    /// Fraunces, for the name and a few big headlines. Everything else is the system font.
    /// If the font file is missing, iOS quietly uses the system font instead.
    static func title(_ size: CGFloat, relativeTo style: Font.TextStyle = .largeTitle) -> Font {
        .custom("Fraunces-ExtraBold", size: size, relativeTo: style)
    }

    static func italic(_ size: CGFloat, relativeTo style: Font.TextStyle = .largeTitle) -> Font {
        .custom("Fraunces-Italic", size: size, relativeTo: style)
    }
}

/// The main button on a screen: a solid pill. Colors are set here, not by the tint, so it reads in light and dark.
struct InkButtonStyle: ButtonStyle {
    var fill = Color.primary
    var text = Color(.systemBackground)

    func makeBody(configuration: Configuration) -> some View {
        InkButton(configuration: configuration, fill: fill, text: text)
    }
}

private struct InkButton: View {
    let configuration: ButtonStyleConfiguration
    let fill: Color
    let text: Color
    @Environment(\.isEnabled) private var isEnabled

    var body: some View {
        configuration.label
            .font(.headline)
            .foregroundStyle(text)
            .padding(.horizontal, 22)
            .frame(minHeight: 52)
            .background(fill, in: .capsule)
            .contentShape(.capsule)
            .opacity(!isEnabled ? 0.4 : configuration.isPressed ? 0.7 : 1)
    }
}

extension ButtonStyle where Self == InkButtonStyle {
    static var ink: InkButtonStyle { InkButtonStyle() }
    static func ink(fill: Color, text: Color) -> InkButtonStyle { InkButtonStyle(fill: fill, text: text) }
}

/// The mark: one corner of a QR code with its center lit.
struct BitzyMark: View {
    var size: CGFloat = 30

    var body: some View {
        RoundedRectangle(cornerRadius: size * 0.25, style: .continuous)
            .fill(Brand.ink)
            .frame(width: size, height: size)
            .overlay {
                RoundedRectangle(cornerRadius: size * 0.11, style: .continuous)
                    .strokeBorder(.white, lineWidth: size * 0.1)
                    .padding(size * 0.2)
            }
            .overlay {
                RoundedRectangle(cornerRadius: size * 0.035, style: .continuous)
                    .fill(Brand.hot)
                    .frame(width: size * 0.16, height: size * 0.16)
            }
            .accessibilityHidden(true)
    }
}

/// The mark and the name together.
struct Wordmark: View {
    var color = Color.primary

    var body: some View {
        HStack(spacing: 8) {
            BitzyMark()
            Text(verbatim: "bitzy").font(Brand.title(28, relativeTo: .title)).foregroundStyle(color)
        }
        .accessibilityElement(children: .ignore)
        .accessibilityLabel("Bitzy")
        .accessibilityAddTraits(.isHeader)
    }
}

/// The symbol: a square shaped like a QR code where every small square is a color of its own.
/// Here it is a picture only. The squares on the website are the real nano apps.
struct Mosaic: View {
    private static let side = 11
    private static let corners = [(0, 0), (0, 8), (8, 0)]   // row and column of each 3 by 3 corner

    var body: some View {
        GeometryReader { box in
            let gap = box.size.width * 0.014
            let cell = (box.size.width - gap * CGFloat(Self.side - 1)) / CGFloat(Self.side)
            let step = cell + gap
            ZStack(alignment: .topLeading) {
                ForEach(0..<Self.side * Self.side, id: \.self) { i in
                    let row = i / Self.side, column = i % Self.side
                    if !Self.isCorner(row, column) {
                        RoundedRectangle(cornerRadius: cell * 0.16, style: .continuous)
                            .fill(Self.color(i))
                            .frame(width: cell, height: cell)
                            .offset(x: CGFloat(column) * step, y: CGFloat(row) * step)
                    }
                }
                ForEach(0..<Self.corners.count, id: \.self) { i in
                    let big = cell * 3 + gap * 2
                    RoundedRectangle(cornerRadius: cell * 0.5, style: .continuous)
                        .strokeBorder(Brand.ink, lineWidth: cell * 0.6)
                        .frame(width: big, height: big)
                        .overlay {
                            RoundedRectangle(cornerRadius: cell * 0.12, style: .continuous)
                                .fill(i == 0 ? Brand.hot : Brand.ink)
                                .frame(width: cell * 0.76, height: cell * 0.76)
                        }
                        .offset(x: CGFloat(Self.corners[i].1) * step, y: CGFloat(Self.corners[i].0) * step)
                }
            }
        }
        .aspectRatio(1, contentMode: .fit)
        .accessibilityHidden(true)
    }

    private static func isCorner(_ row: Int, _ column: Int) -> Bool {
        corners.contains { row >= $0.0 && row < $0.0 + 3 && column >= $0.1 && column < $0.1 + 3 }
    }

    /// Rainbow order from the top, with every square a little different from the one before.
    private static func color(_ i: Int) -> Color {
        let shade = [0.92, 0.6, 0.78, 0.45, 0.85, 0.52][i % 6]
        return Color(hue: Double(i) / Double(side * side) * 0.9, saturation: i % 5 == 0 ? 0.35 : 0.7, brightness: shade)
    }
}
