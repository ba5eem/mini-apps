import Compression
import CryptoKit
import Foundation

/// A file that arrived by moving code (see `Beam`). What is sent for a file is a header, then the file:
///
///     1 byte    1, the header's version
///     1 byte    1 if the file was squeezed with deflate, 0 if it was sent as it is
///     32 bytes  the SHA-256 fingerprint of the file as it was before squeezing
///     4 bytes   the file's length before squeezing
///     1 byte    how many bytes the name takes, 200 at most
///               the name, then the file
///
/// It is only ever data to look at, save or share. Nothing in it is run, and it never becomes a nano app,
/// whatever its name ends in. `fileBytes` in `tools/beam.js` makes the header, so change both together.
nonisolated struct BeamFile: Identifiable, Equatable, Sendable {
    /// The biggest file it will unpack. `FILE_UNPACKED_LIMIT` in `tools/pack.js` is the same number.
    static let unpackedLimit = 25_000_000

    let id = UUID()
    /// The name it was sent with, with anything that could be a folder taken out.
    let name: String
    let data: Data
    /// The file's SHA-256, 32 bytes, which the sender shows too.
    let fingerprint: [UInt8]

    /// Nil unless the header is one this reader knows and the file matches the length and the
    /// fingerprint the header gives.
    init?(sent: Data) {
        let bytes = [UInt8](sent)
        guard bytes.count >= 39, bytes[0] == 1, bytes[1] <= 1, bytes[38] <= 200 else { return nil }
        let nameEnd = 39 + Int(bytes[38])
        guard bytes.count >= nameEnd else { return nil }
        let length = bytes[34..<38].reduce(0) { $0 << 8 | Int($1) }
        guard length <= Self.unpackedLimit else { return nil }
        let body = Data(bytes[nameEnd...])
        let file: Data
        if bytes[1] == 1 {
            guard let unpacked = Self.unsqueezed(body, length: length) else { return nil }
            file = unpacked
        } else {
            file = body
        }
        let print = Self.sha256(file)
        guard file.count == length, print == Array(bytes[2..<34]) else { return nil }
        name = Self.clean(String(decoding: bytes[39..<nameEnd], as: UTF8.self))
        data = file
        fingerprint = print
    }

    /// A name is only ever a name: no folders, nothing unseen, no dots in front.
    static func clean(_ name: String) -> String {
        var seen = String.UnicodeScalarView()
        for scalar in name.unicodeScalars where scalar.value > 0x1F && scalar.value != 0x7F { seen.append(scalar) }
        let last = String(seen).split(omittingEmptySubsequences: false) { $0 == "/" || $0 == "\\" }.last ?? ""
        let plain = String(last.drop { $0 == "." })
        return plain.isEmpty ? "file" : plain
    }

    /// The fingerprint as the sender page writes it: small letters and numbers in eight groups of eight.
    var fingerprintText: String {
        let hex = fingerprint.map { byte in
            let digits = String(byte, radix: 16)
            return byte < 16 ? "0" + digits : digits
        }.joined()
        return stride(from: 0, to: hex.count, by: 8).map { String(hex.dropFirst($0).prefix(8)) }.joined(separator: " ")
    }

    /// "812 bytes", "24.0 kB" or "2.60 MB".
    var sizeText: String {
        let size = Double(data.count)
        if data.count < 1000 { return data.count == 1 ? "1 byte" : "\(data.count) bytes" }
        if data.count < 1_000_000 { return (size / 1000).formatted(.number.precision(.fractionLength(1))) + " kB" }
        return (size / 1_000_000).formatted(.number.precision(.fractionLength(2))) + " MB"
    }

    /// Puts the file in a folder of its own in the temporary directory, under its own name, so it can be
    /// looked at or shared. The caller removes the folder when the person is done.
    func written() throws -> URL {
        let folder = FileManager.default.temporaryDirectory.appendingPathComponent("Received-\(id.uuidString)", isDirectory: true)
        try FileManager.default.createDirectory(at: folder, withIntermediateDirectories: true)
        let url = folder.appendingPathComponent(name, isDirectory: false)
        try data.write(to: url, options: [.atomic, .completeFileProtection])
        return url
    }

    private static func sha256(_ data: Data) -> [UInt8] {
        Array(SHA256.hash(data: data))
    }

    /// Undoes deflate. It is given room for one byte more than the header says, so a file that unpacks to
    /// more than it should is caught, and nil comes back unless the length is exactly right.
    private static func unsqueezed(_ body: Data, length: Int) -> Data? {
        guard !body.isEmpty else { return nil }
        let room = length + 1
        let buffer = UnsafeMutablePointer<UInt8>.allocate(capacity: room)
        defer { buffer.deallocate() }
        let written = body.withUnsafeBytes { source in
            compression_decode_buffer(buffer, room, source.bindMemory(to: UInt8.self).baseAddress!, source.count,
                                      nil, COMPRESSION_ZLIB)
        }
        guard written == length else { return nil }
        return Data(bytes: buffer, count: written)
    }
}
