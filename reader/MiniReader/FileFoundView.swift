import QuickLook
import SwiftUI
import UniformTypeIdentifiers

/// A file that arrived by moving code, with its name, its size and its fingerprint. It can be looked at,
/// or saved or shared. It is never run, never opened as a nano app and never added to the collection, and
/// Bitzy keeps no copy once this screen is closed.
struct FileFoundView: View {
    let file: BeamFile
    let onClose: () -> Void

    /// Where the file was put so that it can be looked at or shared.
    @State private var url: URL?
    /// Set to show Apple's own preview of the file.
    @State private var preview: URL?
    @State private var failed = false

    /// A web page is not shown: Apple's preview would draw it as a page, and a page can ask for things
    /// from a network. It can still be saved and opened somewhere else.
    private var canLook: Bool {
        guard let type = UTType(filenameExtension: (file.name as NSString).pathExtension) else { return true }
        return ![UTType.html, .xml, .svg, .webArchive].contains { type.conforms(to: $0) }
    }

    var body: some View {
        VStack(spacing: 0) {
            Button("Close", systemImage: "xmark", action: close)
                .labelStyle(.iconOnly)
                .font(.title3.bold())
                .frame(width: 48, height: 48)
                .background(.white.opacity(0.14), in: .circle)
                .contentShape(.circle)
                .frame(maxWidth: .infinity, alignment: .trailing)
            Spacer()
            Image(systemName: "doc.fill")
                .font(.system(size: 72, weight: .bold))
                .accessibilityHidden(true)
            Text("You received")
                .font(.footnote.monospaced())
                .padding(.top, 20)
            Text(file.name)
                .font(Brand.title(34))
                .multilineTextAlignment(.center)
                .lineLimit(3)
                .minimumScaleFactor(0.5)
                .accessibilityAddTraits(.isHeader)
            Text("\(file.sizeText), all of it by light")
                .font(.footnote.monospaced())
                .padding(.top, 10)
            Text("It arrived whole. Its fingerprint should match the one on the sender’s screen:")
                .font(.subheadline)
                .multilineTextAlignment(.center)
                .padding(.top, 16)
            Text(file.fingerprintText)
                .font(.footnote.monospaced())
                .multilineTextAlignment(.center)
                .textSelection(.enabled)
                .padding(.top, 6)
                .accessibilityLabel("Fingerprint")
                .accessibilityValue(file.fingerprintText)
            Spacer()
            if let url {
                if canLook {
                    Button { preview = url } label: {
                        Text("Look at it").frame(maxWidth: .infinity)
                    }
                    .buttonStyle(.ink(fill: .white, text: Brand.ink))
                } else {
                    Text("Bitzy doesn’t show web pages that arrive as files. Save it to open it somewhere else.")
                        .font(.subheadline)
                        .multilineTextAlignment(.center)
                }
                ShareLink(item: url) {
                    Label("Save or share", systemImage: "square.and.arrow.up")
                        .font(.headline)
                        .frame(maxWidth: .infinity, minHeight: 48)
                        .contentShape(.rect)
                }
                .padding(.top, 6)
            } else if failed {
                Text("Bitzy couldn’t put the file anywhere on this iPhone. There may be no room left.")
                    .font(.subheadline)
                    .multilineTextAlignment(.center)
            } else {
                ProgressView().tint(.white)
            }
            Text("Bitzy keeps no copy. Closing this lets the file go.")
                .font(.footnote)
                .multilineTextAlignment(.center)
                .padding(.top, 10)
        }
        .buttonStyle(.plain)
        .foregroundStyle(.white)
        .padding(24)
        .frame(maxWidth: .infinity, maxHeight: .infinity)
        .background(Brand.ink.ignoresSafeArea())
        .quickLookPreview($preview)
        .task {
            // Written away from the main thread: it can be many megabytes.
            let arrived = file
            if let written = try? await Task.detached(operation: { try arrived.written() }).value { url = written } else { failed = true }
        }
        .accessibilityAddTraits(.isModal)
        .accessibilityAction(.escape, close)
    }

    /// Removes the file, and any left behind by a time this screen didn't close properly, then closes.
    private func close() {
        let temporary = FileManager.default.temporaryDirectory
        for name in (try? FileManager.default.contentsOfDirectory(atPath: temporary.path)) ?? [] where name.hasPrefix("Received-") {
            try? FileManager.default.removeItem(at: temporary.appendingPathComponent(name))
        }
        onClose()
    }
}
