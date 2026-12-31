// Gathers packets made by tools/beam.js with the reader's own Swift. Run it with run.sh.
import Foundation
struct Case: Decodable { let label: String; let kind: String; let texts: [String]; let name: String?; let size: Int?; let sha: String?; let sent: Int? }
struct Vectors: Decodable { let cases: [Case]; let chunks: [[AnyInt]]; let blocks: [[AnyInt]]; let limits: [[AnyValue]] }
enum AnyInt: Decodable { case one(Int), many([Int]); init(from d: Decoder) throws { let c = try d.singleValueContainer(); if let i = try? c.decode(Int.self) { self = .one(i) } else { self = .many(try c.decode([Int].self)) } }
  var int: Int { if case .one(let i) = self { return i }; return -1 }; var list: [Int] { if case .many(let l) = self { return l }; return [] } }
enum AnyValue: Decodable { case text(String), flag(Bool); init(from d: Decoder) throws { let c = try d.singleValueContainer(); if let b = try? c.decode(Bool.self) { self = .flag(b) } else { self = .text(try c.decode(String.self)) } } }
let v = try JSONDecoder().decode(Vectors.self, from: Data(contentsOf: URL(fileURLWithPath: CommandLine.arguments[1])))
var bad = 0
func say(_ ok: Bool, _ what: String) { if !ok { bad += 1 }; print(ok ? "  ok  " : "  BAD ", what) }
func hex(_ b: [UInt8]) -> String { b.map { ($0 < 16 ? "0" : "") + String($0, radix: 16) }.joined() }

for row in v.chunks { say(Beam.chunks(count: row[0].int) == row[1].list, "chunks of \(row[0].int) blocks") }
for row in v.blocks {
    let bools = Beam.blocks(seed: row[0].int, count: row[1].int).enumerated().filter(\.element).map(\.offset), bits = Beam.bits(seed: row[0].int, count: row[1].int)
    let fromBits = (0..<row[1].int).filter { bits[$0 >> 6] >> UInt64($0 & 63) & 1 == 1 }
    say(bools == row[2].list && fromBits == row[2].list, "blocks of packet \(row[0].int) of \(row[1].int)")
}
for row in v.limits { if case .text(let t) = row[0], case .flag(let want) = row[1], let p = BeamPacket(text: t) { say((BeamCollector(p) != nil) == want && BeamCollector.takes(p) == want, "limit: \(p.isFile ? "file" : "app") of \(p.length) bytes \(want ? "taken" : "turned down")") } else { say(false, "limit row") } }

// Straight through the collector.
for c in v.cases {
    let packets = c.texts.compactMap { BeamPacket(text: $0) }
    guard packets.count == c.texts.count, var collector = BeamCollector(packets[0]) else { say(false, "\(c.label): packets"); continue }
    let t0 = Date()
    var used = 0
    for p in packets where !collector.isComplete { collector.add(p); used += 1 }
    let t1 = Date()
    guard let data = collector.data() else { say(false, "\(c.label): not whole at \(collector.progress)"); continue }
    let t2 = Date(), timing = String(format: "%.2f s to add, %.2f s to solve", t1.timeIntervalSince(t0), t2.timeIntervalSince(t1))
    switch c.kind {
    case "app": say(!collector.isFile && data.count == c.size && hex(SHA256.hash(data: data)) == c.sha, "\(c.label): \(used) packets, \(timing)")
    case "file":
        if let file = BeamFile(sent: data) { say(collector.isFile && data.count == c.sent && file.name == c.name && file.data.count == c.size && hex(file.fingerprint) == c.sha && file.fingerprintText.replacingOccurrences(of: " ", with: "") == c.sha, "\(c.label): \(collector.count) blocks, \(used) packets, \(timing), \(file.sizeText)") }
        else { say(false, "\(c.label): the file did not open") }
    default: say(BeamFile(sent: data) == nil, "\(c.label): turned down")
    }
}
// A packet of another code, the same packet twice.
do {
    let a = v.cases[2].texts.compactMap { BeamPacket(text: $0) }, b = v.cases[3].texts.compactMap { BeamPacket(text: $0) }
    var collector = BeamCollector(a[0])!
    say(collector.add(a[0]) && !collector.add(a[0]) && !collector.add(b[0]) && collector.progress > 0, "keeps to the first code it saw")
}
// Through the gatherer, as the scan screen uses it: off the main thread, with progress and an arrival.
let gatherer = BeamGatherer()
for index in [3, 7, 11, 12] {
    let c = v.cases[index], packets = c.texts.compactMap { BeamPacket(text: $0) }, before = gatherer.arrivals
    var sawProgress = false
    for start in stride(from: 0, to: packets.count, by: 18) {
        gatherer.take(Array(packets[start..<min(start + 18, packets.count)]))
        if start % 180 == 0 { try await Task.sleep(for: .milliseconds(30)); if let p = gatherer.progress, p.fraction > 0, p.fraction < 1 { sawProgress = true } }
    }
    for _ in 0..<400 where gatherer.arrivals == before { try await Task.sleep(for: .milliseconds(25)) }
    guard gatherer.arrivals == before + 1, let arrival = gatherer.arrival else { say(false, "gatherer, \(c.label): nothing arrived"); continue }
    switch arrival {
    case .app(_, let packed): say(c.kind == "app" && packed.count == c.size && gatherer.progress == nil, "gatherer, \(c.label): a nano app arrived")
    case .file(_, let file): say(c.kind == "file" && hex(file.fingerprint) == c.sha && file.name == c.name && gatherer.progress == nil && (sawProgress || packets.count < 400), "gatherer, \(c.label): the file arrived\(sawProgress ? ", progress seen" : "")")
    case .damaged(let isFile): say(c.kind == "lie" && isFile, "gatherer, \(c.label): turned down as damaged")
    }
}
// Dropped part-way: nothing arrives, and the next code starts clean.
do {
    let packets = v.cases[3].texts.compactMap { BeamPacket(text: $0) }, before = gatherer.arrivals
    gatherer.take(Array(packets[0..<500])); try await Task.sleep(for: .milliseconds(300))
    let mid = gatherer.progress
    gatherer.drop(); try await Task.sleep(for: .milliseconds(300))
    say(mid != nil && (mid?.fraction ?? 0) > 0 && gatherer.progress == nil && gatherer.arrivals == before, "gatherer: dropped part-way, nothing arrives (was at \(Int((mid?.fraction ?? 0) * 100))%)")
    let p = BeamProgress(stream: 1, isFile: true, bytes: 2_600_000, fraction: 0.5, rate: 42_000)
    say(p.sizeText == "2.60 MB" && p.speedText == "42 kB a second, 0:31 left" && BeamProgress(stream: 1, isFile: true, bytes: 10, fraction: 0, rate: 0).speedText == nil, "progress words: \(p.sizeText), \(p.speedText ?? "")")
}
print(bad == 0 ? "ALL GOOD" : "\(bad) BAD")
exit(bad == 0 ? 0 : 1)
