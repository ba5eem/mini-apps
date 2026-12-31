import Foundation

/// A dense code: an experiment in how much one still picture can carry from a screen to the camera.
/// It is not made of QR codes. It is a square of colour cells, each of red, green and blue at 2, 4, 8
/// or 16 strengths, inside a black frame. One cell in sixteen is a known colour, and from those the
/// reader learns what the camera did to the colours and the sharpness and undoes it. Every bit is then
/// handed, with how sure the reader is of it, to an error-correcting code (LDPC), and a CRC-32 refuses
/// anything that still came out wrong.
///
/// The reader works in light, not in the numbers a picture is stored as. A screen turns numbers into
/// light along a curve, and a camera's blur mixes light. Where the frame's edge is, what a cell
/// averages to and how its neighbours leaked into it only come out right when they are worked out in
/// light.
///
/// `tools/dense.js` makes them and has the format written out at the top. This file is that reader in
/// Swift, step for step, so change both together. Nothing here touches the camera: it is arithmetic on
/// the bytes of a picture.
nonisolated enum Dense {
    /// Why a picture gave no bytes, with what was measured on the way, for the code the card shows.
    struct Miss: Error, Equatable {
        enum Stage: Int {
            /// The camera gave no picture to read.
            case noPicture = 0
            /// Nothing in the picture looked like the black frame.
            case noCode
            /// A frame was found, but what was inside it did not read as a dense code.
            case noHeader
            /// It is a dense code, and the picture was not good enough to read it without doubt.
            case unreadable
        }
        var stage: Stage
        /// How many cells across the code seemed to be, and how many picture pixels to a cell.
        var across = 0, pixels = 0
        /// From the header: bits a channel and the rate in 32nds.
        var m = 0, r = 0
        /// How far the cells of known colour landed from where they should, for red, green and blue,
        /// as a percentage of the gap between two neighbouring strengths. Under 20 reads easily. It is
        /// no guide to a poor picture: past about 25, 56, 115 and 230 (for 2, 4, 8 and 16 strengths)
        /// it falls again, because a fit that can't tell the cells apart pulls them all to the middle.
        var scatter: [Int] = []
        /// Which way the cells were read (see `Way`), and how many hundredths of each bit the cells of
        /// known colour said the picture carried. A code reads when that is well above its rate.
        var way: Way?
        var carries = 0
        /// How many other dense codes in the same picture did read. They were not the one asked for.
        var others = 0
        /// The part of the photograph the code was read from, when it was read from a photograph.
        var part: Box?
        /// How long the pictures and the reading took, when that was timed.
        var took: Took?

        static let noCode = Miss(stage: .noCode), noPicture = Miss(stage: .noPicture)

        /// A short code to read out, such as `D3-117-6-120-12-15-30-l48`: the stage, cells across, pixels
        /// a cell, bits a channel and rate run together, the three scatters, then the way that came
        /// nearer to reading (`l` for light, `n` for numbers) with how many hundredths of each bit the
        /// picture carried that way. `+1` on the end says that one other dense code in the picture did
        /// read. How long it took comes last, when that was timed (see `Took`).
        var code: String {
            var parts = ["D\(stage.rawValue)"]
            if across > 0 { parts += ["\(across)", "\(pixels)"] }
            if m > 0 { parts.append("\(m)\(r < 10 ? "0" : "")\(r)") }
            parts += scatter.map(String.init)
            if let way { parts.append("\(way.rawValue)\(carries)") }
            let more: String = others > 0 ? "+\(others)" : ""
            let time: String = took.map { " " + $0.code } ?? ""
            return parts.joined(separator: "-") + more + time
        }

        /// True when this one says more about the picture than `other` does.
        func tellsMore(than other: Miss) -> Bool {
            if stage != other.stage { return stage.rawValue > other.stage.rawValue }
            if way != nil && other.way != nil { return carries > other.carries }
            return scatter.reduce(0, +) < other.scatter.reduce(0, +)
        }
    }

    /// The two ways the blur in a picture can be undone. A lens blurs light. A phone then smooths the
    /// colour of its picture, and does that to the picture's numbers, which are not light.
    enum Way: String {
        case light = "l", numbers = "n"
    }

    private static let rings = 4, pilotEvery = 4, headerBits = 48, columnWeight = 3
    /// A dense code can carry a very small QR code in its middle, for the live camera to notice it by:
    /// a white square this many cells a side. Only a data square this big or bigger can carry one.
    private static let mark = 27, markMinimum = 60
    private static let markStart = "miniapp:*"

    /// True for the text of the small QR code in the middle of a dense code. The dense code round it
    /// is what holds the nano app; this only says that one is there, and which.
    static func isMarker(_ text: String) -> Bool {
        // The small QR code beside a Lux code starts the same way (see `LuxCode`).
        let text = text.trimmingCharacters(in: .whitespacesAndNewlines).lowercased()
        return text.hasPrefix(markStart) && !text.hasPrefix(markStart + "lux")
    }

    /// The marker a dense code holding these bytes carries.
    static func marker(for bytes: Data) -> String {
        let check = String(crc16(bytes), radix: 16, uppercase: true)
        return markStart + String(repeating: "0", count: 4 - check.count) + check
    }

    /// Is cell (x, y) of an `n`-cell data square under the marker?
    private static func underMark(_ n: Int, _ x: Int, _ y: Int) -> Bool {
        let a = (n - mark) >> 1
        return x >= a && x < a + mark && y >= a && y < a + mark
    }
    private static let seedPilot: UInt32 = 0x9E37_79B9, seedPerm: UInt32 = 0x85EB_CA6B
    private static let seedScramble: UInt32 = 0xC2B2_AE35, seedLDPC: UInt32 = 0x27D4_EB2F
    /// How many dark shapes to try as the frame. A photo has other dark things in it.
    private static let candidates = 6
    /// A pixel counts as part of the frame when its brightest colour gives less than this share of the
    /// light that the picture's bright parts give. The first share is right for a sharp picture. In a
    /// soft one the white either side of a thin frame leaks into it, so when nothing found that way
    /// reads as a code, the search is run again with the second, which lets more through (and more of
    /// what is round the code, which is why it is second).
    private static let darks = [0.13, 0.25]

    /// The numbers a screen is given for each strength when the strengths are spaced by the light they
    /// give (see `tools/dense.js`), by bits a channel.
    private static let spaced: [[Int]] = [
        [], [0, 255], [0, 142, 202, 255], [0, 95, 132, 161, 186, 209, 232, 255],
        [0, 65, 92, 112, 128, 142, 156, 168, 179, 191, 202, 212, 223, 234, 244, 255],
    ]

    /// The number a screen is given for each strength of a colour. The first dense codes spaced them
    /// evenly as numbers; `byLight` is for the ones that space them by light.
    static func shades(m: Int, byLight: Bool) -> [Int] {
        let top = (1 << m) - 1
        return byLight ? spaced[m] : (0...top).map { Int((255 * Double($0) / Double(top)).rounded()) }
    }

    /// How much light a screen gives for each number from 0 to 255 (the sRGB curve), full light being 255.
    private static let light: [Double] = (0..<256).map { number in
        let s = Double(number) / 255
        return 255 * (s <= 0.04045 ? s / 12.92 : pow((s + 0.055) / 1.055, 2.4))
    }

    /// Each number from 0 to 255 as itself, for measuring a picture in its own numbers.
    private static let plain: [Double] = (0..<256).map { Double($0) }

    /// phi(x) = -log(tanh(x / 2)), which the error-correcting decoder needs for every bit of every check
    /// (see `Code.decoded`): a table of it for x from 0 to 32 in steps of 1/256, each taken at its middle.
    /// phi undoes itself, so the one table serves both ways.
    static let phiSteps = 256
    static let phi: [Float] = (0..<32 * phiSteps).map { Float(-log(tanh((Double($0) + 0.5) / Double(2 * phiSteps)))) }

    /// The bytes a dense code in a picture holds. `pixels` is `width` x `height` pixels of `step` bytes
    /// each, red, green and blue first.
    static func read(_ pixels: [UInt8], width: Int, height: Int, step: Int = 3) throws(Miss) -> Data {
        try reading(pixels, width: width, height: height, step: step).data
    }

    /// As `read`, and also what the code looked like in the picture.
    ///
    /// The cells of known colour say how much a picture carries before any of the long sums are done,
    /// and the sums are kept for the look that has most to go on. A picture that should read at once
    /// is read. One that only might is left alone in two cases, and the miss then says what it
    /// carried: when `closer` says that a closer look at the code will follow if it fills this
    /// picture, and when one of the looks in `failed` was at this code, carried as much and did not
    /// read.
    static func reading(_ pixels: [UInt8], width: Int, height: Int, step: Int = 3, closer: Bool = false, failed: [Miss] = []) throws(Miss) -> Read {
        guard width > 8, height > 8, step >= 3, pixels.count >= width * height * step else { throw .noCode }
        let picture = Picture(pixels: pixels, w: width, h: height, step: step)
        var miss = Miss.noCode
        for share in darks {
            let shapes = shapes(picture, share: share)
            for rank in 0..<min(candidates, shapes.blobs.count) {
                guard let corners = locate(picture, shapes, rank: rank) else { continue }
                let across = cellsAcross(picture, corners)
                // The first frame found is the likeliest, so it is the one a miss reports.
                if miss.stage == .noCode {
                    let side = hypot(corners[1].x - corners[0].x, corners[1].y - corners[0].y)
                    miss = Miss(stage: .noHeader, across: across, pixels: across > 0 ? Int((side / Double(across)).rounded()) : 0)
                }
                guard across > 2 * rings else { continue }
                let raw = sample(picture, corners, across)
                guard let head = header(raw, across) else { continue }
                let side = hypot(corners[1].x - corners[0].x, corners[1].y - corners[0].y)
                miss = Miss(stage: .unreadable, across: across, pixels: Int((side / Double(across)).rounded()), m: head.m, r: head.r)
                func upright(_ raw: [Float]) -> [Float] {
                    var upright = [Float](repeating: 0, count: raw.count)
                    for cell in 0..<across * across {
                        let from = turned(cell, across, head.turn) * 3
                        upright[cell * 3] = raw[from]; upright[cell * 3 + 1] = raw[from + 1]; upright[cell * 3 + 2] = raw[from + 2]
                    }
                    return upright
                }
                // The cells measured both ways (see `Way`). Which way reads depends on what blurred the
                // picture most, and the cells of known colour say that: the way they say carries more is
                // tried first, and the other if that does not read.
                let ways: [(way: Way, cells: [Float])] = [(.light, upright(raw)), (.numbers, upright(sample(picture, corners, across, numbers: true)))]
                let promise = ways.map { decode($0.cells, across, head, numbers: $0.way == .numbers, passes: 0) }
                let order = promise[1].carries > promise[0].carries ? [1, 0] : [0, 1]
                miss.scatter = promise[order[0]].scatter
                miss.way = ways[order[0]].way
                miss.carries = promise[order[0]].carries
                let waits = closer && fillsPicture(across: across, pixels: miss.pixels, side: max(width, height))
                // The most that a look at this code carried and could not be read from.
                let same = failed.filter { $0.stage == .unreadable && $0.across == across && $0.m == head.m && $0.r == head.r }
                var beaten: Int = same.map(\.carries).max() ?? -1
                for index in order where couldRead(carries: promise[index].carries, r: head.r) {
                    let carried = promise[index].carries
                    if !couldRead(carries: carried, r: head.r, over: atOnce) && (waits || carried <= beaten) { continue }
                    let found = decode(ways[index].cells, across, head, numbers: ways[index].way == .numbers)
                    if let data = found.data {
                        let look = Look(across: across, pixels: miss.pixels, m: head.m, r: head.r, scatter: found.scatter, way: ways[index].way, carries: found.carries)
                        return Read(data: data, look: look)
                    }
                    beaten = max(beaten, carried)
                }
                throw miss
            }
        }
        throw miss
    }

    /// What a code that read looked like in its picture: the figures a miss gives (see `Miss`).
    struct Look: Equatable {
        var across = 0, pixels = 0, m = 0, r = 0
        var scatter: [Int] = []
        var way: Way?
        var carries = 0

        /// A short code to read out, such as `117-8-219-31-15-34-n61`: cells across, pixels a cell, bits a
        /// channel and rate run together, the three scatters, then the way it read (`l` for light, `n`
        /// for numbers) with how many hundredths of each bit the picture carried.
        var code: String {
            var parts: [String] = ["\(across)", "\(pixels)", "\(m)\(r < 10 ? "0" : "")\(r)"] + scatter.map(String.init)
            if let way { parts.append("\(way.rawValue)\(carries)") }
            return parts.joined(separator: "-")
        }
    }

    /// The bytes a dense code held, and what the code looked like in the picture they were read from.
    struct Read: Equatable {
        var data: Data
        var look: Look
    }

    /// How long a read took: how many still pictures, and the seconds spent waiting for the camera,
    /// reading the pictures and, after a miss, saving the one that didn't read.
    struct Took: Equatable {
        var pictures = 0
        var camera = 0.0, reading = 0.0
        var saving: Double?
        /// How big the last picture was, in millions of pixels. Zero when that is not known.
        var megapixels = 0

        /// A short code to read out, such as `T2-1.1-0.5`: two pictures, 1.1 seconds of camera and 0.5
        /// of reading. A fourth number is the seconds spent saving the picture. ` P12` on the end says
        /// that the camera's picture was 12 million pixels.
        var code: String {
            "T\(pictures)-" + ([camera, reading] + (saving.map { [$0] } ?? [])).map { String(format: "%.1f", $0) }.joined(separator: "-")
                + (megapixels > 0 ? " P\(megapixels)" : "")
        }
    }

    /// The dense codes that didn't read, by marker, so that the camera doesn't take pictures of the
    /// same code over and over while it stays in view.
    struct Misses {
        /// When each went out of view: the far future while it is still in view.
        private var left: [String: Date] = [:]
        /// How many seconds a code must be out of view before it gets another try by itself. The
        /// camera often loses sight of a code for a moment, and that is not somebody pointing afresh.
        static let away = 4.0

        /// The code with this marker didn't read, and is in view.
        mutating func add(_ mark: String) { left[mark] = .distantFuture }

        /// The camera lost sight of the codes with these markers.
        mutating func lost(_ marks: [String], at now: Date = .now) {
            for mark in marks where left[mark] != nil { left[mark] = now }
        }

        /// The camera has stopped, and says nothing more about the codes it had in view.
        mutating func rest(at now: Date = .now) {
            for (mark, time) in left where time == .distantFuture { left[mark] = now }
        }

        /// The code with this marker is in view. True when it is one that didn't read and should be
        /// left alone. One that has been out of view for long enough is forgotten, and gets its try.
        mutating func holds(_ mark: String, at now: Date = .now) -> Bool {
            guard let time = left[mark] else { return false }
            if now.timeIntervalSince(time) < Self.away {
                left[mark] = .distantFuture
                return true
            }
            left[mark] = nil
            return false
        }

        /// Every code gets a try again, as when the person asks for a picture.
        mutating func forget() { left = [:] }
    }

    /// A place in a picture, in pixels from its top left corner.
    struct Box: Equatable {
        var x: Double, y: Double, width: Double, height: Double
        var longer: Double { max(width, height) }

        /// How much of the two boxes together is in both: 1 for the same box, 0 for boxes apart.
        func overlap(_ other: Box) -> Double {
            let w = min(x + width, other.x + other.width) - max(x, other.x), h = min(y + height, other.y + other.height) - max(y, other.y)
            guard w > 0, h > 0 else { return 0 }
            return w * h / (width * height + other.width * other.height - w * h)
        }

        /// True when `other` is a smaller box inside this one.
        func holds(_ other: Box) -> Bool {
            other.x >= x && other.y >= y && other.x + other.width <= x + width && other.y + other.height <= y + height
                && other.width * other.height < 0.7 * width * height
        }

        /// True when `other` is inside the middle half of this box, which is where a code keeps its marker.
        func holdsInItsMiddle(_ other: Box) -> Bool {
            other.x >= x + width / 4 && other.y >= y + height / 4
                && other.x + other.width <= x + width * 3 / 4 && other.y + other.height <= y + height * 3 / 4
        }
    }

    /// Pixels, `step` bytes each, of which the first three are red, green and blue.
    typealias Pixels = (bytes: [UInt8], width: Int, height: Int)

    /// Where the dark shapes that might be dense codes are in a picture, the ones shaped like a code
    /// first. A small copy of a photograph is enough to find them in.
    static func frames(_ pixels: [UInt8], width: Int, height: Int, step: Int = 3) -> [Box] {
        guard width > 8, height > 8, step >= 3, pixels.count >= width * height * step else { return [] }
        let picture = Picture(pixels: pixels, w: width, h: height, step: step)
        var likely: [Box] = [], rest: [Box] = []
        for share in darks {
            for blob in shapes(picture, share: share).blobs.prefix(candidates) {
                let box = Box(x: Double(blob.x), y: Double(blob.y), width: Double(blob.width), height: Double(blob.height))
                // The same shape, found again with the other share.
                if (likely + rest).contains(where: { $0.overlap(box) > 0.8 }) { continue }
                // A code is about square and whole. The dark edge of a laptop's screen, or a dark table,
                // is often the biggest shape in a photograph, and is neither.
                let shape = box.width / max(1, box.height)
                let whole = blob.x > 0 && blob.y > 0 && blob.x + blob.width < width - 1 && blob.y + blob.height < height - 1
                if shape > 0.75 && shape < 1.34 && whole { likely.append(box) } else { rest.append(box) }
            }
        }
        // A page can show several codes at once. The one being pointed at is nearest the middle.
        func off(_ box: Box) -> Double { hypot(box.x + box.width / 2 - Double(width) / 2, box.y + box.height / 2 - Double(height) / 2) }
        let nearest = likely.sorted { off($0) < off($1) }
        // A shape in the middle of another is most likely that code's own marker, and is looked at last.
        func marker(_ box: Box) -> Bool { likely.contains { $0.holdsInItsMiddle(box) } }
        // A code sits inside a screen, never round one: a shape with another inside it, anywhere but
        // its middle, waits its turn.
        func round(_ box: Box) -> Bool { likely.contains { box.holds($0) && !box.holdsInItsMiddle($0) } }
        return nearest.filter { !marker($0) && !round($0) } + nearest.filter { !marker($0) && round($0) } + nearest.filter(marker) + rest
    }

    /// Reads the dense code in a photograph `width` by `height` pixels, a part at a time. `cut` gives the
    /// pixels of one part of it, made smaller if need be so that the longer side is `side` pixels at most.
    ///
    /// A small copy of the whole photograph is enough to find where a code might be. Each such part is
    /// then read alone, which is quicker than reading everything and keeps every pixel the camera
    /// gave the code. A phone's still of a screen is so sharp that the screen's own dots can get in the
    /// way, so each part is read at a middling size first and at its full size if nothing read.
    ///
    /// A picture of a page often has several dense codes in it. `markers` are the markers of the ones
    /// wanted (see `marker(for:)`): a code that reads but carries another marker is passed over. With
    /// no markers, the first code that reads is the answer.
    ///
    /// A code held near takes up more of the photograph than the middling size keeps. When a look at
    /// that size finds such a code and can't read it, the part is read again straight away with every
    /// pixel the camera gave it: more pixels to a cell is what a cell with many strengths needs. A miss
    /// then reports that look, which says how many pixels the camera really gave each cell.
    ///
    /// When more pictures can be taken, a quick look at each is better than a long look at one: with
    /// `thorough` false, the first dense code that will not read ends the look, since it is the one
    /// nearest the middle, and no other part is read with every pixel.
    static func read(width: Double, height: Double, step: Int = 3, thorough: Bool = true, markers: Set<String> = [],
                     cut: (_ part: Box, _ side: Double) -> Pixels?) throws(Miss) -> Data {
        try reading(width: width, height: height, step: step, thorough: thorough, markers: markers, cut: cut).data
    }

    /// As `read`, and also what the code looked like in the part it was read from. A miss says which
    /// part of the photograph it was in.
    ///
    /// The long sums are done once for a code that only might read, on the look that carries most
    /// (see `reading(_:width:height:step:closer:failed:)`). `failed` is what the photographs before
    /// this one ended in: a look that carries no more than one of those did is not tried again.
    static func reading(width: Double, height: Double, step: Int = 3, thorough: Bool = true, markers: Set<String> = [], failed: [Miss] = [],
                        cut: (_ part: Box, _ side: Double) -> Pixels?) throws(Miss) -> Read {
        guard width > 8, height > 8, let small = cut(Box(x: 0, y: 0, width: width, height: height), 1000) else { throw .noCode }
        // How many pixels of the photograph one pixel of the small copy stands for.
        let scale = max(width, height) / Double(max(small.width, small.height))
        let parts = frames(small.bytes, width: small.width, height: small.height, step: step).map { box in
            // Some of what is round the frame comes too, so that its edge is still an edge.
            let more = 0.15 * box.longer
            let x = max(0, (box.x - more) * scale), y = max(0, (box.y - more) * scale)
            return Box(x: x, y: y, width: min(width, (box.x + box.width + more) * scale) - x, height: min(height, (box.y + box.height + more) * scale) - y)
        }
        let wanted = Set(markers.map { $0.uppercased() })
        var miss = Miss.noCode
        // Which part the miss is from.
        var missed = -1
        // Parts that need no second look: read already, or read at every pixel the camera gave them.
        var settled: Set<Int> = []
        // The dense codes that read and were not asked for. One code can be in two parts.
        var others: Set<String> = []
        // Parts a code filled and that did not read with every pixel. A wider part that holds one of
        // these can only show the same code smaller, so it is not looked at.
        var spent: [Box] = []
        // The looks that were tried and did not read, in this photograph and the ones before it.
        var failed = failed
        let middling = 1200.0, full = 2400.0

        /// What one look at one part gave.
        enum Seen {
            case nothing
            /// The code asked for.
            case read(Read)
            /// A dense code, and not the one asked for.
            case other(String)
            /// `fills` is true for a dense code that fills its part and will not read.
            case missed(Miss, fills: Bool)
        }
        /// With `closer`, a closer look at the part will follow if a code fills this one.
        func look(_ part: Box, _ side: Double, closer: Bool = false) -> Seen {
            guard let pixels = cut(part, side) else { return .nothing }
            do {
                let found = try reading(pixels.bytes, width: pixels.width, height: pixels.height, step: step, closer: closer, failed: failed)
                let mark = marker(for: found.data).uppercased()
                return wanted.isEmpty || wanted.contains(mark) ? .read(found) : .other(mark)
            } catch {
                let fills = error.stage == .unreadable && fillsPicture(across: error.across, pixels: error.pixels, side: max(pixels.width, pixels.height))
                // A look that waited for a closer one has not been tried.
                if error.stage == .unreadable && !(closer && fills) { failed.append(error) }
                return .missed(error, fills: fills)
            }
        }
        /// Keeps the miss that says most: the first at each stage, which is the one from nearest the
        /// middle, and for the same part the look at every pixel rather than the look at fewer.
        func keep(_ error: Miss, _ index: Int, everyPixel: Bool) {
            guard error.stage.rawValue > miss.stage.rawValue || (index == missed && everyPixel && error.stage == miss.stage) else { return }
            miss = error
            miss.part = parts[index]
            missed = index
        }
        sizes: for side in thorough ? [middling, full] : [middling] {
            // The second time round, only the parts that were made smaller the first time.
            for (index, part) in parts.enumerated() where part.width > 8 && part.height > 8 && !settled.contains(index) && (side == middling || part.longer > middling) {
                if spent.contains(where: { part.holds($0) }) { continue }
                let closer = side < full && part.longer > side
                var seen = look(part, side, closer: closer)
                // The code is there, and this look made it smaller than the camera gave it.
                if case .missed(let error, true) = seen, closer {
                    keep(error, index, everyPixel: false)
                    seen = look(part, full)
                    settled.insert(index)
                    // The first look might have read and was left for the closer one, which carried less
                    // after all: back to the first.
                    let waited = couldRead(carries: error.carries, r: error.r) && !couldRead(carries: error.carries, r: error.r, over: atOnce)
                    if case .missed(let close, _) = seen, waited, error.carries > close.carries {
                        let first = look(part, side)
                        switch first {
                        case .read, .other: seen = first
                        case .nothing, .missed: break
                        }
                    }
                }
                switch seen {
                case .nothing:
                    continue
                case .read(let found):
                    return found
                case .other(let mark):
                    others.insert(mark)
                    settled.insert(index)
                case .missed(let error, let fills):
                    let everyPixel = side == full || settled.contains(index) || part.longer <= side
                    keep(error, index, everyPixel: everyPixel)
                    if fills {
                        if !thorough { break sizes }
                        if everyPixel { spent.append(part) }
                        if part.longer <= side { settled.insert(index) }
                    }
                }
            }
        }
        miss.others = others.count
        throw miss
    }

    // MARK: Numbers both ends agree on

    /// xorshift32, the same as `rng` in `tools/dense.js`.
    struct Random {
        private var state: UInt32
        init(_ seed: UInt32) { state = seed == 0 ? 1 : seed }
        mutating func next() -> UInt32 {
            state ^= state << 13; state ^= state >> 17; state ^= state << 5
            return state
        }
        mutating func below(_ k: Int) -> Int { Int((UInt64(next()) * UInt64(k)) >> 32) }
    }

    static func shuffled(_ array: [UInt32], seed: UInt32) -> [UInt32] {
        var array = array, random = Random(seed)
        var i = array.count - 1
        while i > 0 { array.swapAt(i, random.below(i + 1)); i -= 1 }
        return array
    }

    static func crc16(_ bytes: some Sequence<UInt8>) -> UInt16 {
        var c: UInt16 = 0xFFFF
        for b in bytes {
            c ^= UInt16(b) << 8
            for _ in 0..<8 { c = c & 0x8000 != 0 ? c << 1 ^ 0x1021 : c << 1 }
        }
        return c
    }

    static func crc32(_ bytes: some Sequence<UInt8>) -> UInt32 {
        var c: UInt32 = 0xFFFF_FFFF
        for b in bytes {
            c ^= UInt32(b)
            for _ in 0..<8 { c = c & 1 != 0 ? 0xEDB8_8320 ^ c >> 1 : c >> 1 }
        }
        return ~c
    }

    private static func level(ofGray g: Int) -> Int { g ^ g >> 1 ^ g >> 2 ^ g >> 3 }

    /// Everything about a code with data side `n`, `m` bits a channel and rate `r`/32.
    struct Plan {
        let n: Int, m: Int, r: Int, across: Int
        /// The cells of known colour, and the cells that carry the bits, as places in the whole square.
        let pilots: [Int], cells: [Int]
        let pilotLevels: [UInt8]
        /// Bits in all, and how many of them are the message.
        let bits: Int, message: Int
        var levels: Int { 1 << m }
        /// The most bytes it holds.
        var capacity: Int { message / 8 - 4 }

        init(n: Int, m: Int, r: Int, marker: Bool = false) {
            self.n = n; self.m = m; self.r = r
            across = n + 2 * rings
            var pilots: [Int] = [], cells: [Int] = []
            for y in 0..<n {
                for x in 0..<n where !(marker && Dense.underMark(n, x, y)) {
                    let cell = (y + rings) * across + x + rings
                    if y % pilotEvery == 0 && x % pilotEvery == 0 { pilots.append(cell) } else { cells.append(cell) }
                }
            }
            self.pilots = pilots; self.cells = cells
            bits = cells.count * 3 * m
            message = bits * r / 256 * 8
            var random = Random(seedPilot)
            let levels = 1 << m
            pilotLevels = (0..<pilots.count * 3).map { _ in UInt8(random.below(levels)) }
        }

        /// Coded bit j sits in slot `order[j]`.
        var order: [UInt32] { Dense.shuffled((0..<UInt32(bits)).map { $0 }, seed: seedPerm ^ UInt32(truncatingIfNeeded: bits)) }
        /// Coded bit j is flipped when `flips[j]` is 1.
        var flips: [UInt8] {
            var random = Random(seedScramble ^ UInt32(truncatingIfNeeded: bits))
            return (0..<bits).map { _ in UInt8(random.next() >> 31) }
        }
    }

    // MARK: The error-correcting code

    /// An LDPC code of `bits` bits, the first `message` of them the message. Message bit k is in three
    /// checks; parity bit i is in checks i and i + 1.
    struct Code {
        let bits: Int, message: Int, checks: Int
        /// The three checks of each message bit.
        let of: [UInt32]
        /// The bits each check covers: check i covers `members[start[i]..<start[i + 1]]`.
        let start: [Int], members: [Int32]

        init(bits: Int, message: Int) {
            self.bits = bits; self.message = message
            let checks = bits - message
            self.checks = checks
            let seed = seedLDPC ^ UInt32(truncatingIfNeeded: bits) ^ (UInt32(truncatingIfNeeded: message) &* 31)
            var of = Dense.shuffled((0..<message * columnWeight).map { UInt32($0 % checks) }, seed: seed)
            for k in 0..<message {
                for a in 1..<columnWeight {
                    let at = k * columnWeight + a
                    var b = 0
                    while b < a {
                        if of[at] == of[at - a + b] { of[at] = (of[at] + 1) % UInt32(checks); b = 0 } else { b += 1 }
                    }
                }
            }
            var start = [Int](repeating: 0, count: checks + 1)
            for c in of { start[Int(c) + 1] += 1 }
            for i in 0..<checks { start[i + 1] += start[i] + (i > 0 ? 2 : 1) }
            var members = [Int32](repeating: 0, count: start[checks]), fill = Array(start[0..<checks])
            for k in 0..<message {
                for a in 0..<columnWeight {
                    let check = Int(of[k * columnWeight + a])
                    members[fill[check]] = Int32(k); fill[check] += 1
                }
            }
            for i in 0..<checks {
                if i > 0 { members[fill[i]] = Int32(message + i - 1); fill[i] += 1 }
                members[fill[i]] = Int32(message + i); fill[i] += 1
            }
            self.of = of; self.start = start; self.members = members
        }

        /// Fills in the parity of a word whose first `message` bits are set. For tests.
        func encoded(_ word: [UInt8]) -> [UInt8] {
            var word = word, sums = [UInt8](repeating: 0, count: checks)
            for k in 0..<message where word[k] != 0 {
                for a in 0..<columnWeight { sums[Int(of[k * columnWeight + a])] ^= 1 }
            }
            var run: UInt8 = 0
            for i in 0..<checks { run ^= sums[i]; word[message + i] = run }
            return word
        }

        /// Layered sum-product decoding. `sure[j]` above zero means bit j is probably 0. `ok` is true when
        /// every check came to hold, and `failing` is how many did not.
        ///
        /// Each check tells each of its bits what the others add up to, and how surely. Working that
        /// out exactly takes a function of each bit, `phi`, which is looked up in a table. The decoder
        /// this replaced took the least sure of the other bits at four fifths of its word instead,
        /// which is quicker and nearly as good when most bits are clear. A phone's picture is not like
        /// that: its red and blue bits are little better than a coin toss, and there the short cut
        /// needed the picture to carry far more than the code's rate asks for.
        ///
        /// The count of checks that fail falls fast when the decoder is getting there, and creeps when
        /// it is working through a hard word. When 20 rounds have not taken a thousandth off it, the
        /// decoder is going nowhere and stops: a picture that cannot be read should say so quickly.
        func decoded(_ sure: [Float], rounds: Int = 100) -> (bits: [UInt8], ok: Bool, failing: Int) {
            var post = sure, messages = [Float](repeating: 0, count: members.count)
            var failed = [Double](repeating: 0, count: max(1, rounds))
            var ok = false, left = checks
            let table = Dense.phi, last = table.count - 1, steps = Double(Dense.phiSteps)
            post.withUnsafeMutableBufferPointer { post in
                messages.withUnsafeMutableBufferPointer { messages in
                    start.withUnsafeBufferPointer { start in
                        members.withUnsafeBufferPointer { members in
                            table.withUnsafeBufferPointer { phi in
                                var round = 0
                                while round < rounds && !ok && !(round > 20 && failed[round - 1] > 0.999 * failed[round - 21]) {
                                    for i in 0..<checks {
                                        // phi of each bit as it stands without this check's last word, and their sum.
                                        var total = 0.0, sign = false
                                        for e in start[i]..<start[i + 1] {
                                            let bit = Int(members[e]), q = post[bit] - messages[e]
                                            post[bit] = q
                                            if q < 0 { sign.toggle() }
                                            let place = Int(Double(abs(q)) * steps)
                                            let part: Float = phi[min(last, place)]
                                            messages[e] = part
                                            total += Double(part)
                                        }
                                        // To each bit: phi of the sum over the others, which is how sure they are together.
                                        for e in start[i]..<start[i + 1] {
                                            let bit = Int(members[e]), q = post[bit]
                                            let others: Double = total - Double(messages[e])
                                            var size: Float
                                            if others * steps >= 1 {
                                                size = phi[min(last, Int(others * steps))]
                                            } else {
                                                // Below the table's first step, phi(x) is -log(x / 2) to a hair.
                                                let small: Double = max(others, 1e-13)
                                                let exact: Double = -log(small / 2)
                                                size = Float(min(30, exact))
                                            }
                                            let message: Float = (q < 0) != sign ? -size : size
                                            messages[e] = message; post[bit] = q + message
                                        }
                                    }
                                    var failing = 0
                                    for i in 0..<checks {
                                        var odd = false
                                        for e in start[i]..<start[i + 1] where post[Int(members[e])] < 0 { odd.toggle() }
                                        if odd { failing += 1 }
                                    }
                                    ok = failing == 0
                                    left = failing
                                    failed[round] = Double(failing)
                                    round += 1
                                }
                            }
                        }
                    }
                }
            }
            return (post.map { $0 < 0 ? 1 : 0 }, ok, left)
        }
    }

    // MARK: Small sums

    /// Solves A x = b by elimination, for an `n` x `n` A (row by row) and a b of `columns` columns.
    static func solve(_ matrix: [Double], _ right: [Double], _ n: Int, columns: Int = 1) -> [Double] {
        var matrix = matrix, right = right
        matrix.withUnsafeMutableBufferPointer { A in
            right.withUnsafeMutableBufferPointer { b in
                for i in 0..<n {
                    var best = i
                    for j in i + 1..<max(n, i + 1) where abs(A[j * n + i]) > abs(A[best * n + i]) { best = j }
                    if best != i {
                        for k in 0..<n { let t = A[i * n + k]; A[i * n + k] = A[best * n + k]; A[best * n + k] = t }
                        for k in 0..<columns { let t = b[i * columns + k]; b[i * columns + k] = b[best * columns + k]; b[best * columns + k] = t }
                    }
                    let d = A[i * n + i] == 0 ? 1e-12 : A[i * n + i]
                    for j in i + 1..<max(n, i + 1) {
                        let f = A[j * n + i] / d
                        if f == 0 { continue }
                        for k in i..<n { A[j * n + k] -= f * A[i * n + k] }
                        for k in 0..<columns { b[j * columns + k] -= f * b[i * columns + k] }
                    }
                }
                for i in stride(from: n - 1, through: 0, by: -1) {
                    for k in 0..<columns {
                        var s = b[i * columns + k]
                        for j in i + 1..<max(n, i + 1) { s -= A[i * n + j] * b[j * columns + k] }
                        b[i * columns + k] = s / (A[i * n + i] == 0 ? 1e-12 : A[i * n + i])
                    }
                }
            }
        }
        return right
    }

    private typealias Point = (x: Double, y: Double)

    /// The eight numbers that take the unit square's corners to four points, clockwise from the top left.
    private static func homography(_ points: [Point]) -> [Double] {
        var A = [Double](repeating: 0, count: 64), b = [Double](repeating: 0, count: 8)
        let from: [Point] = [(0, 0), (1, 0), (1, 1), (0, 1)]
        for i in 0..<4 {
            let (u, v) = from[i], (x, y) = points[i]
            let first = [u, v, 1, 0, 0, 0, -u * x, -v * x], second = [0, 0, 0, u, v, 1, -u * y, -v * y]
            for k in 0..<8 { A[i * 16 + k] = first[k]; A[i * 16 + 8 + k] = second[k] }
            b[i * 2] = x; b[i * 2 + 1] = y
        }
        return solve(A, b, 8)
    }

    // MARK: Finding the code in a picture

    private struct Picture {
        let pixels: [UInt8], w: Int, h: Int, step: Int

        /// The light at a place between pixels, as red, green and blue (0 to 255).
        func light(_ x: Double, _ y: Double) -> (Double, Double, Double) { tone(x, y, Dense.light) }

        /// The picture's own numbers at a place between pixels (0 to 255). They are not light: a number
        /// half way up is about a fifth of the light.
        func numbers(_ x: Double, _ y: Double) -> (Double, Double, Double) { tone(x, y, Dense.plain) }

        private func tone(_ x: Double, _ y: Double, _ table: [Double]) -> (Double, Double, Double) {
            let px = min(Double(w) - 1.001, max(0, x)), py = min(Double(h) - 1.001, max(0, y))
            let xi = Int(px), yi = Int(py), fx = px - Double(xi), fy = py - Double(yi), i = (yi * w + xi) * step, down = w * step
            return pixels.withUnsafeBufferPointer { p in
                table.withUnsafeBufferPointer { light in
                    func channel(_ c: Int) -> Double {
                        (light[Int(p[i + c])] * (1 - fx) + light[Int(p[i + step + c])] * fx) * (1 - fy)
                            + (light[Int(p[i + down + c])] * (1 - fx) + light[Int(p[i + down + step + c])] * fx) * fy
                    }
                    return (channel(0), channel(1), channel(2))
                }
            }
        }
    }

    /// The four corners of the frame's outer edge, clockwise, to a fraction of a pixel. `rank` picks
    /// which dark shape to take as the frame: 0 is the one with the biggest box round it.
    private static func locate(_ picture: Picture, _ shapes: Shapes, rank: Int) -> [Point]? {
        let w = picture.w, h = picture.h, count = w * h
        guard rank < shapes.blobs.count else { return nil }
        let best = shapes.blobs[rank]
        return shapes.label.withUnsafeBufferPointer { label in
            shapes.grey.withUnsafeBufferPointer { grey in
                corners(of: best, label: label, grey: grey, w: w, h: h, count: count)
            }
        }
    }

    /// The dark shapes in a picture, the one with the biggest box round it first.
    private struct Shapes {
        /// For each pixel, the shape it belongs to, or 0.
        var label: [Int32]
        /// For each pixel, how much light it shows (0 to 255).
        var grey: [Float]
        var blobs: [Blob]
    }

    private struct Blob {
        var id: Int32, area: Int, count: Int
        /// The box round it, in pixels.
        var x: Int, y: Int, width: Int, height: Int
    }

    private static func shapes(_ picture: Picture, share: Double) -> Shapes {
        let w = picture.w, h = picture.h, step = picture.step, count = w * h
        var top = [UInt8](repeating: 0, count: count), grey = [Float](repeating: 0, count: count), histogram = [Int](repeating: 0, count: 256)
        picture.pixels.withUnsafeBufferPointer { p in
            light.withUnsafeBufferPointer { light in
                for i in 0..<count {
                    let r = p[i * step], g = p[i * step + 1], b = p[i * step + 2]
                    top[i] = max(r, g, b); histogram[Int(top[i])] += 1
                    grey[i] = Float((light[Int(r)] + light[Int(g)] + light[Int(b)]) / 3)
                }
            }
        }
        var bright = 255, seen = 0
        while bright > 0 {
            seen += histogram[bright]
            if Double(seen) >= Double(count) * 0.1 { break }
            bright -= 1
        }
        var dark = 0
        while dark < 255 && light[dark] < share * light[bright] { dark += 1 }
        var label = [Int32](repeating: 0, count: count), stack = [Int32](repeating: 0, count: count)
        var blobs: [Blob] = []
        var id: Int32 = 0
        top.withUnsafeBufferPointer { top in
            label.withUnsafeMutableBufferPointer { label in
                stack.withUnsafeMutableBufferPointer { stack in
                    for s in 0..<count where label[s] == 0 && Int(top[s]) < dark {
                        id += 1
                        var sp = 0, x0 = w, x1 = 0, y0 = h, y1 = 0, size = 0
                        stack[sp] = Int32(s); sp += 1; label[s] = id
                        while sp > 0 {
                            sp -= 1
                            let at = Int(stack[sp]), x = at % w, y = at / w
                            size += 1
                            if x < x0 { x0 = x }; if x > x1 { x1 = x }; if y < y0 { y0 = y }; if y > y1 { y1 = y }
                            if x > 0 && label[at - 1] == 0 && Int(top[at - 1]) < dark { label[at - 1] = id; stack[sp] = Int32(at - 1); sp += 1 }
                            if x < w - 1 && label[at + 1] == 0 && Int(top[at + 1]) < dark { label[at + 1] = id; stack[sp] = Int32(at + 1); sp += 1 }
                            if y > 0 && label[at - w] == 0 && Int(top[at - w]) < dark { label[at - w] = id; stack[sp] = Int32(at - w); sp += 1 }
                            if y < h - 1 && label[at + w] == 0 && Int(top[at + w]) < dark { label[at + w] = id; stack[sp] = Int32(at + w); sp += 1 }
                        }
                        let area = (x1 - x0) * (y1 - y0)
                        if area >= 400 { blobs.append(Blob(id: id, area: area, count: size, x: x0, y: y0, width: x1 - x0, height: y1 - y0)) }
                    }
                }
            }
        }
        blobs.sort { $0.area != $1.area ? $0.area > $1.area : $0.id < $1.id }
        return Shapes(label: label, grey: grey, blobs: blobs)
    }

    private static func corners(of best: Blob, label: UnsafeBufferPointer<Int32>, grey: UnsafeBufferPointer<Float>, w: Int, h: Int, count: Int) -> [Point]? {
        // Its corners: the point furthest from its middle, the point furthest from that, and the
        // furthest either side of the line between them.
        // Only the box round the shape needs looking through, a row at a time.
        var cx = 0.0, cy = 0.0
        for y in best.y...best.y + best.height {
            for x in best.x...best.x + best.width where label[y * w + x] == best.id { cx += Double(x); cy += Double(y) }
        }
        cx /= Double(best.count); cy /= Double(best.count)
        func furthest(_ score: (Double, Double) -> Double) -> Point {
            var most = -Double.infinity, at = (best.x, best.y)
            for y in best.y...best.y + best.height {
                for x in best.x...best.x + best.width where label[y * w + x] == best.id {
                    let s = score(Double(x), Double(y))
                    if s > most { most = s; at = (x, y) }
                }
            }
            return (Double(at.0), Double(at.1))
        }
        let a = furthest { x, y in (x - cx) * (x - cx) + (y - cy) * (y - cy) }
        let c = furthest { x, y in (x - a.x) * (x - a.x) + (y - a.y) * (y - a.y) }
        let side: (Double, Double) -> Double = { x, y in (c.x - a.x) * (y - a.y) - (c.y - a.y) * (x - a.x) }
        let b = furthest(side), d = furthest { x, y in -side(x, y) }
        let mx = (a.x + b.x + c.x + d.x) / 4, my = (a.y + b.y + c.y + d.y) / 4
        var rough = [a, b, c, d].sorted { atan2($0.y - my, $0.x - mx) < atan2($1.y - my, $1.x - mx) }

        // Sharpen each side: find where the picture goes from white to black along many short lines
        // across it, and fit a straight line through those places. The edge is half way up in light:
        // in the picture's numbers that point is well to the dark side of a soft edge, the frame came
        // out too small, and every cell near the rim was read a little off its place.
        func greyAt(_ x: Double, _ y: Double) -> Double {
            if x < 0 || y < 0 || x >= Double(w - 1) || y >= Double(h - 1) { return 255 }
            let xi = Int(x), yi = Int(y), fx = x - Double(xi), fy = y - Double(yi), i = yi * w + xi
            return (Double(grey[i]) * (1 - fx) + Double(grey[i + 1]) * fx) * (1 - fy) + (Double(grey[i + w]) * (1 - fx) + Double(grey[i + w + 1]) * fx) * fy
        }
        for pass in 0..<2 {
            var lines: [(x: Double, y: Double, ux: Double, uy: Double)] = []
            for k in 0..<4 {
                let P = rough[k], Q = rough[(k + 1) % 4], length = hypot(Q.x - P.x, Q.y - P.y)
                guard length > 0 else { return nil }
                let dx = (Q.x - P.x) / length, dy = (Q.y - P.y) / length, nx = dy, ny = -dx
                let reach = pass > 0 ? max(3, length * 0.008) : max(5, length * 0.015)
                var points: [Point] = []
                var t = length * 0.05
                while t < length * 0.95 {
                    let px = P.x + dx * t, py = P.y + dy * t
                    var low = 255.0, high = 0.0, values: [Double] = []
                    var s = -reach
                    while s <= reach {
                        let v = greyAt(px + nx * s, py + ny * s)
                        values.append(v); low = min(low, v); high = max(high, v)
                        s += 0.5
                    }
                    t += 2
                    if high - low < 25 { continue }
                    let mid = (low + high) / 2
                    var i = values.count - 1
                    while i > 0 {
                        if values[i] >= mid && values[i - 1] < mid {
                            let s = -reach + (Double(i) - (values[i] - mid) / (values[i] - values[i - 1])) * 0.5
                            points.append((px + nx * s, py + ny * s))
                            break
                        }
                        i -= 1
                    }
                }
                if points.count < 8 { return nil }
                // A line through the points, three times, dropping the ones that sit off it.
                var keep = points, line = (x: 0.0, y: 0.0, ux: 1.0, uy: 0.0)
                for _ in 0..<3 {
                    var sx = 0.0, sy = 0.0
                    for p in keep { sx += p.x; sy += p.y }
                    sx /= Double(keep.count); sy /= Double(keep.count)
                    var xx = 0.0, xy = 0.0, yy = 0.0
                    for p in keep { xx += (p.x - sx) * (p.x - sx); xy += (p.x - sx) * (p.y - sy); yy += (p.y - sy) * (p.y - sy) }
                    let angle = atan2(2 * xy, xx - yy) / 2, ux = cos(angle), uy = sin(angle)
                    line = (sx, sy, ux, uy)
                    let off = keep.map { abs(($0.x - sx) * uy - ($0.y - sy) * ux) }
                    let limit = max(0.3, 2.5 * off.sorted()[off.count >> 1])
                    keep = zip(keep, off).filter { $0.1 <= limit }.map(\.0)
                    if keep.count < 8 { return nil }
                }
                lines.append(line)
            }
            rough = (0..<4).map { k in   // where side k-1 meets side k
                let l = lines[k], m = lines[(k + 3) % 4], det = l.ux * m.uy - l.uy * m.ux
                let t = ((m.x - l.x) * m.uy - (m.y - l.y) * m.ux) / det
                return (l.x + l.ux * t, l.y + l.uy * t)
            }
            if rough.contains(where: { !$0.x.isFinite || !$0.y.isFinite }) { return nil }
        }
        return rough
    }

    /// The cells of ring `k` of a code `across` cells wide, clockwise from its top left corner.
    private static func ring(_ across: Int, _ k: Int) -> [Int] {
        let a = k, b = across - 1 - k
        var out: [Int] = []
        for x in a..<b { out.append(a * across + x) }
        for y in a..<b { out.append(y * across + b) }
        for x in stride(from: b, to: a, by: -1) { out.append(b * across + x) }
        for y in stride(from: b, to: a, by: -1) { out.append(y * across + a) }
        return out
    }

    /// How many cells across the code is: the count whose timing ring shows the strongest beat.
    private static func cellsAcross(_ picture: Picture, _ corners: [Point]) -> Int {
        let H = homography(corners)
        func grey(_ u: Double, _ v: Double) -> Double {
            let d = H[6] * u + H[7] * v + 1
            let (r, g, b) = picture.light((H[0] * u + H[1] * v + H[2]) / d, (H[3] * u + H[4] * v + H[5]) / d)
            return r + g + b
        }
        let size = hypot(corners[1].x - corners[0].x, corners[1].y - corners[0].y)
        var best = 0, most = 0.0
        let limit = min(520, Int(size / 1.2))
        guard limit >= 24 else { return 0 }
        for across in 24...limit {
            var sum = 0.0
            let cells = ring(across, 2)
            for cell in cells {
                let x = cell % across, y = cell / across
                sum += ((x + y) % 2 != 0 ? 1 : -1) * grey((Double(x) + 0.5) / Double(across), (Double(y) + 0.5) / Double(across))
            }
            let score = abs(sum) / Double(cells.count).squareRoot()
            if score > most { most = score; best = across }
        }
        return best
    }

    /// The light of the picture at each cell: the mean of 4 x 4 places spread over the cell, and of up
    /// to 6 x 6 over a big one. It is light that is averaged, because light is what a lens's blur
    /// averaged. With `numbers`, it is the picture's numbers that are averaged instead, for undoing
    /// what a phone did to them after the lens (see `Way`).
    private static func sample(_ picture: Picture, _ corners: [Point], _ across: Int, numbers: Bool = false) -> [Float] {
        let H = homography(corners), cell = hypot(corners[1].x - corners[0].x, corners[1].y - corners[0].y) / Double(across)
        let sub = min(6, max(4, Int((cell / 1.5).rounded(.up))))
        var out = [Float](repeating: 0, count: across * across * 3)
        for y in 0..<across {
            for x in 0..<across {
                var r = 0.0, g = 0.0, b = 0.0
                for sy in 0..<sub {
                    for sx in 0..<sub {
                        let u = (Double(x) + 0.5 + (Double(sx) + 0.5) / Double(sub) - 0.5) / Double(across)
                        let v = (Double(y) + 0.5 + (Double(sy) + 0.5) / Double(sub) - 0.5) / Double(across)
                        let d = H[6] * u + H[7] * v + 1
                        let px = (H[0] * u + H[1] * v + H[2]) / d, py = (H[3] * u + H[4] * v + H[5]) / d
                        let c = numbers ? picture.numbers(px, py) : picture.light(px, py)
                        r += c.0; g += c.1; b += c.2
                    }
                }
                let o = (y * across + x) * 3, k = 1 / Double(sub * sub)
                out[o] = Float(r * k); out[o + 1] = Float(g * k); out[o + 2] = Float(b * k)
            }
        }
        return out
    }

    // MARK: Reading

    struct Header: Equatable {
        /// Quarter turns the picture is round.
        var turn: Int
        /// Bits a channel, the rate in 32nds, and the bytes carried.
        var m: Int, r: Int, length: Int
        /// True when the middle of the code is a marker and not data.
        var marker = false
        /// True when the strengths are spaced by the light they give, not evenly as numbers.
        var byLight = false
    }

    /// Where cell `cell` is in the samples when the picture is `turn` quarter turns round.
    private static func turned(_ cell: Int, _ across: Int, _ turn: Int) -> Int {
        var x = cell % across, y = cell / across
        for _ in 0..<turn { let t = x; x = across - 1 - y; y = t }
        return y * across + x
    }

    /// The header ring, trying the four ways up.
    private static func header(_ samples: [Float], _ across: Int) -> Header? {
        let path = ring(across, 3)
        for turn in 0..<4 {
            var sums = [Double](repeating: 0, count: headerBits)
            var i = 0
            while i + 1 < path.count {
                let a = turned(path[i], across, turn) * 3, b = turned(path[i + 1], across, turn) * 3
                sums[(i >> 1) % headerBits] += Double(samples[a] + samples[a + 1] + samples[a + 2] - samples[b] - samples[b + 1] - samples[b + 2])
                i += 2
            }
            var bytes = [UInt8](repeating: 0, count: 6)
            for (i, sum) in sums.enumerated() where sum > 0 { bytes[i >> 3] |= 128 >> UInt8(i & 7) }
            guard crc16(bytes[0..<4]) == UInt16(bytes[4]) << 8 | UInt16(bytes[5]) else { continue }
            let m = Int(bytes[0] >> 4), r = Int(bytes[0] & 15) << 1 | Int(bytes[1] >> 7)
            let length = Int(bytes[1] & 15) << 16 | Int(bytes[2]) << 8 | Int(bytes[3])
            if m < 1 || m > 4 || r < 1 || bytes[1] & 0x10 != 0 { continue }
            return Header(turn: turn, m: m, r: r, length: length, marker: bytes[1] & 0x40 != 0, byLight: bytes[1] & 0x20 != 0)
        }
        return nil
    }

    /// False when a picture that carries so little can't be read at rate `r` of 32, so the long sums
    /// are not worth doing. `r` of every 32 bits are the message, so the picture has to carry at least
    /// that share of each bit, and `over` hundredths more. No pretend photo has read with less than 4
    /// more, and the big codes need about 8. The figure comes from the same cells the fit was made
    /// on, which flatters it, so this errs towards trying. With 12 more (`atOnce`), the pretend photos
    /// read at the first try, quickly.
    static func couldRead(carries: Int, r: Int, over: Int = 4) -> Bool {
        carries * 32 >= r * 100 + over * 32
    }
    static let atOnce = 12

    /// True when a code this many cells across, at this many pixels a cell, takes up most of a picture
    /// whose longer side is `side` pixels.
    static func fillsPicture(across: Int, pixels: Int, side: Int) -> Bool {
        Double(across * pixels) > 0.5 * Double(side)
    }

    /// The bytes, from the light of every cell the right way up, or from the picture's numbers there
    /// when `numbers` says that is what `S` holds. Nil when they can't be read without doubt.
    /// `scatter` and `carries` are what `Miss` describes, measured before any mending. With no
    /// `passes` they are all that is worked out: a quick way to see which way of measuring promises more.
    ///
    /// A try that does not come out is followed by another, trained on every cell with the first
    /// try's best guess at each. After the second, only a near miss gets a third: when over 4 in 100
    /// of the checks still fail, the picture does not carry enough. After that only a nearer miss
    /// gets another, with no more than 1 in 100 failing: on pretend photos a big code that three
    /// tries had not read was hardly ever read by more, and a small one with a few stubborn bits
    /// left often was. `passes` is the most there are.
    static func decode(_ S: [Float], _ across: Int, _ head: Header, numbers: Bool = false, taps: Int = 5, passes: Int = 6) -> (data: Data?, scatter: [Int], carries: Int) {
        let n = across - 2 * rings
        guard n >= 8, S.count == across * across * 3, !head.marker || n >= markMinimum else { return (nil, [], 0) }
        let plan = Plan(n: n, m: head.m, r: head.r, marker: head.marker), levels = plan.levels, m = plan.m, N = plan.bits, K = plan.message
        guard head.length <= plan.capacity, K > 0, N > K else { return (nil, [], 0) }
        var scatter: [Int] = [], carries = 0

        // 1. Even out the light. The data is as good as random, so near any spot its mean and its spread
        //    tell the black level and the gain there. Both are fitted as smooth surfaces, per colour.
        var Z = [Double](repeating: 0, count: S.count)
        func basis(_ x: Int, _ y: Int) -> [Double] {
            let u = Double(x) / Double(across) * 2 - 1, v = Double(y) / Double(across) * 2 - 1
            return [1, u, v, u * u, u * v, v * v]
        }
        for c in 0..<3 {
            func fit(_ value: (Int, Int) -> Double) -> [Double] {
                var A = [Double](repeating: 0, count: 36), b = [Double](repeating: 0, count: 6)
                for y in rings..<across - rings {
                    // The marker is black and white, not data: it would skew the fit.
                    for x in rings..<across - rings where !(head.marker && underMark(n, x - rings, y - rings)) {
                        let f = basis(x, y), v = value(x, y)
                        for i in 0..<6 { b[i] += f[i] * v; for j in 0..<6 { A[i * 6 + j] += f[i] * f[j] } }
                    }
                }
                return solve(A, b, 6)
            }
            func surface(_ k: [Double], _ x: Int, _ y: Int) -> Double {
                let f = basis(x, y)
                var s = 0.0
                for i in 0..<6 { s += k[i] * f[i] }
                return s
            }
            let mean = fit { x, y in Double(S[(y * across + x) * 3 + c]) }
            let spread = fit { x, y in
                let d = Double(S[(y * across + x) * 3 + c]) - surface(mean, x, y)
                return d * d
            }
            for y in 0..<across {
                for x in 0..<across {
                    let at = (y * across + x) * 3 + c
                    Z[at] = Double(Float((Double(S[at]) - surface(mean, x, y)) / max(surface(spread, x, y), 1e-6).squareRoot()))
                }
            }
        }

        // 2. The equaliser. The light a cell was sent as is taken to be a weighted sum of the light seen
        //    in the taps x taps cells round it, in all three colours, plus a constant. The weights are
        //    whatever fits the known cells best. That undoes blur and colour mixing in one go. A lens's
        //    blur adds light to light, and a phone's smoothing of colour adds number to number, so the
        //    cells and what they are fitted to are both light or both numbers.
        let half = taps >> 1, P = taps * taps * 3 + 1
        var offsets: [Int] = []
        for dy in -half...half { for dx in -half...half { offsets.append((dy * across + dx) * 3) } }
        var row = [Double](repeating: 0, count: P)
        let targets = shades(m: m, byLight: head.byLight).map { (numbers ? Double($0) : light[$0]) / 255 - 0.5 }
        func target(_ level: Int) -> Double { targets[level] }
        func features(_ cell: Int) {
            var k = 0
            Z.withUnsafeBufferPointer { Z in
                row.withUnsafeMutableBufferPointer { row in
                    for o in offsets {
                        let at = cell * 3 + o
                        row[k] = Z[at]; row[k + 1] = Z[at + 1]; row[k + 2] = Z[at + 2]
                        k += 3
                    }
                    row[k] = 1
                }
            }
        }
        let order = plan.order, flips = plan.flips, code = Code(bits: N, message: K), known = (head.length + 4) * 8
        var trainCells = plan.pilots, trainLevels = plan.pilotLevels

        for pass in 0..<max(1, passes) {
            var A = [Double](repeating: 0, count: P * P), B = [Double](repeating: 0, count: P * 3)
            for (i, cell) in trainCells.enumerated() {
                features(cell)
                let targets = [target(Int(trainLevels[i * 3])), target(Int(trainLevels[i * 3 + 1])), target(Int(trainLevels[i * 3 + 2]))]
                A.withUnsafeMutableBufferPointer { A in
                    B.withUnsafeMutableBufferPointer { B in
                        row.withUnsafeBufferPointer { row in
                            for a in 0..<P {
                                let v = row[a]
                                if v == 0 { continue }
                                for b in a..<P { A[a * P + b] += v * row[b] }
                                for c in 0..<3 { B[a * 3 + c] += v * targets[c] }
                            }
                        }
                    }
                }
            }
            for a in 0..<P {
                for b in 0..<a { A[a * P + b] = A[b * P + a] }
                A[a * P + a] += 1e-6 * Double(trainCells.count)
            }
            let W = solve(A, B, P, columns: 3)
            func sent(_ cell: Int) -> (Double, Double, Double) {
                features(cell)
                var s0 = 0.0, s1 = 0.0, s2 = 0.0
                W.withUnsafeBufferPointer { W in
                    row.withUnsafeBufferPointer { row in
                        for a in 0..<P { let v = row[a]; s0 += v * W[a * 3]; s1 += v * W[a * 3 + 1]; s2 += v * W[a * 3 + 2] }
                    }
                }
                return (Double(Float(s0)), Double(Float(s1)), Double(Float(s2)))
            }

            // 3. Where each level really lands, and how much the cells scatter round it.
            var sum = [Double](repeating: 0, count: 3 * levels), squares = sum, counts = sum
            for (i, cell) in trainCells.enumerated() {
                let e = sent(cell), values = [e.0, e.1, e.2]
                for c in 0..<3 {
                    let k = c * levels + Int(trainLevels[i * 3 + c])
                    sum[k] += values[c]; squares[k] += values[c] * values[c]; counts[k] += 1
                }
            }
            var centre = [Double](repeating: 0, count: 3 * levels), spread = centre, noise = [Double](repeating: 0, count: 3)
            for c in 0..<3 {
                var within = 0.0
                for l in 0..<levels {
                    let k = c * levels + l
                    centre[k] = counts[k] > 3 ? sum[k] / counts[k] : target(l)
                    spread[k] = squares[k] - 2 * centre[k] * sum[k] + counts[k] * centre[k] * centre[k]
                    within += spread[k]
                }
                // The fit flatters itself on the cells it was fitted to; this puts that back.
                let trained = Double(trainCells.count)
                let back = (1 + Double(P) / trained) / Double(max(1, trainCells.count - P - levels)) * trained
                noise[c] = max(1e-5, within / trained * back)
                // Each strength scatters by its own amount (the brightest is squeezed when the camera
                // lets in too much light), so each gets its own figure, pulled towards the shared one
                // where few cells show that strength.
                for l in 0..<levels {
                    let k = c * levels + l
                    spread[k] = max(1e-5, (spread[k] * back + 8 * noise[c]) / (counts[k] + 8))
                }
            }

            // 4. Soft decisions: for each bit, the log of how much likelier 0 is than 1.
            var like = [Double](repeating: 0, count: levels), slots = [Float](repeating: 0, count: N)
            let grays = (0..<levels).map { level(ofGray: $0) }
            /// The soft decision for bit `b` of colour `c` of a cell seen as `v`, for each of its bits.
            func soft(_ v: Double, _ c: Int, _ each: (_ b: Int, _ sure: Double) -> Void) {
                var most = -Double.infinity
                for l in 0..<levels {
                    let k = c * levels + l, d = v - centre[k]
                    like[l] = -(d * d) / (2 * spread[k]) - 0.5 * log(spread[k])
                    most = max(most, like[l])
                }
                for b in 0..<m {
                    var zero = 0.0, one = 0.0
                    for g in 0..<levels {
                        let weight = exp(like[grays[g]] - most)
                        if g >> (m - 1 - b) & 1 != 0 { one += weight } else { zero += weight }
                    }
                    each(b, max(-30, min(30, log((zero + 1e-30) / (one + 1e-30)))))
                }
            }
            if pass == 0 {
                scatter = noise.map { min(999, Int(($0.squareRoot() * Double(levels - 1) * 100).rounded())) }
                // How much of each bit the picture carries, by the cells of known colour: 1 for a bit that
                // comes out right and sure, 0 for a coin toss, less for one that is sure and wrong. The
                // scatter can't say this: once cells can't be told apart, the fit gives up and pulls them
                // all to the middle, and the scatter falls again.
                var held = 0.0
                var grayOf = [Int](repeating: 0, count: levels)
                for g in 0..<levels { grayOf[grays[g]] = g }
                for (i, cell) in plan.pilots.enumerated() {
                    let e = sent(cell), values = [e.0, e.1, e.2]
                    for c in 0..<3 {
                        let g = grayOf[Int(plan.pilotLevels[i * 3 + c])]
                        soft(values[c], c) { b, sure in
                            let one = g >> (m - 1 - b) & 1 != 0
                            let against: Double = one ? sure : -sure
                            held += 1 - log2(1 + exp(against))
                        }
                    }
                }
                let share: Double = held / Double(max(1, plan.pilots.count * 3 * m))
                carries = max(0, min(100, Int((100 * share).rounded())))
            }
            if passes == 0 { break }
            for (i, cell) in plan.cells.enumerated() {
                let e = sent(cell), values = [e.0, e.1, e.2]
                for c in 0..<3 {
                    soft(values[c], c) { b, sure in slots[(i * 3 + c) * m + b] = Float(sure) }
                }
            }
            var sure = [Float](repeating: 0, count: N)
            for j in 0..<N { sure[j] = j >= known && j < K ? 40 : flips[j] != 0 ? -slots[Int(order[j])] : slots[Int(order[j])] }
            let found = code.decoded(sure)
            if found.ok {
                var body = [UInt8](repeating: 0, count: head.length + 4)
                for i in 0..<body.count * 8 where found.bits[i] != 0 { body[i >> 3] |= 128 >> UInt8(i & 7) }
                let check = body[head.length...].reduce(UInt32(0)) { $0 << 8 | UInt32($1) }
                if crc32(body[0..<head.length]) == check { return (Data(body[0..<head.length]), scatter, carries) }
            }
            let near: Int = pass == 1 ? 25 : 100
            if pass + 1 == passes || (pass > 0 && found.failing * near > code.checks) { break }
            // Not yet. Train again on every cell, using this attempt's best guess at each: far more
            // cells to learn from, and most guesses are right even when the whole did not decode.
            var guess = [UInt8](repeating: 0, count: N)
            for j in 0..<N { guess[Int(order[j])] = found.bits[j] ^ flips[j] }
            var allLevels = plan.pilotLevels + [UInt8](repeating: 0, count: plan.cells.count * 3)
            for i in 0..<plan.cells.count {
                for c in 0..<3 {
                    var g = 0
                    for b in 0..<m { g = g << 1 | Int(guess[(i * 3 + c) * m + b]) }
                    allLevels[(plan.pilots.count + i) * 3 + c] = UInt8(level(ofGray: g))
                }
            }
            trainCells = plan.pilots + plan.cells; trainLevels = allLevels
        }
        return (nil, scatter, carries)
    }
}
