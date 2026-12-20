import CoreImage
import SwiftUI
import VisionKit

/// Live camera that reports the text of the QR codes it sees.
struct ScannerView: UIViewControllerRepresentable {
    let isActive: Bool
    let onScan: ([String]) -> Void

    func makeCoordinator() -> Coordinator { Coordinator(onScan: onScan) }

    func makeUIViewController(context: Context) -> DataScannerViewController {
        let scanner = DataScannerViewController(
            recognizedDataTypes: [.barcode(symbologies: [.qr])],
            qualityLevel: .accurate,          // nano app codes are dense
            isHighlightingEnabled: true
        )
        scanner.delegate = context.coordinator
        return scanner
    }

    func updateUIViewController(_ scanner: DataScannerViewController, context: Context) {
        context.coordinator.onScan = onScan
        if isActive { try? scanner.startScanning() } else { scanner.stopScanning() }
    }

    static func dismantleUIViewController(_ scanner: DataScannerViewController, coordinator: Coordinator) {
        scanner.stopScanning()
    }

    final class Coordinator: NSObject, DataScannerViewControllerDelegate {
        var onScan: ([String]) -> Void
        /// When a still picture was last taken to read a colour code.
        private var lastColorTry = Date.distantPast
        private var isReadingColor = false
        init(onScan: @escaping ([String]) -> Void) { self.onScan = onScan }

        func dataScanner(_ scanner: DataScannerViewController, didAdd added: [RecognizedItem], allItems: [RecognizedItem]) {
            report(allItems, from: scanner)
        }

        func dataScanner(_ scanner: DataScannerViewController, didUpdate updated: [RecognizedItem], allItems: [RecognizedItem]) {
            report(allItems, from: scanner)
        }

        private func report(_ items: [RecognizedItem], from scanner: DataScannerViewController) {
            let texts = items.compactMap { item -> String? in
                if case .barcode(let code) = item { code.payloadStringValue } else { nil }
            }
            let plain = texts.filter { !ColorCode.isFirstLayer($0) }
            if !plain.isEmpty { onScan(plain) }
            if plain.count < texts.count { readColor(from: scanner) }
        }

        /// The live camera reads one layer of a colour code. The other two need a still picture, which
        /// keeps its colours sharper than the moving one. It is tried again while the code stays in view.
        private func readColor(from scanner: DataScannerViewController) {
            guard !isReadingColor, Date.now.timeIntervalSince(lastColorTry) > 1.5 else { return }
            isReadingColor = true
            lastColorTry = .now
            Task {
                defer { isReadingColor = false }
                guard let photo = try? await scanner.capturePhoto(), let image = CIImage(image: photo) else { return }
                let picture = Picture(image: image)
                let texts = await Task.detached { ColorCode.texts(in: picture.image) }.value
                    .filter { !ColorCode.isFirstLayer($0) }
                if !texts.isEmpty { onScan(texts) }
            }
        }
    }
}

/// Lets a picture be read away from the main thread.
private nonisolated struct Picture: @unchecked Sendable {
    let image: CIImage
}

/// Reads the QR codes in a saved picture, colour codes included.
nonisolated func qrTexts(inImage data: Data) -> [String] {
    guard let image = CIImage(data: data) else { return [] }
    return ColorCode.texts(in: image)
}
