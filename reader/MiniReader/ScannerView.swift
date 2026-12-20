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
            qualityLevel: .accurate,          // mini app codes are dense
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
        init(onScan: @escaping ([String]) -> Void) { self.onScan = onScan }

        func dataScanner(_ scanner: DataScannerViewController, didAdd added: [RecognizedItem], allItems: [RecognizedItem]) {
            report(allItems)
        }

        func dataScanner(_ scanner: DataScannerViewController, didUpdate updated: [RecognizedItem], allItems: [RecognizedItem]) {
            report(allItems)
        }

        private func report(_ items: [RecognizedItem]) {
            let texts = items.compactMap { item -> String? in
                if case .barcode(let code) = item { code.payloadStringValue } else { nil }
            }
            if !texts.isEmpty { onScan(texts) }
        }
    }
}

/// Reads the QR codes in a saved picture.
nonisolated func qrTexts(inImage data: Data) -> [String] {
    guard let image = CIImage(data: data) else { return [] }
    let detector = CIDetector(ofType: CIDetectorTypeQRCode, context: nil,
                              options: [CIDetectorAccuracy: CIDetectorAccuracyHigh])
    return (detector?.features(in: image) ?? []).compactMap { ($0 as? CIQRCodeFeature)?.messageString }
}
