import CoreImage
import SwiftUI
import VisionKit

/// Live camera that reports the text of the QR codes it sees.
struct ScannerView: UIViewControllerRepresentable {
    let isActive: Bool
    /// Changes when the person asks for another try at a colour code.
    let colorRetry: Int
    /// Changes when the person asks for a colour code to be read from scratch, with the button.
    let colorFresh: Int
    /// The codes in view. `asked` is true when the person asked for the picture themselves.
    let onScan: (_ texts: [String], _ asked: Bool) -> Void
    /// A colour code was seen, but a still picture didn't give all three layers. These are the inks
    /// of the ones still missing.
    let onColorMiss: ([String]) -> Void
    /// The person asked for a picture and it held no colour code. This is what a dense code in it
    /// held (see `Dense`), or why none read, with the picture saved as a file for sharing.
    let onDense: (Result<Data, Dense.Miss>, URL?) -> Void

    func makeCoordinator() -> Coordinator {
        Coordinator(colorRetry: colorRetry, colorFresh: colorFresh, onScan: onScan, onColorMiss: onColorMiss, onDense: onDense)
    }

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
        let coordinator = context.coordinator
        coordinator.onScan = onScan
        coordinator.onColorMiss = onColorMiss
        coordinator.onDense = onDense
        if isActive { try? scanner.startScanning() } else { scanner.stopScanning() }
        if coordinator.colorFresh != colorFresh {
            coordinator.colorFresh = colorFresh
            coordinator.forget()
            if isActive { coordinator.readColor(from: scanner, asked: true) }
        } else if coordinator.colorRetry != colorRetry {
            coordinator.colorRetry = colorRetry
            if isActive { coordinator.readColor(from: scanner, asked: true) }
        }
    }

    static func dismantleUIViewController(_ scanner: DataScannerViewController, coordinator: Coordinator) {
        scanner.stopScanning()
    }

    final class Coordinator: NSObject, DataScannerViewControllerDelegate {
        var colorRetry: Int
        var colorFresh: Int
        var onScan: ([String], Bool) -> Void
        var onColorMiss: ([String]) -> Void
        var onDense: (Result<Data, Dense.Miss>, URL?) -> Void
        /// Colour codes already read, by the one layer the live camera sees, and the ones that didn't
        /// read. Taking a still makes the shutter sound, so each code gets one try by itself.
        private var solved: [String: String] = [:]
        private var missed: Set<String> = []
        private var lastLayer: String?
        /// The layers read so far of the code in `lastLayer`. Each new picture only has to add the rest.
        private var gathered: [String] = []
        private var lastColorTry = Date.distantPast
        private var isReadingColor = false

        init(colorRetry: Int, colorFresh: Int, onScan: @escaping ([String], Bool) -> Void, onColorMiss: @escaping ([String]) -> Void,
             onDense: @escaping (Result<Data, Dense.Miss>, URL?) -> Void) {
            self.colorRetry = colorRetry
            self.colorFresh = colorFresh
            self.onScan = onScan
            self.onColorMiss = onColorMiss
            self.onDense = onDense
        }

        func dataScanner(_ scanner: DataScannerViewController, didAdd added: [RecognizedItem], allItems: [RecognizedItem]) {
            report(allItems, from: scanner)
        }

        func dataScanner(_ scanner: DataScannerViewController, didUpdate updated: [RecognizedItem], allItems: [RecognizedItem]) {
            report(allItems, from: scanner)
        }

        /// A code that didn't read gets another try once it has left the view and come back, though
        /// not straight away: the camera often loses sight of a code for a moment.
        func dataScanner(_ scanner: DataScannerViewController, didRemove removed: [RecognizedItem], allItems: [RecognizedItem]) {
            if allItems.isEmpty, Date.now.timeIntervalSince(lastColorTry) > 6 { missed = [] }
        }

        private func report(_ items: [RecognizedItem], from scanner: DataScannerViewController) {
            let texts = items.compactMap { item -> String? in
                if case .barcode(let code) = item { code.payloadStringValue } else { nil }
            }
            // The live camera reads one layer of a colour code as if it were an ordinary code.
            let layers = texts.filter { ColorCode.isFirstLayer($0) }
            let plain = texts.filter { !ColorCode.isFirstLayer($0) } + layers.compactMap { solved[$0] }
            if !plain.isEmpty { onScan(plain, false) }
            if let new = layers.first(where: { solved[$0] == nil && !missed.contains($0) }) {
                if new != lastLayer { gathered = [] }
                lastLayer = new
                readColor(from: scanner, asked: false)
            }
        }

        /// Starts again with nothing known, for when the person asks for a picture themselves.
        func forget() {
            lastLayer = nil
            gathered = []
            missed = []
        }

        /// Takes a still picture, which has all three layers, and reads the colour code from it.
        func readColor(from scanner: DataScannerViewController, asked: Bool) {
            guard !isReadingColor else { return }
            isReadingColor = true
            lastColorTry = .now
            let layer = lastLayer
            // The live camera has already read one layer, so the picture only needs the other two.
            let known = gathered + (layer.map { [$0] } ?? [])
            Task {
                defer { isReadingColor = false }
                var result: (whole: String?, layers: [String]) = (nil, known)
                var dense: Result<Data, Dense.Miss>?
                var missed: URL?
                if let photo = try? await scanner.capturePhoto(), let image = CIImage(image: photo) {
                    let picture = Picture(image: image)
                    result = await Task.detached { ColorCode.read(picture.image, known: known) }.value
                    // A dense code has no QR code in it for the live camera to notice, so it is only
                    // looked for when the person asked for the picture and no colour code was in it.
                    if asked && result.layers.isEmpty {
                        dense = await Task.detached { denseCode(in: picture.image) }.value
                        // One that was found and didn't read gets two more pictures without being
                        // asked: a hand moves, and the next picture is often the sharper one.
                        var tries = 1
                        while case .failure(let miss)? = dense, miss.stage != .noCode, tries < 3,
                              let photo = try? await scanner.capturePhoto(), let image = CIImage(image: photo) {
                            tries += 1
                            let again = Picture(image: image)
                            switch await Task.detached(operation: { denseCode(in: again.image) }).value {
                            case .success(let data): dense = .success(data)
                            case .failure(let other): if other.tellsMore(than: miss) { dense = .failure(other) }
                            }
                        }
                        // Kept for the card's share button, so that a picture that didn't read can be looked into.
                        if case .failure? = dense { missed = await Task.detached { Dense.save(missed: picture.image) }.value }
                    }
                }
                // Asked for, and no colour code in it: say what the dense reader made of the picture.
                if let dense {
                    onDense(dense, missed)
                    return
                }
                // The layer the live camera can see, so the same code isn't photographed again.
                let seen = result.layers.first { ColorCode.isFirstLayer($0) }
                if let whole = result.whole {
                    if let seen { solved[seen] = whole }
                    gathered = []
                    onScan([whole], asked)
                } else {
                    if let seen { missed.insert(seen) }
                    gathered = result.layers
                    onColorMiss(ColorCode.missing(from: result.layers))
                }
            }
        }
    }
}

/// Lets a picture be read away from the main thread.
private nonisolated struct Picture: @unchecked Sendable {
    let image: CIImage
}

/// The dense code in a picture, or why there wasn't one to read.
nonisolated func denseCode(in image: CIImage) -> Result<Data, Dense.Miss> {
    do { return .success(try Dense.read(image)) } catch { return .failure(error) }
}

/// The dense code in a saved picture.
nonisolated func denseCode(inImage data: Data) -> Result<Data, Dense.Miss> {
    guard let image = CIImage(data: data) else { return .failure(.noCode) }
    return denseCode(in: image)
}

/// Reads the QR codes in a saved picture, colour codes included.
nonisolated func qrTexts(inImage data: Data) -> [String] {
    guard let image = CIImage(data: data) else { return [] }
    return ColorCode.texts(in: image)
}
