import Foundation
// The same steps as DensePicture.swift, with a plain scaler standing in for Core Image. Like Core Image it makes a
// part smaller by mixing light, with a Lanczos window, and hands back numbers.
//   crop <w> <h> <file.rgb> [quick|thorough] [marker ...]
struct Pic { var bytes: [UInt8]; var width: Int; var height: Int }
let toLight: [Float] = (0..<256).map { let s = Double($0) / 255; return Float(s <= 0.04045 ? s / 12.92 : pow((s + 0.055) / 1.055, 2.4)) }
func toNumber(_ light: Float) -> UInt8 {
    let l = Double(min(1, max(0, light)))
    return UInt8((255 * (l <= 0.0031308 ? l * 12.92 : 1.055 * pow(l, 1 / 2.4) - 0.055)).rounded())
}
func lanczos(_ x: Double) -> Double { x == 0 ? 1 : abs(x) >= 3 ? 0 : 3 * sin(.pi * x) * sin(.pi * x / 3) / (.pi * .pi * x * x) }
/// One direction of the resize: `count` lines of `from` values each, `step` apart, become lines of `to` values.
func resize(_ src: [Float], lines: Int, from: Int, to: Int, along: Bool, other: Int) -> [Float] {
    // src is laid out [line][value][3] when along is true (rows), or [value][line][3] when false (columns).
    let scale = Double(to) / Double(from), stretch = min(1, scale)
    var out = [Float](repeating: 0, count: lines * to * 3)
    for o in 0..<to {
        let centre = (Double(o) + 0.5) / scale - 0.5, reach = 3 / stretch
        let first = max(0, Int((centre - reach).rounded(.up))), last = min(from - 1, Int((centre + reach).rounded(.down)))
        var weights: [Float] = [], total = 0.0
        for i in first...max(first, last) { let w = lanczos((Double(i) - centre) * stretch); weights.append(Float(w)); total += w }
        for k in weights.indices { weights[k] /= Float(total) }
        for line in 0..<lines {
            var r: Float = 0, g: Float = 0, b: Float = 0
            for (k, w) in weights.enumerated() {
                let i = first + k, at = along ? (line * from + i) * 3 : (i * other + line) * 3
                r += w * src[at]; g += w * src[at + 1]; b += w * src[at + 2]
            }
            let put = along ? (line * to + o) * 3 : (o * other + line) * 3
            out[put] = r; out[put + 1] = g; out[put + 2] = b
        }
    }
    return out
}
func part(_ p: Pic, x0: Int, y0: Int, w: Int, h: Int, side: Double) -> Pic {
    let scale = min(1, side / Double(max(w, h))), ow = max(1, Int((Double(w) * scale).rounded())), oh = max(1, Int((Double(h) * scale).rounded()))
    var light = [Float](repeating: 0, count: w * h * 3)
    for y in 0..<h { for x in 0..<w { for c in 0..<3 { light[(y * w + x) * 3 + c] = toLight[Int(p.bytes[((y0 + y) * p.width + x0 + x) * 3 + c])] } } }
    if scale < 1 {
        let wide = resize(light, lines: h, from: w, to: ow, along: true, other: 0)          // h lines of ow
        light = resize(wide, lines: ow, from: h, to: oh, along: false, other: ow)            // ow columns of oh
    }
    return Pic(bytes: light.map(toNumber), width: ow, height: oh)
}
let args = CommandLine.arguments, width = Int(args[1])!, height = Int(args[2])!, name = args[3]
// speed <w> <h> <file.rgb> quick|thorough <noise: share of full light, red green blue> [marker ...]
let thorough = args[4] != "quick", noise = [Double(args[5])!, Double(args[6])!, Double(args[7])!], markers = Set(args.dropFirst(8))
var image = Pic(bytes: [UInt8](try! Data(contentsOf: URL(fileURLWithPath: name))), width: width, height: height)
let block = Int(ProcessInfo.processInfo.environment["BLOCK"] ?? "6")!
let gain = ProcessInfo.processInfo.environment["GAIN"] == "1"
var seed: UInt64 = 88172645463325252 &+ UInt64(ProcessInfo.processInfo.environment["SEED"] ?? "0")! &* 7919
func gauss() -> Double {
    var s = 0.0
    for _ in 0..<12 { seed ^= seed << 13; seed ^= seed >> 7; seed ^= seed << 17; s += Double(seed >> 11) / Double(1 << 53) }
    return s - 6
}
/// Adds noise that is the same over blocks of 6 x 6 pixels, in light, so that a cell's mean keeps most of it.
func noisy(_ p: Pic) -> Pic {
    if noise.allSatisfy({ $0 == 0 }) { return p }
    var out = p
    let bw = p.width / block + 1, bh = p.height / block + 1
    var field = [Float](repeating: 0, count: bw * bh * 3)
    for i in 0..<bw * bh { for c in 0..<3 { field[i * 3 + c] = Float(gauss() * noise[c]) } }
    for y in 0..<p.height { for x in 0..<p.width { for c in 0..<3 {
        let at = (y * p.width + x) * 3 + c
        let l = toLight[Int(p.bytes[at])], e = field[((y / block) * bw + x / block) * 3 + c]
        // GAIN=1: the noise is a share of the light that is there, so black stays black, as it does in a phone's picture.
        out.bytes[at] = toNumber(gain ? l * (1 + e) : l + e)
    } } }
    return out
}
// The noise is in the photograph, before any part is cut from it or made smaller.
image = noisy(image)
// The camera screen's two pictures: a quick look, then, if that did not read, a long look that knows what the first ended in.
var total = 0.0
var failed: [Dense.Miss] = []
for (number, thorough) in [(1, false), (2, true)] {
    var cutting = 0.0, cuts = 0
    var sides: [Int] = []
    let began = Date()
    var said = "", done = false
    do throws(Dense.Miss) {
        let read = try Dense.reading(width: Double(width), height: Double(height), thorough: thorough, markers: markers, failed: failed) { box, side in
            let x0 = max(0, Int(box.x)), y0 = max(0, Int(box.y)), w = min(image.width - x0, Int(box.width)), h = min(image.height - y0, Int(box.height))
            let t = Date(); let p = part(image, x0: x0, y0: y0, w: w, h: h, side: side)
            sides.append(Int(side))
            cutting += Date().timeIntervalSince(t); cuts += 1
            return (p.bytes, p.width, p.height)
        }
        said = "ok S\(number)-\(read.look.code)"; done = true
    } catch {
        said = "MISS \(error.code)"
        failed = [error]
    }
    let all = Date().timeIntervalSince(began)
    total += all - cutting
    print(" ", name.split(separator: "/").last!, "picture", number, said, String(format: "| reader %.2fs (and %.2fs in %d stand-in cuts)", all - cutting, cutting, cuts), "looks", sides.dropFirst().map(String.init).joined(separator: ","))
    if done { break }
}
print(String(format: "  reading in all %.2fs", total))
