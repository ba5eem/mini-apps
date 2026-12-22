import Foundation

/// A moving code is codes shown one after another on a screen, for something too big for one code: a
/// nano app, or a file. Every code carries one packet by itself. In a colour code that is three packets,
/// one in each of its three layers.
///
///     miniapp:/ + the packing alphabet's text for these bytes:
///     2 bytes  which moving code this is
///     3 bytes  how many bytes are being sent, with the top bit set if they are a file
///     3 bytes  the packet's number
///     n bytes  a block of what is being sent, or several blocks XORed together
///     2 bytes  a CRC-16 of everything before
///
/// What is sent is cut into blocks, and more than 1,024 blocks are cut into chunks of about 512.
/// Packet number s belongs to chunk s mod C, where C is how many chunks there are, and in that chunk it
/// is packet s ÷ C, rounded down. While that is below the chunk's size it holds that one block. Every
/// later one holds a different mix of about half the chunk's blocks. So no particular packet is needed,
/// and no order: any set a little bigger than the block count can be untangled into the whole, and a
/// frame or a colour that didn't read costs nothing but time.
///
/// `tools/beam.js` makes them, and the sender page's `tools/site/send-core.js`, so change all three together.
nonisolated enum Beam {
    static let start = "miniapp:/"

    static func isPacket(_ text: String) -> Bool {
        text.trimmingCharacters(in: .whitespacesAndNewlines).hasPrefix(start)
    }

    /// Which blocks the packet with this number holds, as one true or false for each block.
    /// The same sums as `blocks` in `tools/beam.js`.
    static func blocks(seed: Int, count: Int) -> [Bool] {
        var blocks = [Bool](repeating: false, count: count)
        guard count > 0 else { return blocks }
        if seed < count {
            blocks[seed] = true
            return blocks
        }
        var state = UInt32(truncatingIfNeeded: seed)
        var any = false
        for index in 0..<count {
            state = state &+ 0x6D2B_79F5
            var t = (state ^ (state >> 15)) &* (1 | state)
            t = (t &+ ((t ^ (t >> 7)) &* (61 | t))) ^ t
            if (t ^ (t >> 14)) & 1 == 1 {
                blocks[index] = true
                any = true
            }
        }
        if !any { blocks[seed % count] = true }
        return blocks
    }

    /// The top bit of a packet's three length bytes, set when what is being sent is a file.
    static let fileMark = 1 << 23

    /// Where each chunk starts, and after the last one, the block count. Up to 1,024 blocks are one chunk,
    /// which is every moving code made before files. The same sums as `chunks` in `tools/beam.js`.
    static func chunks(count: Int) -> [Int] {
        let chunks = count > 1024 ? (count + 511) / 512 : 1
        return (0...chunks).map { $0 * count / chunks }
    }

    /// `blocks(seed:count:)` as bits, 64 blocks to a word, lowest bit first.
    static func bits(seed: Int, count: Int) -> [UInt64] {
        var bits = [UInt64](repeating: 0, count: (count + 63) / 64)
        for (index, held) in blocks(seed: seed, count: count).enumerated() where held {
            bits[index >> 6] |= 1 << UInt64(index & 63)
        }
        return bits
    }

    /// CRC-16/CCITT, the same check `tools/pack.js` uses.
    static func check(_ bytes: some Sequence<UInt8>) -> UInt16 {
        var check: UInt16 = 0xFFFF
        for byte in bytes {
            check ^= UInt16(byte) << 8
            for _ in 0..<8 { check = check & 0x8000 != 0 ? check << 1 ^ 0x1021 : check << 1 }
        }
        return check
    }
}

/// One packet of a moving code, read from one QR code and found to be whole.
nonisolated struct BeamPacket: Equatable, Sendable {
    /// Which moving code it belongs to.
    let stream: UInt16
    /// How many bytes are being sent.
    let length: Int
    /// True if those bytes are a file, false if they are a packed nano app.
    let isFile: Bool
    let seed: Int
    let payload: [UInt8]

    init?(text: String) {
        let text = text.trimmingCharacters(in: .whitespacesAndNewlines)
        guard text.hasPrefix(Beam.start), let data = Data(packed: String(text.dropFirst(Beam.start.count))) else { return nil }
        let bytes = [UInt8](data)
        guard bytes.count >= 12 else { return nil }
        let expected = UInt16(bytes[bytes.count - 2]) << 8 | UInt16(bytes[bytes.count - 1])
        guard Beam.check(bytes.dropLast(2)) == expected else { return nil }
        stream = UInt16(bytes[0]) << 8 | UInt16(bytes[1])
        let stated = Int(bytes[2]) << 16 | Int(bytes[3]) << 8 | Int(bytes[4])
        length = stated & (Beam.fileMark - 1)
        isFile = stated & Beam.fileMark != 0
        seed = Int(bytes[5]) << 16 | Int(bytes[6]) << 8 | Int(bytes[7])
        payload = Array(bytes[8..<(bytes.count - 2)])
    }
}

/// Gathers the packets of one moving code, in any order, until what was sent can be worked out.
/// For each chunk it keeps one row for each block it can already get at, and solves them all at the end.
nonisolated struct BeamCollector: Sendable {
    /// The biggest packed nano app it will take. `BEAM_LIMIT` in `tools/pack.js` is the same number.
    static let limit = 100_000
    /// The most bytes it will take for a file, its header counted. `FILE_LIMIT` in `tools/pack.js`.
    static let fileLimit = 5_000_000

    let stream: UInt16
    let length: Int
    let isFile: Bool
    private let blockSize: Int
    /// How many blocks what is sent was cut into.
    let count: Int
    private var parts: [Part]
    private var have = 0

    /// One chunk: which blocks it covers, and a row for each block it can already get at. A row is the
    /// blocks a packet still holds, as bits, and the packet's bytes.
    private struct Part: Sendable {
        let start: Int
        let count: Int
        var rows: [Row?]
        var have = 0
        var seen: Set<Int> = []
    }
    private struct Row: Sendable {
        var bits: [UInt64]
        var payload: [UInt8]
    }

    /// True if a moving code that starts with this packet is one the reader takes: not empty, and
    /// not too big.
    static func takes(_ first: BeamPacket) -> Bool {
        first.length > 0 && first.length <= (first.isFile ? fileLimit : limit) && !first.payload.isEmpty
    }

    /// Starts from the first packet seen. Nil if that packet describes something that is too big.
    init?(_ first: BeamPacket) {
        guard Self.takes(first) else { return nil }
        stream = first.stream
        length = first.length
        isFile = first.isFile
        blockSize = first.payload.count
        count = (first.length + first.payload.count - 1) / first.payload.count
        let starts = Beam.chunks(count: count)
        parts = (0..<(starts.count - 1)).map { index in
            let size = starts[index + 1] - starts[index]
            return Part(start: starts[index], count: size, rows: [Row?](repeating: nil, count: size))
        }
    }

    /// From 0 to 1.
    var progress: Double { Double(have) / Double(count) }
    var isComplete: Bool { have == count }

    /// True if the packet told it something new.
    @discardableResult
    mutating func add(_ packet: BeamPacket) -> Bool {
        guard packet.stream == stream, packet.length == length, packet.isFile == isFile,
              packet.payload.count == blockSize, !isComplete else { return false }
        let at = packet.seed % parts.count, local = packet.seed / parts.count, size = parts[at].count
        guard parts[at].have < size, parts[at].seen.insert(local).inserted else { return false }
        var bits = Beam.bits(seed: local, count: size)
        var payload = packet.payload
        for index in 0..<size where bits[index >> 6] >> UInt64(index & 63) & 1 == 1 {
            // The first block this packet holds that no row gives yet becomes this packet's row.
            guard let row = parts[at].rows[index] else {
                parts[at].rows[index] = Row(bits: bits, payload: payload)
                parts[at].have += 1
                have += 1
                return true
            }
            // Otherwise take that row's blocks out of the packet and look at what is left.
            for word in (index >> 6)..<bits.count { bits[word] ^= row.bits[word] }
            Self.mix(&payload, with: row.payload)
        }
        return false
    }

    /// Everything that was sent, once every block can be worked out.
    func data() -> Data? {
        guard isComplete else { return nil }
        var out = [UInt8]()
        out.reserveCapacity(count * blockSize)
        for part in parts {
            var solved = [[UInt8]](repeating: [], count: part.count)
            // The last row holds only the last block. Each row before it holds its own block and some
            // later ones, which are known by the time it is reached.
            for index in stride(from: part.count - 1, through: 0, by: -1) {
                guard let row = part.rows[index] else { return nil }
                var payload = row.payload
                for other in (index + 1)..<part.count where row.bits[other >> 6] >> UInt64(other & 63) & 1 == 1 {
                    Self.mix(&payload, with: solved[other])
                }
                solved[index] = payload
            }
            for block in solved { out.append(contentsOf: block) }
        }
        return Data(out.prefix(length))
    }

    /// XORs one block into another, eight bytes at a time.
    private static func mix(_ block: inout [UInt8], with other: [UInt8]) {
        let count = Swift.min(block.count, other.count), words = count / 8
        block.withUnsafeMutableBytes { into in
            other.withUnsafeBytes { from in
                for word in 0..<words {
                    let mixed = into.loadUnaligned(fromByteOffset: word * 8, as: UInt64.self)
                        ^ from.loadUnaligned(fromByteOffset: word * 8, as: UInt64.self)
                    into.storeBytes(of: mixed, toByteOffset: word * 8, as: UInt64.self)
                }
                for index in (words * 8)..<count { into[index] ^= from[index] }
            }
        }
    }
}
