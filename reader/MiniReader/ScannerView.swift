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
    /// What a dense code held (see `Dense`), or why none read, with the picture that didn't read saved
    /// as a file for sharing. The last is true when the person asked for the picture themselves, and
    /// false when the live camera saw the code's marker.
    let onDense: (Result<Data, Dense.Miss>, URL?, Bool) -> Void
    /// The live camera saw the marker of a dense code, and a still picture of it is being read. That
    /// takes a moment, and `onDense` follows.
    let onDenseSeen: () -> Void
    /// A Lux code is in view (see `LuxCode`), so its own camera should take over. The text is that of the
    /// small QR code beside it, or nil when a still picture the person asked for showed the Lux code.
    let onLuxSeen: (String?) -> Void

    func makeCoordinator() -> Coordinator {
        Coordinator(colorRetry: colorRetry, colorFresh: colorFresh, onScan: onScan, onColorMiss: onColorMiss, onDense: onDense, onDenseSeen: onDenseSeen, onLuxSeen: onLuxSeen)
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
        coordinator.onDenseSeen = onDenseSeen
        coordinator.onLuxSeen = onLuxSeen
        if isActive { try? scanner.startScanning() } else { scanner.stopScanning() }
        if coordinator.colorFresh != colorFresh {
            coordinator.colorFresh = colorFresh
            coordinator.forget()
            if isActive { coordinator.readAsked(from: scanner) }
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
        var onDense: (Result<Data, Dense.Miss>, URL?, Bool) -> Void
        var onDenseSeen: () -> Void
        var onLuxSeen: (String?) -> Void
        /// Dense codes already read, by the marker the live camera sees in the middle of each.
        private var densed: [String: Data] = [:]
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
             onDense: @escaping (Result<Data, Dense.Miss>, URL?, Bool) -> Void, onDenseSeen: @escaping () -> Void, onLuxSeen: @escaping (String?) -> Void) {
            self.colorRetry = colorRetry
            self.colorFresh = colorFresh
            self.onScan = onScan
            self.onColorMiss = onColorMiss
            self.onDense = onDense
            self.onDenseSeen = onDenseSeen
            self.onLuxSeen = onLuxSeen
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
            // The small QR code beside a Lux code. The Lux code goes first: its camera takes this one's place.
            if let mark = texts.first(where: { LuxCode.isMarker($0) }), !isReadingColor {
                onLuxSeen(mark.trimmingCharacters(in: .whitespacesAndNewlines))
            }
            // The live camera reads one layer of a colour code as if it were an ordinary code, and the
            // small marker in the middle of a dense code. Neither is a nano app by itself.
            let layers = texts.filter { ColorCode.isFirstLayer($0) }
            let marks = texts.filter { Dense.isMarker($0) }.map { $0.trimmingCharacters(in: .whitespacesAndNewlines) }
            let plain = texts.filter { !ColorCode.isFirstLayer($0) && !Dense.isMarker($0) && !LuxCode.isMarker($0) } + layers.compactMap { solved[$0] }
            if !plain.isEmpty { onScan(plain, false) }
            if let mark = marks.first {
                // A dense code read already opens from memory. A new one gets a still picture.
                if let data = densed[mark] {
                    onDense(.success(data), nil, false)
                } else if !missed.contains(mark) {
                    readDense(from: scanner, mark: mark)
                }
            }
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
                if let photo = try? await scanner.capturePhoto(), let image = CIImage(image: photo) {
                    let picture = Picture(image: image)
                    result = await Task.detached { ColorCode.read(picture.image, known: known) }.value
                }
                finishColor(result, asked: asked)
            }
        }

        /// Tells the screen what a picture of a colour code gave.
        private func finishColor(_ result: (whole: String?, layers: [String]), asked: Bool) {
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

        /// The live camera saw the marker of a dense code: takes still pictures and reads the code.
        func readDense(from scanner: DataScannerViewController, mark: String) {
            guard !isReadingColor else { return }
            isReadingColor = true
            lastColorTry = .now
            onDenseSeen()
            Task {
                defer { isReadingColor = false }
                let shots = await densePictures(from: scanner)
                if case .success(let data)? = shots.dense {
                    densed[mark] = data
                    onDense(.success(data), nil, false)
                } else {
                    // Left alone until it has been out of view, like a colour code that didn't read.
                    missed.insert(mark)
                    var miss = Dense.Miss.noCode
                    if case .failure(let found)? = shots.dense { miss = found }
                    onDense(.failure(miss), await kept(shots.last), false)
                }
            }
        }

        /// The person asked for a picture. A dense code is looked for first, since that is quick to
        /// rule out, and then a colour code in the same picture.
        func readAsked(from scanner: DataScannerViewController) {
            guard !isReadingColor else { return }
            isReadingColor = true
            lastColorTry = .now
            Task {
                defer { isReadingColor = false }
                let shots = await densePictures(from: scanner)
                if case .success(let data)? = shots.dense {
                    densed[Dense.marker(for: data)] = data
                    onDense(.success(data), nil, true)
                    return
                }
                // A Lux code has a frame of its own that can pass for something else, so it is looked for before
                // a miss is reported. One picture may be enough; if not, its own camera adds up several.
                if let picture = shots.last {
                    switch await LuxCode.read(picture.image) {
                    case .packed(let data):
                        onDense(.success(data), nil, true)
                        return
                    case .unreadable:
                        onLuxSeen(nil)
                        return
                    case .otherFile, .nothing: break
                    }
                }
                if case .failure(let miss)? = shots.dense, miss.stage != .noCode {
                    onDense(.failure(miss), await kept(shots.last), true)
                    return
                }
                var result: (whole: String?, layers: [String]) = (nil, [])
                if let picture = shots.last {
                    result = await Task.detached { ColorCode.read(picture.image) }.value
                }
                if result.whole == nil && result.layers.isEmpty {
                    // Neither kind of code. The picture is kept, in case one should have been found.
                    onDense(.failure(.noCode), await kept(shots.last), true)
                } else {
                    finishColor(result, asked: true)
                }
            }
        }

        /// Up to three still pictures, until a dense code reads from one. A hand moves, and the next
        /// picture is often the sharper one. `dense` is nil when no picture could be taken.
        private func densePictures(from scanner: DataScannerViewController) async -> (dense: Result<Data, Dense.Miss>?, last: Picture?) {
            var best: Dense.Miss?
            var last: Picture?
            for _ in 0..<3 {
                guard let photo = try? await scanner.capturePhoto(), let image = CIImage(image: photo) else { break }
                let picture = Picture(image: image)
                last = picture
                switch await Task.detached(operation: { denseCode(in: picture.image) }).value {
                case .success(let data):
                    return (.success(data), picture)
                case .failure(let miss):
                    if best.map({ miss.tellsMore(than: $0) }) ?? true { best = miss }
                }
                // Nothing like a dense code in view: another picture won't find one.
                if best?.stage == .noCode { break }
            }
            return (best.map { .failure($0) }, last)
        }

        /// A picture that didn't read, saved for the card's share button so that it can be looked into.
        private func kept(_ picture: Picture?) async -> URL? {
            guard let picture else { return nil }
            return await Task.detached { Dense.save(missed: picture.image) }.value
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
