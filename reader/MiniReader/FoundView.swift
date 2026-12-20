import SwiftUI

/// What a scan turned up, shown in the nano app’s own color. Nothing runs until Open is tapped.
struct FoundView: View {
    let found: Found
    /// False when this one is already in the collection.
    let isNew: Bool
    let onOpen: () -> Void
    let onKeep: () -> Void
    let onClose: () -> Void

    private var app: MiniApp { found.app }
    private var ink: Color { app.prefersDarkText ? Brand.ink : .white }

    var body: some View {
        VStack(spacing: 0) {
            Button(isNew ? "Don’t keep" : "Close", systemImage: "xmark", action: onClose)
                .labelStyle(.iconOnly)
                .font(.title3.bold())
                .frame(width: 48, height: 48)
                .background(ink.opacity(0.14), in: .circle)
                .contentShape(.circle)
                .frame(maxWidth: .infinity, alignment: .trailing)
            Spacer()
            Text(app.emoji ?? app.title.prefix(1).uppercased())
                .font(.system(size: 96, weight: .bold, design: .rounded))
                .accessibilityHidden(true)
            Text(isNew ? "You found" : "You already have")
                .font(.footnote.monospaced())
                .padding(.top, 20)
            Text(app.title)
                .font(Brand.title(44))
                .multilineTextAlignment(.center)
                .lineLimit(2)
                .minimumScaleFactor(0.6)
                .accessibilityAddTraits(.isHeader)
            Text("\(found.sizeText), all of it in the code")
                .font(.footnote.monospaced())
                .padding(.top, 10)
            Text("It stays on this iPhone and can’t go online.")
                .font(.subheadline)
                .multilineTextAlignment(.center)
                .padding(.top, 4)
            Spacer()
            Button(action: onOpen) {
                Text("Open").frame(maxWidth: .infinity)
            }
            .buttonStyle(.ink(fill: ink, text: app.color))
            if isNew {
                Button("Keep for later", action: onKeep)
                    .font(.headline)
                    .frame(maxWidth: .infinity, minHeight: 48)
                    .contentShape(.rect)
                    .padding(.top, 6)
            }
        }
        .buttonStyle(.plain)
        .foregroundStyle(ink)
        .padding(24)
        .frame(maxWidth: .infinity, maxHeight: .infinity)
        .background(app.color.ignoresSafeArea())
        .accessibilityAddTraits(.isModal)
        .accessibilityAction(.escape, onClose)
    }
}
