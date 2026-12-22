import Foundation

/// A dense code: an experiment in how much one still picture can carry from a screen to the camera.
/// It is not made of QR codes. It is a square of colour cells, each of red, green and blue at 2, 4 or 8
/// strengths, inside a black frame. One cell in sixteen is a known colour, and from those the reader
/// learns what the camera did to the colours and the sharpness and undoes it. Every bit is then handed,
/// with how sure the reader is of it, to an error-correcting code (LDPC), and a CRC-32 refuses anything
/// that still came out wrong.
///
/// `tools/dense.js` makes them and has the format written out at the top. This file is that reader in
/// Swift, step for step, so change both together. Nothing here touches the camera: it is arithmetic on
/// the bytes of a picture.
nonisolated enum Dense {
    /// Why a picture gave no bytes, with what was measured on the way, for the code the card shows.
    struct Miss: Error, Equatable {
        enum Stage: Int {
            /// Nothing in the picture looked like the black frame.
            case noCode = 1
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
        /// as a percentage of the gap between two neighbouring strengths. Under 20 reads easily.
        var scatter: [Int] = []

        static let noCode = Miss(stage: .noCode)

        /// A short code to read out, such as `D3-117-6-120-12-15-30`: the stage, cells across, pixels
        /// a cell, bits a channel and rate run together, then the three scatters.
        var code: String {
            var parts = ["D\(stage.rawValue)"]
            if across > 0 { parts += ["\(across)", "\(pixels)"] }
            if m > 0 { parts.append("\(m)\(r < 10 ? "0" : "")\(r)") }
            return (parts + scatter.map(String.init)).joined(separator: "-")
        }

        /// True when this one says more about the picture than `other` does.
        func tellsMore(than other: Miss) -> Bool {
            if stage != other.stage { return stage.rawValue > other.stage.rawValue }
            return scatter.reduce(0, +) < other.scatter.reduce(0, +)
        }
    }

    private static let rings = 4, pilotEvery = 4, headerBits = 48, columnWeight = 3
    /// A dense code can carry a very small QR code in its middle, for the live camera to notice it by:
    /// a white square this many cells a side. Only a data square this big or bigger can carry one.
    private static let mark = 27, markMinimum = 60
    private static let markStart = "miniapp:*"

    /// True for the text of the small QR code in the middle of a dense code. The dense code round it
    /// is what holds the nano app; this only says that one is there, and which.
    static func isMarker(_ text: String) -> Bool {
        text.trimmingCharacters(in: .whitespacesAndNewlines).lowercased().hasPrefix(markStart)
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
    /// How dark counts as dark, as a share of the brightest part. Glare on a screen turns its black grey, and
    /// the frame then breaks up at the first of these, so the higher ones are tried if nothing read.
    private static let cuts = [0.4, 0.55, 0.7]

    /// The bytes a dense code in a picture holds. `pixels` is `width` x `height` pixels of `step` bytes
    /// each, red, green and blue first.
    static func read(_ pixels: [UInt8], width: Int, height: Int, step: Int = 3) throws(Miss) -> Data {
        guard width > 8, height > 8, step >= 3, pixels.count >= width * height * step else { throw .noCode }
        let picture = Picture(pixels: pixels, w: width, h: height, step: step)
        var miss = Miss.noCode
        for cut in cuts {
            let shapes = shapes(picture, cut: cut)
            for rank in 0..<min(candidates, shapes.blobs.count) {
                guard let corners = locate(picture, shapes, rank: rank) else { continue }
                let across = cellsAcross(picture, corners)
                let side = hypot(corners[1].x - corners[0].x, corners[1].y - corners[0].y)
                // The first frame found is the likeliest, so it is the one a miss reports.
                if miss.stage == .noCode {
                    miss = Miss(stage: .noHeader, across: across, pixels: across > 0 ? Int((side / Double(across)).rounded()) : 0)
                }
                guard across > 2 * rings else { continue }
                let raw = sample(picture, corners, across)
                guard let head = header(raw, across) else { continue }
                miss = Miss(stage: .unreadable, across: across, pixels: Int((side / Double(across)).rounded()), m: head.m, r: head.r)
                let found = read(picture, corners, across, head, flat: raw)
                if let data = found.data { return data }
                miss.scatter = found.scatter
                throw miss
            }
        }
        throw miss
    }

    /// The bytes of a code whose corners and header are known. `flat` is the colour of every cell, taking
    /// the picture to be flat.
    ///
    /// The known cells say whether the picture is clearer taken as flat or as bent (see `bending`), and then
    /// whether it is clearer as pixel values or as light. Both of those are decoded if need be, the clearer
    /// first; the CRC-32 has the last word.
    private static func read(_ picture: Picture, _ corners: [Point], _ across: Int, _ head: Header, flat: [Float]) -> (data: Data?, scatter: [Int]) {
        func upright(_ raw: [Float]) -> [Float] {
            var out = [Float](repeating: 0, count: raw.count)
            for cell in 0..<across * across {
                let from = turned(cell, across, head.turn) * 3
                out[cell * 3] = raw[from]; out[cell * 3 + 1] = raw[from + 1]; out[cell * 3 + 2] = raw[from + 2]
            }
            return out
        }
        var bend = bending(picture, corners, across, head)
        var plain = upright(flat), doubt = decode(plain, across, head, measure: true).doubt
        if let bent = bend {
            let samples = upright(sample(picture, corners, across, bend: bent)), other = decode(samples, across, head, measure: true).doubt
            if other < doubt { plain = samples; doubt = other } else { bend = nil }
        }
        let lit = upright(sample(picture, corners, across, bend: bend, light: true))
        let litFirst = decode(lit, across, head, light: true, measure: true).doubt < doubt
        var scatter: [Int] = []
        for light in [litFirst, !litFirst] {
            let found = decode(light ? lit : plain, across, head, light: light)
            if let data = found.data { return (data, found.scatter) }
            // The scatter is a share of the gap between strengths, which only pixel values have evenly spaced.
            if !light { scatter = found.scatter }
        }
        return (nil, scatter)
    }

    /// A place in a picture, in pixels from its top left corner.
    struct Box: Equatable {
        var x: Double, y: Double, width: Double, height: Double
        var longer: Double { max(width, height) }
    }

    /// Pixels, `step` bytes each, of which the first three are red, green and blue.
    typealias Pixels = (bytes: [UInt8], width: Int, height: Int)

    /// Where the dark shapes that might be dense codes are in a picture, the ones shaped like a code
    /// first. A small copy of a photograph is enough to find them in.
    static func frames(_ pixels: [UInt8], width: Int, height: Int, step: Int = 3) -> [Box] {
        guard width > 8, height > 8, step >= 3, pixels.count >= width * height * step else { return [] }
        let picture = Picture(pixels: pixels, w: width, h: height, step: step)
        // A code is about square and whole. The dark edge of a laptop's screen, or a dark table, is
        // often the biggest shape in a photograph, and is neither.
        func likely(_ b: Blob) -> Bool {
            let shape = Double(b.width) / Double(max(1, b.height))
            return shape > 0.75 && shape < 1.34 && b.x > 0 && b.y > 0 && b.x + b.width < width - 1 && b.y + b.height < height - 1
        }
        // Of the likely ones the smallest goes first: a code sits inside a screen, never round one.
        var boxes: [Box] = []
        for cut in cuts {
            let blobs = shapes(picture, cut: cut).blobs.prefix(candidates)
            for b in blobs.filter(likely).reversed() + blobs.filter({ !likely($0) }) {
                let box = Box(x: Double(b.x), y: Double(b.y), width: Double(b.width), height: Double(b.height))
                // The same shape turns up at every cut, a pixel or two bigger each time.
                let near = 0.05 * box.longer
                if !boxes.contains(where: { abs($0.x - box.x) <= near && abs($0.y - box.y) <= near && abs($0.width - box.width) <= near && abs($0.height - box.height) <= near }) {
                    boxes.append(box)
                }
            }
        }
        return boxes
    }

    /// Reads the dense code in a photograph `width` by `height` pixels, a part at a time. `cut` gives the
    /// pixels of one part of it, made smaller if need be so that the longer side is `side` pixels at most.
    ///
    /// A small copy of the whole photograph is enough to find where a code might be. Each such part is
    /// then read alone, which is quicker than reading everything and keeps every pixel the camera
    /// gave the code. A phone's still of a screen is so sharp that the screen's own dots can get in the
    /// way, so each part is read at a middling size first and at its full size if nothing read.
    static func read(width: Double, height: Double, step: Int = 3, cut: (_ part: Box, _ side: Double) -> Pixels?) throws(Miss) -> Data {
        guard width > 8, height > 8, let small = cut(Box(x: 0, y: 0, width: width, height: height), 1000) else { throw .noCode }
        // How many pixels of the photograph one pixel of the small copy stands for.
        let scale = max(width, height) / Double(max(small.width, small.height))
        let parts = frames(small.bytes, width: small.width, height: small.height, step: step).map { box in
            // Some of what is round the frame comes too, so that its edge is still an edge.
            let more = 0.15 * box.longer
            let x = max(0, (box.x - more) * scale), y = max(0, (box.y - more) * scale)
            return Box(x: x, y: y, width: min(width, (box.x + box.width + more) * scale) - x, height: min(height, (box.y + box.height + more) * scale) - y)
        }
        var miss = Miss.noCode
        for side in [1200.0, 2400.0] {
            // The second time round, only the parts that were made smaller the first time.
            for part in parts where part.width > 8 && part.height > 8 && (side == 1200 || part.longer > 1200) {
                guard let pixels = cut(part, side) else { continue }
                do {
                    return try read(pixels.bytes, width: pixels.width, height: pixels.height, step: step)
                } catch {
                    if error.tellsMore(than: miss) { miss = error }
                    // A code that fills its part, read at every pixel the camera gave it, and still
                    // not readable: no other part or size will do better.
                    let fills = Double(error.across * error.pixels) > 0.5 * Double(max(pixels.width, pixels.height))
                    if error.stage == .unreadable && fills && part.longer <= side { throw miss }
                }
            }
        }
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

        /// Layered min-sum decoding. `sure[j]` above zero means bit j is probably 0. Nil unless every
        /// check comes to hold.
        func decoded(_ sure: [Float], rounds: Int = 60) -> (bits: [UInt8], ok: Bool) {
            var post = sure, messages = [Float](repeating: 0, count: members.count)
            var ok = false
            post.withUnsafeMutableBufferPointer { post in
                messages.withUnsafeMutableBufferPointer { messages in
                    start.withUnsafeBufferPointer { start in
                        members.withUnsafeBufferPointer { members in
                            var round = 0
                            while round < rounds && !ok {
                                for i in 0..<checks {
                                    var min1 = Float.infinity, min2 = Float.infinity, place = -1, sign = false
                                    for e in start[i]..<start[i + 1] {
                                        let bit = Int(members[e]), q = post[bit] - messages[e], a = abs(q)
                                        post[bit] = q
                                        if q < 0 { sign.toggle() }
                                        if a < min1 { min2 = min1; min1 = a; place = e } else if a < min2 { min2 = a }
                                    }
                                    min1 *= 0.8; min2 *= 0.8
                                    for e in start[i]..<start[i + 1] {
                                        let bit = Int(members[e]), q = post[bit], size = e == place ? min2 : min1
                                        let message = (q < 0) != sign ? -size : size
                                        messages[e] = message; post[bit] = q + message
                                    }
                                }
                                ok = true
                                for i in 0..<checks where ok {
                                    var odd = false
                                    for e in start[i]..<start[i + 1] where post[Int(members[e])] < 0 { odd.toggle() }
                                    if odd { ok = false }
                                }
                                round += 1
                            }
                        }
                    }
                }
            }
            return (post.map { $0 < 0 ? 1 : 0 }, ok)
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

        /// The colour at a place between pixels, as red, green and blue.
        /// `values` is what each value of a pixel counts as: itself, or an amount of light.
        func colour(_ x: Double, _ y: Double, as values: [Double] = Dense.plain) -> (Double, Double, Double) {
            let px = min(Double(w) - 1.001, max(0, x)), py = min(Double(h) - 1.001, max(0, y))
            let xi = Int(px), yi = Int(py), fx = px - Double(xi), fy = py - Double(yi), i = (yi * w + xi) * step, down = w * step
            return pixels.withUnsafeBufferPointer { p in
                values.withUnsafeBufferPointer { values in
                    func at(_ i: Int) -> Double { values[Int(p[i])] }
                    func channel(_ c: Int) -> Double {
                        (at(i + c) * (1 - fx) + at(i + step + c) * fx) * (1 - fy) + (at(i + down + c) * (1 - fx) + at(i + down + step + c) * fx) * fy
                    }
                    return (channel(0), channel(1), channel(2))
                }
            }
        }
    }

    /// A pixel's value as it is.
    private static let plain = (0..<256).map { Double($0) }
    /// A pixel's value as an amount of light, 0 to 1. Pixel values are not light: a screen and a camera both
    /// store it on a curve (this is the sRGB one, which a phone's photo is close to). A lens blurs light.
    private static let light = (0..<256).map { value in
        let v = Double(value) / 255
        return Double(Float(v <= 0.04045 ? v / 12.92 : pow((v + 0.055) / 1.055, 2.4)))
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
        /// For each pixel, how light it is.
        var grey: [Float]
        var blobs: [Blob]
    }

    private struct Blob {
        var id: Int32, area: Int, count: Int
        /// The box round it, in pixels.
        var x: Int, y: Int, width: Int, height: Int
    }

    private static func shapes(_ picture: Picture, cut: Double) -> Shapes {
        let w = picture.w, h = picture.h, step = picture.step, count = w * h
        var top = [UInt8](repeating: 0, count: count), grey = [Float](repeating: 0, count: count), histogram = [Int](repeating: 0, count: 256)
        picture.pixels.withUnsafeBufferPointer { p in
            for i in 0..<count {
                let r = p[i * step], g = p[i * step + 1], b = p[i * step + 2]
                top[i] = max(r, g, b); grey[i] = (Float(r) + Float(g) + Float(b)) / 3; histogram[Int(top[i])] += 1
            }
        }
        var bright = 255, seen = 0
        while bright > 0 {
            seen += histogram[bright]
            if Double(seen) >= Double(count) * 0.1 { break }
            bright -= 1
        }
        let dark = Double(bright) * cut
        var label = [Int32](repeating: 0, count: count), stack = [Int32](repeating: 0, count: count)
        var blobs: [Blob] = []
        var id: Int32 = 0
        top.withUnsafeBufferPointer { top in
            label.withUnsafeMutableBufferPointer { label in
                stack.withUnsafeMutableBufferPointer { stack in
                    for s in 0..<count where label[s] == 0 && Double(top[s]) < dark {
                        id += 1
                        var sp = 0, x0 = w, x1 = 0, y0 = h, y1 = 0, size = 0
                        stack[sp] = Int32(s); sp += 1; label[s] = id
                        while sp > 0 {
                            sp -= 1
                            let at = Int(stack[sp]), x = at % w, y = at / w
                            size += 1
                            if x < x0 { x0 = x }; if x > x1 { x1 = x }; if y < y0 { y0 = y }; if y > y1 { y1 = y }
                            if x > 0 && label[at - 1] == 0 && Double(top[at - 1]) < dark { label[at - 1] = id; stack[sp] = Int32(at - 1); sp += 1 }
                            if x < w - 1 && label[at + 1] == 0 && Double(top[at + 1]) < dark { label[at + 1] = id; stack[sp] = Int32(at + 1); sp += 1 }
                            if y > 0 && label[at - w] == 0 && Double(top[at - w]) < dark { label[at - w] = id; stack[sp] = Int32(at - w); sp += 1 }
                            if y < h - 1 && label[at + w] == 0 && Double(top[at + w]) < dark { label[at + w] = id; stack[sp] = Int32(at + w); sp += 1 }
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
        // across it, and fit a straight line through those places.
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
                    if high - low < 40 { continue }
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
            let (r, g, b) = picture.colour((H[0] * u + H[1] * v + H[2]) / d, (H[3] * u + H[4] * v + H[5]) / d)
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

    /// The colour of the picture at each cell: the mean of 4 x 4 places spread over the cell. `bend` says
    /// how far the picture is off at a place in the code; without it, the picture is taken to be flat.
    private static func sample(_ picture: Picture, _ corners: [Point], _ across: Int, bend: Bend? = nil, light: Bool = false) -> [Float] {
        let H = homography(corners), sub = 4, values = light ? Dense.light : plain
        var out = [Float](repeating: 0, count: across * across * 3)
        for y in 0..<across {
            for x in 0..<across {
                var r = 0.0, g = 0.0, b = 0.0
                let off = bend?.at(Double(x) + 0.5, Double(y) + 0.5) ?? Point(x: 0, y: 0)
                for sy in 0..<sub {
                    for sx in 0..<sub {
                        let u = (Double(x) + 0.5 + off.x + (Double(sx) + 0.5) / Double(sub) - 0.5) / Double(across)
                        let v = (Double(y) + 0.5 + off.y + (Double(sy) + 0.5) / Double(sub) - 0.5) / Double(across)
                        let d = H[6] * u + H[7] * v + 1
                        let c = picture.colour((H[0] * u + H[1] * v + H[2]) / d, (H[3] * u + H[4] * v + H[5]) / d, as: values)
                        r += c.0; g += c.1; b += c.2
                    }
                }
                let o = (y * across + x) * 3, k = 1 / Double(sub * sub)
                out[o] = Float(r * k); out[o + 1] = Float(g * k); out[o + 2] = Float(b * k)
            }
        }
        return out
    }

    // MARK: How the picture bends

    /// How far, in cells, the picture is off from where the corners say, at each place in the code: a smooth
    /// surface over the code, cubic, as a lens needs.
    private struct Bend {
        static let terms = 10
        let across: Int
        /// The weights of each term, for right and for down.
        var weights = [Double](repeating: 0, count: terms * 2)

        func basis(_ x: Double, _ y: Double) -> [Double] {
            let u = x / Double(across) * 2 - 1, v = y / Double(across) * 2 - 1
            return [1, u, v, u * u, u * v, v * v, u * u * u, u * u * v, u * v * v, v * v * v]
        }

        func at(_ x: Double, _ y: Double) -> Point {
            let f = basis(x, y)
            var a = 0.0, b = 0.0
            for i in 0..<Self.terms { a += weights[i * 2] * f[i]; b += weights[i * 2 + 1] * f[i] }
            return (a, b)
        }
    }

    /// How the picture bends between the corners. A lens bows straight lines, so in a big code the cells far
    /// from the corners are not quite where the corners say. The cells of known colour are spread all over
    /// the code, so they show it: the code is cut into tiles, and each tile's known cells are looked for a
    /// little to every side, in all three colours, until they match best. A smooth surface goes through what
    /// the tiles say, trusting the ones that sit off it less. Done twice, the second time finer.
    /// Nil when too few tiles matched.
    private static func bending(_ picture: Picture, _ corners: [Point], _ across: Int, _ head: Header) -> Bend? {
        let n = across - 2 * rings
        guard n >= 8, !head.marker || n >= markMinimum else { return nil }
        let H = homography(corners), plan = Plan(n: n, m: head.m, r: head.r, marker: head.marker)
        let G = max(4, Int((Double(n) / 22).rounded())), terms = Bend.terms
        func look(_ x: Double, _ y: Double) -> (Double, Double, Double) {
            let u = x / Double(across), v = y / Double(across), d = H[6] * u + H[7] * v + 1
            return picture.colour((H[0] * u + H[1] * v + H[2]) / d, (H[3] * u + H[4] * v + H[5]) / d)
        }
        var tiles = [[(x: Double, y: Double, pilot: Int)]](repeating: [], count: G * G)
        for (i, cell) in plan.pilots.enumerated() {
            let at = turned(cell, across, head.turn), x = at % across, y = at / across
            func tile(_ k: Int) -> Int { min(G - 1, (k - rings) * G / n) }
            tiles[tile(y) * G + tile(x)].append((Double(x) + 0.5, Double(y) + 0.5, i))
        }
        /// Where between three points a parabola peaks.
        func top(_ a: Double, _ b: Double, _ c: Double) -> Double {
            let d = a - 2 * b + c
            return d < -1e-9 ? 0.5 * (a - c) / d : 0
        }
        var bend = Bend(across: across)
        for (reach, step) in [(1.5, 0.25), (0.5, 0.125)] {
            let R = Int((reach / step).rounded()), W = 2 * R + 1
            var marks: [(x: Double, y: Double, right: Double, down: Double)] = []
            for tile in tiles where tile.count >= 8 {
                let N = Double(tile.count)
                let from = tile.map { p -> Point in let d = bend.at(p.x, p.y); return (p.x + d.x, p.y + d.y) }
                var score = [Double](repeating: 0, count: W * W)
                for j in 0..<W {
                    for i in 0..<W {
                        // For each colour: sums of what is seen, what was sent, their squares and their product.
                        var s = [Double](repeating: 0, count: 15)
                        for (t, p) in tile.enumerated() {
                            let seen = look(from[t].x + Double(i - R) * step, from[t].y + Double(j - R) * step)
                            for c in 0..<3 {
                                let a = c == 0 ? seen.0 : c == 1 ? seen.1 : seen.2, b = Double(plan.pilotLevels[p.pilot * 3 + c]), k = c * 5
                                s[k] += a; s[k + 1] += b; s[k + 2] += a * a; s[k + 3] += b * b; s[k + 4] += a * b
                            }
                        }
                        for k in stride(from: 0, to: 15, by: 5) {
                            let seen = s[k + 2] - s[k] * s[k] / N, sent = s[k + 3] - s[k + 1] * s[k + 1] / N
                            score[j * W + i] += (s[k + 4] - s[k] * s[k + 1] / N) / max(1e-9, seen * sent).squareRoot() / 3
                        }
                    }
                }
                var best = 0
                for k in 1..<W * W where score[k] > score[best] { best = k }
                let i = best % W, j = best / W
                // No match, or one that may go on past where we looked.
                if score[best] < 0.4 || i == 0 || j == 0 || i == W - 1 || j == W - 1 { continue }
                var cx = 0.0, cy = 0.0
                for p in tile { cx += p.x; cy += p.y }
                cx /= N; cy /= N
                let d = bend.at(cx, cy)
                marks.append((cx, cy, d.x + (Double(i - R) + top(score[best - 1], score[best], score[best + 1])) * step,
                              d.y + (Double(j - R) + top(score[best - W], score[best], score[best + W])) * step))
            }
            if marks.count < terms + 2 { return nil }
            var trust = [Double](repeating: 1, count: marks.count)
            for _ in 0..<4 {
                var A = [Double](repeating: 0, count: terms * terms), B = [Double](repeating: 0, count: terms * 2)
                for (k, m) in marks.enumerated() {
                    let f = bend.basis(m.x, m.y)
                    for i in 0..<terms {
                        B[i * 2] += trust[k] * f[i] * m.right; B[i * 2 + 1] += trust[k] * f[i] * m.down
                        for j in 0..<terms { A[i * terms + j] += trust[k] * f[i] * f[j] }
                    }
                }
                for i in 0..<terms { A[i * terms + i] += 1e-3 }
                bend.weights = solve(A, B, terms, columns: 2)
                let off = marks.map { m in let d = bend.at(m.x, m.y); return hypot(d.x - m.right, d.y - m.down) }
                let usual = max(0.02, off.sorted()[off.count >> 1])
                trust = off.map { let t = 1 / max(1, $0 / (2 * usual)); return t * t }
            }
        }
        return bend
    }

    // MARK: Reading

    struct Header: Equatable {
        /// Quarter turns the picture is round.
        var turn: Int
        /// Bits a channel, the rate in 32nds, and the bytes carried.
        var m: Int, r: Int, length: Int
        /// True when the middle of the code is a marker and not data.
        var marker = false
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
            if m < 1 || m > 4 || r < 1 || bytes[1] & 0x30 != 0 { continue }
            return Header(turn: turn, m: m, r: r, length: length, marker: bytes[1] & 0x40 != 0)
        }
        return nil
    }

    /// The bytes, from the colour of every cell the right way up. Nil when they can't be read without doubt.
    /// `scatter` is what `Miss.scatter` describes, measured before any mending. `light` says that `S` is amounts
    /// of light and not pixel values. `doubt` is how doubtful the known cells are, and is all that is worked out
    /// if `measure` is true.
    static func decode(_ S: [Float], _ across: Int, _ head: Header, light: Bool = false, measure: Bool = false, taps: Int = 5, passes: Int = 2) -> (data: Data?, scatter: [Int], doubt: Double) {
        let n = across - 2 * rings
        guard n >= 8, S.count == across * across * 3, !head.marker || n >= markMinimum else { return (nil, [], .infinity) }
        let plan = Plan(n: n, m: head.m, r: head.r, marker: head.marker), levels = plan.levels, m = plan.m, N = plan.bits, K = plan.message
        guard head.length <= plan.capacity, K > 0, N > K else { return (nil, [], .infinity) }
        var scatter: [Int] = [], doubt = Double.infinity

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

        // 2. The equaliser. What a cell was sent as is taken to be a weighted sum of what was seen in
        //    the taps x taps cells round it, in all three colours, plus a constant. The weights are
        //    whatever fits the known cells best. That undoes blur and colour mixing in one go.
        let half = taps >> 1, P = taps * taps * 3 + 1
        var offsets: [Int] = []
        for dy in -half...half { for dx in -half...half { offsets.append((dy * across + dx) * 3) } }
        var row = [Double](repeating: 0, count: P)
        func target(_ level: Int) -> Double {
            let share = Double(level) / Double(levels - 1)
            return (light ? Dense.light[Int((255 * share).rounded())] : share) - 0.5
        }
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
        // Slow to make, and not needed when only measuring.
        lazy var order = plan.order
        lazy var flips = plan.flips
        lazy var code = Code(bits: N, message: K)
        let known = (head.length + 4) * 8
        var trainCells = plan.pilots, trainLevels = plan.pilotLevels

        for pass in 0..<passes {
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
            var centre = [Double](repeating: 0, count: 3 * levels), noise = [Double](repeating: 0, count: 3)
            for c in 0..<3 {
                var within = 0.0
                for l in 0..<levels {
                    let k = c * levels + l
                    centre[k] = counts[k] > 3 ? sum[k] / counts[k] : target(l)
                    within += squares[k] - 2 * centre[k] * sum[k] + counts[k] * centre[k] * centre[k]
                }
                // The fit flatters itself on the cells it was fitted to; this puts that back.
                noise[c] = max(1e-5, within / Double(max(1, trainCells.count - P - levels)) * (1 + Double(P) / Double(trainCells.count)))
            }
            if pass == 0 { scatter = noise.map { min(999, Int(($0.squareRoot() * Double(levels - 1) * 100).rounded())) } }

            // How doubtful the known cells are: the mean of -log(how likely the right level looked). Unlike the
            // scatter, it can be compared between pixel values and light, whose levels are spaced differently.
            if measure {
                doubt = 0
                for (i, cell) in trainCells.enumerated() {
                    let e = sent(cell), values = [e.0, e.1, e.2]
                    for c in 0..<3 {
                        func far(_ l: Int) -> Double { let d = values[c] - centre[c * levels + l]; return d * d / (2 * noise[c]) }
                        let right = far(Int(trainLevels[i * 3 + c]))
                        var all = 0.0
                        for l in 0..<levels { all += exp(right - far(l)) }
                        doubt += log(all)
                    }
                }
                return (nil, scatter, doubt / Double(trainCells.count * 3))
            }

            // 4. Soft decisions: for each bit, the log of how much likelier 0 is than 1.
            var like = [Double](repeating: 0, count: levels), slots = [Float](repeating: 0, count: N)
            let grays = (0..<levels).map { level(ofGray: $0) }
            for (i, cell) in plan.cells.enumerated() {
                let e = sent(cell), values = [e.0, e.1, e.2]
                for c in 0..<3 {
                    let v = values[c]
                    var most = -Double.infinity
                    for l in 0..<levels {
                        let d = v - centre[c * levels + l]
                        like[l] = -(d * d) / (2 * noise[c])
                        most = max(most, like[l])
                    }
                    for b in 0..<m {
                        var zero = 0.0, one = 0.0
                        for g in 0..<levels {
                            let weight = exp(like[grays[g]] - most)
                            if g >> (m - 1 - b) & 1 != 0 { one += weight } else { zero += weight }
                        }
                        slots[(i * 3 + c) * m + b] = Float(max(-30, min(30, log((zero + 1e-30) / (one + 1e-30)))))
                    }
                }
            }
            var sure = [Float](repeating: 0, count: N)
            for j in 0..<N { sure[j] = j >= known && j < K ? 40 : flips[j] != 0 ? -slots[Int(order[j])] : slots[Int(order[j])] }
            let found = code.decoded(sure)
            if found.ok {
                var body = [UInt8](repeating: 0, count: head.length + 4)
                for i in 0..<body.count * 8 where found.bits[i] != 0 { body[i >> 3] |= 128 >> UInt8(i & 7) }
                let check = body[head.length...].reduce(UInt32(0)) { $0 << 8 | UInt32($1) }
                if crc32(body[0..<head.length]) == check { return (Data(body[0..<head.length]), scatter, doubt) }
            }
            if pass + 1 == passes { break }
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
        return (nil, scatter, doubt)
    }
}
