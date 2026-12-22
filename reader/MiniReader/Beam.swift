import Foundation

/// A moving code is colour codes shown one after another on a screen, for a nano app too big for one
/// code. Each of the three codes in every frame carries one packet by itself:
///
///     miniapp:/ + the packing alphabet's text for these bytes:
///     2 bytes  which app this is
///     3 bytes  how long the packed app is
///     3 bytes  the packet's number
///     n bytes  a block of the packed app, or several blocks XORed together
///     2 bytes  a CRC-16 of everything before
///
/// Packets numbered below the block count hold that one block. Every later one holds a different mix
/// of about half the blocks. So no particular packet is needed, and no order: any set a little
/// bigger than the block count can be untangled into the whole app, and a frame or a colour that
/// didn't read costs nothing but time.
///
/// `tools/beam.js` makes them, so change both together.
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
    /// Which app it belongs to.
    let stream: UInt16
    /// How many bytes the packed app is.
    let length: Int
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
        length = Int(bytes[2]) << 16 | Int(bytes[3]) << 8 | Int(bytes[4])
        seed = Int(bytes[5]) << 16 | Int(bytes[6]) << 8 | Int(bytes[7])
        payload = Array(bytes[8..<(bytes.count - 2)])
    }
}

/// Gathers the packets of one moving code, in any order, until the app can be worked out.
/// It keeps one row for each block it can already get at, and solves them all at the end.
nonisolated struct BeamCollector: Sendable {
    /// The biggest packed app it will take. `BEAM_LIMIT` in `tools/pack.js` is the same number.
    static let limit = 100_000

    let stream: UInt16
    let length: Int
    private let blockSize: Int
    /// How many blocks the app was cut into.
    let count: Int
    private var rows: [Int: (blocks: [Bool], payload: [UInt8])] = [:]
    private var seen: Set<Int> = []

    /// Starts from the first packet seen. Nil if that packet describes an app that is too big.
    init?(_ first: BeamPacket) {
        guard first.length > 0, first.length <= Self.limit, !first.payload.isEmpty else { return nil }
        stream = first.stream
        length = first.length
        blockSize = first.payload.count
        count = (first.length + first.payload.count - 1) / first.payload.count
    }

    /// From 0 to 1.
    var progress: Double { Double(rows.count) / Double(count) }
    var isComplete: Bool { rows.count == count }

    /// True if the packet told it something new.
    @discardableResult
    mutating func add(_ packet: BeamPacket) -> Bool {
        guard packet.stream == stream, packet.length == length, packet.payload.count == blockSize,
              !isComplete, seen.insert(packet.seed).inserted else { return false }
        var blocks = Beam.blocks(seed: packet.seed, count: count)
        var payload = packet.payload
        for index in 0..<count where blocks[index] {
            // The first block this packet holds that no row gives yet becomes this packet's row.
            guard let row = rows[index] else {
                rows[index] = (blocks, payload)
                return true
            }
            // Otherwise take that row's blocks out of the packet and look at what is left.
            for other in index..<count where row.blocks[other] { blocks[other].toggle() }
            for at in 0..<blockSize { payload[at] ^= row.payload[at] }
        }
        return false
    }

    /// The packed app's bytes, once every block can be worked out.
    func data() -> Data? {
        guard isComplete else { return nil }
        var solved = [[UInt8]](repeating: [], count: count)
        // The last row holds only the last block. Each row before it holds its own block and some
        // later ones, which are known by the time it is reached.
        for index in stride(from: count - 1, through: 0, by: -1) {
            guard let row = rows[index] else { return nil }
            var payload = row.payload
            for other in (index + 1)..<count where row.blocks[other] {
                for at in 0..<blockSize { payload[at] ^= solved[other][at] }
            }
            solved[index] = payload
        }
        return Data(solved.joined().prefix(length))
    }
}
