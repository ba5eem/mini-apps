import SwiftUI

/// Shown once, the first time Bitzy opens: what a nano app is, and one button to start.
struct WelcomeView: View {
    let onStart: () -> Void

    var body: some View {
        VStack(alignment: .leading, spacing: 0) {
            Wordmark(color: Brand.ink)
            Spacer(minLength: 16)
            Mosaic()
                .frame(maxWidth: 300)
                .frame(maxWidth: .infinity)
            Spacer(minLength: 16)
            (Text("Apps so small they fit inside a ").font(Brand.title(40))
             + Text("QR code.").font(Brand.italic(40)))
                .minimumScaleFactor(0.7)
                .accessibilityAddTraits(.isHeader)
            Text("Not a link to an app. The app. Scan one and it’s on your iPhone, with no download and no internet.")
                .font(.body)
                .padding(.top, 14)
            Button(action: onStart) {
                Text("Start scanning").frame(maxWidth: .infinity)
            }
            .buttonStyle(.ink(fill: Brand.ink, text: .white))
            .padding(.top, 28)
            Text("Free. No ads, tracking or account.")
                .font(.footnote.monospaced())
                .foregroundStyle(Brand.ink.opacity(0.6))
                .frame(maxWidth: .infinity)
                .padding(.top, 12)
        }
        .foregroundStyle(Brand.ink)
        .padding(24)
        .frame(maxWidth: .infinity, maxHeight: .infinity)
        .background(Color.white.ignoresSafeArea())
        .accessibilityAddTraits(.isModal)
    }
}
