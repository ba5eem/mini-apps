import Foundation
// Reads each cut part given as name:width:height and says what came of it and how long it took.
var reads = 0, total = 0.0
for arg in CommandLine.arguments.dropFirst() {
    let parts = arg.split(separator: ":"), name = String(parts[0]), w = Int(parts[1])!, h = Int(parts[2])!
    let rgb = [UInt8](try! Data(contentsOf: URL(fileURLWithPath: name)))
    let began = Date()
    var said = ""
    do { let read = try Dense.reading(rgb, width: w, height: h); said = "ok   \(read.look.code)"; reads += 1 } catch { said = "MISS \(error.code)" }
    let took = Date().timeIntervalSince(began); total += took
    print(name.replacingOccurrences(of: ".rgb", with: ""), said, String(format: "%.2fs", took))
}
print("reads \(reads) of \(CommandLine.arguments.count - 1)", String(format: "in %.1fs", total))
