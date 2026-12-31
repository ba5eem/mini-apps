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
    /// A still picture is being taken to read a dense code from: the first or the second. `onDense`
    /// follows the last.
    let onDenseSeen: (_ picture: Int) -> Void
    /// A dense code read from a still picture. The text is a short code that says which picture it
    /// read from, what the code looked like in it and how long it took, for test builds to show.
    let onDenseRead: (String) -> Void
    /// A Lux code is in view (see `LuxCode`), so its own camera should take over. The text is that of the
    /// small QR code beside it, or nil when a still picture the person asked for showed the Lux code.
    let onLuxSeen: (String?) -> Void

    /// How many still pictures a dense code gets before Bitzy says that it didn't read. Each one costs
    /// about a second, and a code that two pictures can't read is seldom read by a third.
    static let pictures = 2

    func makeCoordinator() -> Coordinator {
        Coordinator(colorRetry: colorRetry, colorFresh: colorFresh, onScan: onScan, onColorMiss: onColorMiss, onDense: onDense,
                    onDenseSeen: onDenseSeen, onDenseRead: onDenseRead, onLuxSeen: onLuxSeen)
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
        coordinator.onDenseRead = onDenseRead
        if isActive { try? scanner.startScanning() } else { scanner.stopScanning(); coordinator.rest() }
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
        var onDenseSeen: (Int) -> Void
        var onDenseRead: (String) -> Void
        var onLuxSeen: (String?) -> Void
        /// Dense codes already read, by the marker the live camera sees in the middle of each.
        private var densed: [String: Data] = [:]
        /// Dense codes that didn't read. One is left alone until it has been out of view for a few
        /// seconds, or the person asks for a picture.
        private var misses = Dense.Misses()
        /// The markers of the dense codes the live camera saw last, and when.
        private var lastMarks: (texts: Set<String>, seen: Date) = ([], .distantPast)
        /// Colour codes already read, by the one layer the live camera sees, and the ones that didn't
        /// read. Taking a still makes the shutter sound, so each code gets one try by itself.
        private var solved: [String: String] = [:]
        private var missed: Set<String> = []
        private var lastLayer: String?
        /// The layers read so far of the code in `lastLayer`. Each new picture only has to add the rest.
        private var gathered: [String] = []
        private var lastColorTry = Date.distantPast
        /// When the still picture now being taken and read was asked for.
        private var readingSince = Date.distantPast
        /// True while a still picture is being taken and read. A read that has not ended after most of
        /// a minute is taken to be lost, so that one stuck picture can't stop every later one.
        private var isReading: Bool { Date.now.timeIntervalSince(readingSince) < 45 }

        init(colorRetry: Int, colorFresh: Int, onScan: @escaping ([String], Bool) -> Void, onColorMiss: @escaping ([String]) -> Void,
             onDense: @escaping (Result<Data, Dense.Miss>, URL?, Bool) -> Void, onDenseSeen: @escaping (Int) -> Void,
             onDenseRead: @escaping (String) -> Void, onLuxSeen: @escaping (String?) -> Void) {
            self.colorRetry = colorRetry
            self.colorFresh = colorFresh
            self.onScan = onScan
            self.onColorMiss = onColorMiss
            self.onDense = onDense
            self.onDenseSeen = onDenseSeen
            self.onDenseRead = onDenseRead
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
            // A dense code that didn't read has gone out of view. How long for is what counts.
            misses.lost(denseMarks(in: codeTexts(of: removed)))
        }

        /// The camera has stopped, and says nothing more about the codes it had in view.
        func rest() {
            misses.rest()
        }

        /// The text of each QR code among `items`.
        private func codeTexts(of items: [RecognizedItem]) -> [String] {
            items.compactMap { item -> String? in
                if case .barcode(let code) = item { code.payloadStringValue } else { nil }
            }
        }

        /// The markers of dense codes among the texts of QR codes.
        private func denseMarks(in texts: [String]) -> [String] {
            texts.filter { Dense.isMarker($0) }.map { $0.trimmingCharacters(in: .whitespacesAndNewlines) }
        }

        private func report(_ items: [RecognizedItem], from scanner: DataScannerViewController) {
            let texts = codeTexts(of: items)
            // The small QR code beside a Lux code. The Lux code goes first: its camera takes this one's place.
            if let mark = texts.first(where: { LuxCode.isMarker($0) }), !isReading {
                onLuxSeen(mark.trimmingCharacters(in: .whitespacesAndNewlines))
            }
            // The live camera reads one layer of a colour code as if it were an ordinary code, and the
            // small marker in the middle of a dense code. Neither is a nano app by itself.
            let layers = texts.filter { ColorCode.isFirstLayer($0) }
            let marks = denseMarks(in: texts)
            let plain = texts.filter { !ColorCode.isFirstLayer($0) && !Dense.isMarker($0) && !LuxCode.isMarker($0) } + layers.compactMap { solved[$0] }
            if !plain.isEmpty { onScan(plain, false) }
            if !marks.isEmpty { lastMarks = (Set(marks), .now) }
            if let mark = marks.first {
                // A dense code read already opens from memory. A new one gets a still picture.
                if let data = densed[mark] {
                    onDense(.success(data), nil, false)
                } else if misses.holds(mark) {
                    // One that didn't read is left alone while it stays in view, and when the camera
                    // only lost sight of it for a moment. The card says what to do, and more pictures
                    // of the same thing would only keep the person waiting.
                } else {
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
            misses.forget()
        }

        /// Takes a still picture, which has all three layers, and reads the colour code from it.
        func readColor(from scanner: DataScannerViewController, asked: Bool) {
            guard !isReading else { return }
            let began = Date.now
            readingSince = began
            lastColorTry = began
            let layer = lastLayer
            // The live camera has already read one layer, so the picture only needs the other two.
            let known = gathered + (layer.map { [$0] } ?? [])
            Task {
                defer { finishReading(began) }
                var result: (whole: String?, layers: [String]) = (nil, known)
                if let photo = try? await scanner.capturePhoto(), let image = CIImage(image: photo) {
                    let picture = Picture(image: image)
                    result = await Task.detached { ColorCode.read(picture.image, known: known) }.value
                }
                finishColor(result, asked: asked)
            }
        }

        /// The read that began at `began` is over. A later one may have started if this one was slow.
        private func finishReading(_ began: Date) {
            if readingSince == began { readingSince = .distantPast }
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
            guard !isReading else { return }
            let began = Date.now
            readingSince = began
            lastColorTry = began
            Task {
                defer { finishReading(began) }
                // A page can show more than one dense code. Only the one with this marker will do.
                let shots = await densePictures(from: scanner, markers: [mark])
                if case .success(let data)? = shots.dense {
                    densed[mark] = data
                    if let note = shots.note { onDenseRead(note) }
                    onDense(.success(data), nil, false)
                } else {
                    misses.add(mark)
                    await reportMiss(shots, asked: false)
                }
            }
        }

        /// The person asked for a picture. A dense code is looked for first, since that is quick to
        /// rule out, and then a colour code in the same picture.
        func readAsked(from scanner: DataScannerViewController) {
            guard !isReading else { return }
            let began = Date.now
            readingSince = began
            lastColorTry = began
            // When the live camera has just seen a dense code's marker, that code is the one meant.
            let markers = began.timeIntervalSince(lastMarks.seen) < 2 ? lastMarks.texts : []
            Task {
                defer { finishReading(began) }
                let shots = await densePictures(from: scanner, markers: markers, orColor: markers.isEmpty)
                if case .success(let data)? = shots.dense {
                    densed[Dense.marker(for: data)] = data
                    if let note = shots.note { onDenseRead(note) }
                    onDense(.success(data), nil, true)
                    return
                }
                if let color = shots.color {
                    finishColor(color, asked: true)
                    return
                }
                // A Lux code's corners can pass for something else, so it is looked for before a miss is
                // reported. One picture may be enough; if not, its own camera adds up several.
                if markers.isEmpty, let picture = shots.last {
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
                // None of these kinds of code. The live camera won't try these by itself again while they stay in view.
                for mark in markers { misses.add(mark) }
                await reportMiss(shots, asked: true)
            }
        }

        /// What a run of still pictures gave.
        private struct Shots {
            /// The bytes of the dense code, or the miss that says most. Nil when no picture could be taken.
            var dense: Result<Data, Dense.Miss>?
            /// The last picture taken.
            var last: Picture?
            /// What the first picture held of a colour code, when it was looked at for one and held any.
            var color: (whole: String?, layers: [String])?
            /// After a dense code read: the short code that says how (see `onDenseRead`).
            var note: String?
            var took = Dense.Took()
        }

        /// Tells the screen that no dense code read, with how long it took and the picture that didn't
        /// read, kept in case a code should have been found in it.
        private func reportMiss(_ shots: Shots, asked: Bool) async {
            var miss = Dense.Miss.noPicture
            if case .failure(let found)? = shots.dense { miss = found }
            let began = Date.now
            let file = await kept(shots.last, part: miss.part)
            var took = shots.took
            took.saving = Date.now.timeIntervalSince(began)
            miss.took = took
            onDense(.failure(miss), file, asked)
        }

        /// Up to `pictures` still pictures, until a dense code reads from one. A hand moves, and the next
        /// picture is often the sharper one. `markers` are the markers of the codes that will do (see
        /// `Dense.read`); none means any.
        ///
        /// With `orColor`, the first picture is also looked at for a colour code, unless a dense code's
        /// header read in it.
        private func densePictures(from scanner: DataScannerViewController, markers: Set<String>, orColor: Bool = false) async -> Shots {
            var shots = Shots()
            var best: Dense.Miss?
            for number in 1...ScannerView.pictures {
                onDenseSeen(number)
                let asked = Date.now
                guard let photo = try? await scanner.capturePhoto(), let image = CIImage(image: photo) else { break }
                let taken = Date.now
                shots.took.pictures = number
                shots.took.camera += taken.timeIntervalSince(asked)
                shots.took.megapixels = Int((image.extent.width * image.extent.height / 1_000_000).rounded())
                let picture = Picture(image: image)
                shots.last = picture
                // The first picture gets a quick look, and the last one a long look.
                let thorough = number == ScannerView.pictures
                // What the picture before could not read is only tried again in one that carries more.
                let failed = best.map { [$0] } ?? []
                let result = await Task.detached(operation: { denseReading(in: picture.image, thorough: thorough, markers: markers, failed: failed) }).value
                shots.took.reading += Date.now.timeIntervalSince(taken)
                switch result {
                case .success(let read):
                    shots.dense = .success(read.data)
                    shots.note = "S\(number)-\(read.look.code) \(shots.took.code)"
                    return shots
                case .failure(let miss):
                    if best.map({ miss.tellsMore(than: $0) }) ?? true { best = miss }
                    shots.dense = best.map { .failure($0) }
                }
                // A dark shape with no header in it need not be a dense code. A screen's edge is one,
                // and so is a corner square of a colour code.
                if orColor && number == 1 && best?.stage != .unreadable {
                    let found = await Task.detached { ColorCode.read(picture.image) }.value
                    if found.whole != nil || !found.layers.isEmpty {
                        shots.color = found
                        return shots
                    }
                }
                // Nothing like a dense code in the picture, and no marker says one is there: another
                // picture won't find one.
                if markers.isEmpty && best?.stage == .noCode { break }
            }
            return shots
        }

        /// A picture that didn't read, saved for the card's share button so that it can be looked into:
        /// the part of it with the code in, when that is known.
        private func kept(_ picture: Picture?, part: Dense.Box?) async -> URL? {
            guard let picture else { return nil }
            return await Task.detached { Dense.save(missed: picture.image, part: part) }.value
        }
    }
}

/// Lets a picture be read away from the main thread.
private nonisolated struct Picture: @unchecked Sendable {
    let image: CIImage
}

/// The dense code in a picture and what it looked like there, or why there wasn't one to read.
/// `thorough`, `markers` and `failed` are as in `Dense.reading(width:height:step:thorough:markers:failed:cut:)`.
nonisolated func denseReading(in image: CIImage, thorough: Bool = true, markers: Set<String> = [], failed: [Dense.Miss] = []) -> Result<Dense.Read, Dense.Miss> {
    do { return .success(try Dense.reading(image, thorough: thorough, markers: markers, failed: failed)) } catch { return .failure(error) }
}

/// The bytes of the dense code in a picture, or why there wasn't one to read.
nonisolated func denseCode(in image: CIImage) -> Result<Data, Dense.Miss> {
    denseReading(in: image).map { $0.data }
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
