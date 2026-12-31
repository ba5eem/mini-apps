// Stand-ins for what Linux doesn't have, for this harness only: Apple's Compression and CryptoKit.
import Foundation
nonisolated func run(_ tool: String, _ arguments: [String], input: Data, extra: [String] = []) -> Data {
    let dir = FileManager.default.temporaryDirectory, a = dir.appendingPathComponent("in-\(UUID().uuidString)"), b = dir.appendingPathComponent("out-\(UUID().uuidString)")
    try! input.write(to: a)
    let p = Process(); p.executableURL = URL(fileURLWithPath: tool); p.arguments = arguments + [a.path, b.path] + extra
    try! p.run(); p.waitUntilExit()
    let out = (try? Data(contentsOf: b)) ?? Data()
    try? FileManager.default.removeItem(at: a); try? FileManager.default.removeItem(at: b)
    return out
}
nonisolated enum SHA256 {
    static func hash(data: Data) -> [UInt8] {
        [UInt8](run("/usr/bin/python3", ["-c", "import sys,hashlib;open(sys.argv[2],'wb').write(hashlib.sha256(open(sys.argv[1],'rb').read()).digest())"], input: data))
    }
}
nonisolated let COMPRESSION_ZLIB = 0
nonisolated func compression_decode_buffer(_ to: UnsafeMutablePointer<UInt8>, _ room: Int, _ from: UnsafePointer<UInt8>, _ count: Int, _ scratch: UnsafeMutableRawPointer?, _ kind: Int) -> Int {
    let out = run("/usr/bin/python3", ["-c", "import sys,zlib\ntry:\n d=zlib.decompressobj(-15).decompress(open(sys.argv[1],'rb').read(),int(sys.argv[3]))\nexcept Exception:\n d=b''\nopen(sys.argv[2],'wb').write(d)"], input: Data(bytes: from, count: count), extra: [String(room)])
    _ = room
    out.copyBytes(to: to, count: min(out.count, room))
    return min(out.count, room)
}
