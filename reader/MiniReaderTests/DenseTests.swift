import Foundation
import Testing
@testable import MiniReader

/// Dense codes: the reader in `Dense.swift` against a code made by `tools/dense.js`.
struct DenseTests {
    /// A 48-cell code from the tool (6 bits a cell, rate 4/32): the colour of every cell, row by row.
    static let cells = Data(base64Encoded: """
AAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAA
AAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAA
AAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAA
AAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAA////AAAA////AAAA////AAAA////AAAA////AAAA////AAAA////AAAA////AAAA////AAAA////AAAA////
AAAA////AAAA////AAAA////AAAA////AAAA////AAAA////AAAA////AAAA////AAAA////AAAA////AAAA////AAAAAAAAAAAAAAAA////AAAA////AAAA
////////AAAAAAAA////AAAA////AAAA////////AAAAAAAA////AAAA////AAAA////AAAA////AAAA////AAAA////AAAA////AAAA////AAAA////AAAA
////AAAA////AAAA////AAAA////AAAA////AAAAAAAAAAAAAAAAAAAAAAAA////Vf9VAABVVf//VVX/AP//Vf8A/wD/qqqqqv+q//9VVaqqVQBVqgD/qlWq
/1X//6qqVVUAVVUA/wD/qgD/VQBVVaoAqlVVAFWqAP+qVVVVqv8AqlX/qlUAVQCqVQCqqv9VqgD/qqqqVQBV//8AVf//AFUAVar/VVUAAAAA////AAAAAAAA
AAAAAAAA////AAAAVQD/////qqpVVQD/VQAAAFWqAP+qVVVVqqqqAFUA/6oAqv9VVf8AVVUAqgCqAP+q/6qqVVX/AP///wD/AKr//1VVAAAAqv8AAFWqAACq
AAAAAFX/qlWqqlX//1VVAAAAAFWq/1WqAKr/AFX///+qAFVV/6qqAFVV////AAAAAAAAAAAAAAAAAAAAAAAAAAAAAP//qv9V/6pVAP//qqpVAFWq/1Wq/wCq
AAAAAAAA/wD//6oAVf9V//8AVaqqVQD/VQCq/wAAqgAA/wBVqgBV/6r/VaoAAFVV/wCqqqpV/wAAqlVVAP9VqgCqVQCqqqoAVaoAVf8A/1X/Var/AAAAVVWq
qv9V//9VAAAA////AAAAAAAAAAAAAAAA/////////1WqAP+qAFWqVVX/qv//qlUAqqpVAP8A/wCq//8AVVX/Vf//VVVVAKr/VQD//1UAqv+qqlX/////AKr/
/1UA/6oA////AKoAVf+qqlX/AKr/AKpVVVX//1WqqlUA/wD/qqoAVapVAFUA//9VAKqq/6r/VapVVVUA////AAAAAAAAAAAAAAAAAAAAAAAA////qqqqVQCq
AP+qVVX///9VAP+qAKpV/1VVAFWqVapV////AFVVqgBVqqoAqgBV/6r/AFX/AP8AAP+qVapV////qqqqqqoAVQBVVf+qqlX/VVWqAABVVQBV//8AAFWq/wCq
/1X/VQCqVQAAAFVVVQCq/1X/VVX/AKqqAAAA////AAAAAAAAAAAAAAAA////AAAAqv//VQCqqv8A/wAAAKr/AFWqVaqq/1UAAFWq/6qqVf+qqgCqAACqVf9V
AAAAVQAAqv9V/1VVAKpVAKoA/1VVqqqqAFUAqgAA//8A/6pVAP+q//8A//+qVf+qAP+qAFWqVar/AFWq/////1X/VaoAAKr/AKqqAFWq////AAAAAAAAAAAA
AAAAAAAAAAAA////qqqqVf9V/1UAAACqqv//VQAA//9V/1VV/6r/qlUAqv+qVf//qv9VqqqqVf+q/1WqqgAAAFX/Vf+q/wAAAKr/AFVVVVUAqgCqAKoAAFWq
AP+qVVUAVQAA/wD/VaqqAP+qVaoA/wCqAABVAKpVqlWqqv//VQBV////AAAA////AAAAAAAAAAAAAAAA////AAAAVVUA/1X/qlX/AFX//wCqqlX/qlUAVQCq
AKoAVQAAqlX/AKqq/6qq/1WqVVX/AP8A/1X//1UAVVX//1WqVaqqAKqq/1UAVf//qgAAqgCqAP//AAD/Vf8A/6oAVVVVAFX//1WqVVUAVVVVAAD/qqr//wAA
qgD/qv9V////AAAAAAAAAAAAAAAAAAAAAAAA////VaqqAFWq/6pVAKqqqgCq/1VVqqoAqv//qqpVAACqVf+q/6pVqqr/qlX/VQBVAABVqlX/VQCqAKqqAP+q
AKqq/1X///9VAFUAVaqqqv+qAAD/Vf+qVVVV//9VqlVVVf+qqv8AVf8AAP//qlWqVQCqAFX/qgD/qgAA////////AAAAAAAAAAAAAAAA////AAAAAP+q/wAA
VQAAqqr//wD/VVVVqgD//wBVqqpVqgCqVQD//6oAAP+qqgD//wBV//+qAFVVqv8AVf//VQCqAAAAqlX/qv+qVQD//1VVqgD//wCqqlX/AFVVVQCq////qgAA
qqr/AACqVf+qVf+qVf//VapVVaoAqlUAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAA/wD//1UAVaoAAP9V/6qqqlVVqqr//6r//////wBVqv8AqqpVqv9VAP9V
/wAAAACqVapV/6r///9VVQBV/1UAVVUAAKqqVVWqqlVVqv9V//+q/1WqqqoAVapVVar/AFX/qlWq/6oAAFVVVf8AAFWqVf9VAKr/VQBVAAAA////AAAAAAAA
AAAAAAAA/////////6qq//9V/6pV/1UA//+qAABVAFX//1X/AFVV//8AAP9V/wBVAP8A/6r/qqr/qv8AVQAAVQBVqlX/VaoAAFX/qgD/qgCq/6oAqqpV/6qq
/6r/qlWqAKpVVVVV/6oAAKpVVaoA//8AqgD/Vf8AVQD/Var//wCq/6oA////AAAAAAAAAAAAAAAAAAAAAAAA////qqoAqgAAqlVV/1WqVVUAVaoAqv///1VV
AP+q//+q//+qVf9VVQBVVar//6r/VVUAAKoA/1WqVVX/qlUA/wD/AP//VaoAVf///1X/AABVqgAAAAD/VQAAVQBVVf8AVf//qlWq/wD/VQAAqqqqAP+qAP//
qlWqAFX/AAAA////AAAAAAAAAAAAAAAA////AAAAqv//VQAAqv+q//+qqgD//1Wq/6qqVQCqAFX/qv8AAKpVVaqqqlVVqv8A/wBV//9VqlVVqgD/qv+qqgAA
Vf+qAKr/qqoA/wBVVVWq/wAAAFWq/6pVqgCqVf8A/wAAAFUAVVVV/1WqVQCqVQAAqqr///8AVf+qqgD/////AAAAAAAAAAAAAAAAAAAAAAAA/////1Wq/wCq
Vf8AqqoAAFUAVaqqAP//qgCqVf+qqv//AP9VVVWqAFX/VVX/Var/Vf8AVQD/Vf8AVVWqqgAAqv+qAP9Vqqr/AP8AAKoAqgD/AFX//1VVqqr/AFWqAP8AVaoA
Vf//AP//qqpVAAD/VVUAqqr/qv//AFWq////////AAAAAAAAAAAAAAAA////AAAAqlX/VVX/Vf9VVar/Vaqq/6pVqqpVAFUA/6qqAKoAAFVV/wCqVVWqqqoA
Vaqq/1UAqqpV//+qqgD/VVUAVQCqqgCqVaqqVVUAqlWqVaoAAKoA/wAAqgCq//8Aqv9Vqv+q/wD/VQAAAP////9V/6pV/1VVVVUAVQBVAAAAAAAAAAAAAAAA
AAAAAAAAAAAAAAAAqgD/AFVVAFVV/6oAqv8AVapVqlX///8A/6oA/wD//1X/qqqqqv+qqqpVVQD//wAAVapV/6r/AFX/AKr/AABVAAAAqv9V/wAA/wD/VQD/
AFX/qgD/qlWqqgBVVaqqVQCqqgAAAFX/AP//qqoAVapVVVX/////VapVAAAA////AAAAAAAAAAAAAAAA////////VVVVqqpVVaoAAP9V/1X/qgCqVaqqAFX/
qgAAAFVVAKpVqgBVVVUAVf+q/wD/VVUAqv+q/6qqqlX/qqqqAFVVqgD/qqr/Vf8AVVUAAFUAVQD//wD/VVVVAKr/qv9V/6oAAACq/wBVqv8Aqqr/VaoAqqqq
VQCqVaqq////AAAAAAAAAAAAAAAAAAAAAAAA/////6pV/1WqqlUAqlVVVaoAVQCq/wD///+q//8AVVX/Vf//AFWqVaoAqlX/VQAAAFWqqgD/Var/AKpV//8A
//8AAFUAVf+qqgBVAFX//6oAVQCqVf//VVVV//8AqgCqVf9VqlX/AACqVQD/AP+qAAAAAAD///8AAAD/AAAA////AAAAAAAAAAAAAAAA////AAAAAFWqqgAA
VVWq/6r/Vf//VVVVqv9V//+qVQAAAKr/qlVVAKr//6pVqv9V//+qqlVVqv8AAFX/qlWqAAD/AABVVar//1X/qv8AAKr/AFX/qqr/qgAAVf9Vqv8AqqoAAFVV
AP+qAP8AVf8Aqv8A////qgD/Vaqq//9V////AAAAAAAAAAAAAAAAAAAAAAAA/////wBV/wD/AKoAqqr/qqr/AAD/AFVVAP+qqlWqAP9VAP9V/wAAqlUAVQAA
Vf//AFX/AFUA/wAA/wAA//8AqlWqAKpVAP+qqv+qqqr/AACq/6oA/wAAAP8A/1VV//////9VqlUAqv8AAP+qAKr///+qqlWq/6pVqgCqAAAA////AAAAAAAA
AAAAAAAA////AAAAqv+q////VQAAqlVVAFWq/6pVAKoAqv//qgCq/wCqVf8AVQCq/wAAAKpVAP//Vf//qlX/qqpVAP8A/1WqVapVAAAA/1UA/6oAVf8AVapV
AKoAVf9VVf+qqlX/AAD/qgD/AP//AP//qlWqAFUA//+qAACqAKpVVQAA////AAAAAAAAAAAAAAAAAAAAAAAA////Vf9V/wCqVQD/VVX/qv+qqlWqqqqqAFWq
Vf9VAFUAqv///1X//1X/VVX/AKpVAAAA/1UAAFWqAAD/VQD/qqpV/6pVqlX/Vf9V/1UA/wBVVar//wCq/1WqVVVVVar/qlVVqv///wAA/wBVVVVVAFVV/6qq
AFUAAKr/////////AAAAAAAAAAAAAAAA////AAAAAAD/AFVVqv9VVQCqVVWqqqr/AKoA/1X/AP////+qqlWqVVWqAP+qqlVVqgD/qlVVqgCq/6r/VaoAVf8A
/1UAAABVAKoAVf//AKqqqgBVqlUAAKoAVf8AAFVVAAAA/wAA/wD/VVUAqv+qqqpVVapVAAD/AAD/qqpVAAAAAAAAAAAAAAAAAAAAAAAAAAAA////VVUAVVX/
/6r/qv8A/6qqqgCqAAAAAP8Aqqr/Vf+q/1Wqqv8AVQD/qqqqqqr/VVUA/1UAAACqAP+q/6qqVQCqAACqVVVVAP+qAAAAAAAAAKpVqqpV/6oAVaqq/1WqVaqq
VaqqVQAA////qlUAAP9V/6pV/1VVVaoAAAAA////AAAAAAAAAAAAAAAA////AAAAAFUAAFVVVQCqqlUAAKoAAKpVVaoAAP9VVaqq/6pV/1VV/wBVAKqq/wD/
qlUAqlUAqlUA/6qqqgBVAFWqVar///+qAFX//1UAAKqqAABVVar//1WqVapVAP+q/6r//6r//wBVVVUA/wCqAFWqVf+qAFVVqgD///9V////AAAAAAAAAAAA
AAAAAAAAAAAA////AKr/AFX/////VQD/qlUAAAAAVf///1VVVQCqqv+q/wBVqqpVAABVqv//VVUA/1UAqlWqVapVVf//AFVVqqr///9VVVX/AFWqqgBV/6qq
/1UA/wAAVVUA/1UAAP8AVf9V/6pV/wCqVQAA/6pVAFWqqgBVAAD/AAD/AAAA////AAAAAAAAAAAAAAAA////AAAAAFX/VQD/VVVVqqqq/1WqAP+qAP9VVQD/
/1UAVf///6qq/6pVqv+q/wCqVf+qVQAAqgCqVapVqqr/qgBVAP9VqlX//6r/Vf///6r/Vf9V//8A/wCqqlWqVQD/Vf//qv8A//8A/1WqqlVV/1VVAKqqqgD/
AP+qVf//////AAAAAAAAAAAAAAAAAAAAAAAA////qgCqqlWqAACqAKqq/////6r/VQBVVVVVVaqq/1WqqqqqAP+qAFX/qlWqqgBVqqr///8A//+qqqoA/wCq
AP8A/wCq//8A/6oAqv+q/6qqqlUA/1VVVVUAAAAA/wCq//9VAFVVAFUA/1Wq/6r//1X/qqr/AP////+q////////AAAAAAAAAAAAAAAA////AAAAqv+qAKpV
qqpV/1VV/1VV/6qqVf9VAAD/qv//qv9VqlWqVVWqqgD/Vf9VVf8A/wCq//9VAFUAVVX//wD/AKr/AKqqqv+q//9VAKpVAAD/AP+q//9VAP+qqqpVAAAA/1VV
Vaqq//9VAAD/qv///wAAVVX//1X/VVUAAAAAAAAAAAAAAAAAAAAAAAAAAAAA////VVWqVaqqqv+qqv//qqqqAABVVQD/qgAAqlUA/6oAAFX/qgD//wBVVVUA
qqpVAP//Vaqq////qgBVqlWqAP+qqqqq/wD/qgAA/1X/qlWqAKoAAAAAVaoAqv9V//+qAFVVqgCq/1VVVQAAqlWqAKoAqv9VVVUAVapVAAAA////AAAAAAAA
AAAAAAAA////AAAAqqqqVVX/AAD/AKpVqv8AAFVVVf+qAP9V/6r/VVWqAKqqAP9Vqv+qqv8AAP///6pVAKpVqv8AAKqqVar/Vf9V/6r/Var/AP+q//+qVQCq
//9V/wAAVVX/AP8A/6r/qlWqqlX/qlVVVf8AqqpVAABVVQCq/6r/AKr/////AAAAAAAAAAAAAAAAAAAAAAAA////AP9Vqv8Aqv+q/wAA/1UAAFUAVQAAVar/
VQCqVf9VAABV/6pVAKqqqlWqAFUA//+qqlUAqv8AqgCqAACq/wAAqgBVqv///1VV/1UAqgAAVQAAVQAAAP//AAD/qv//qqr/Vf//qv+qAKqqqlWqVapVqgCq
/1UAAFVV////////AAAAAAAAAAAAAAAA////AAAAqv+qAP8AVVUAVapVqlVVqlVVAAAAVar/VVVVVaqqqqr/qv9VVQBVAFWqAP//AKoA/wD//wBVVaqqqgD/
VVUAAFWqAKpVqv8AVQCqAACqVf9VAP+qVVUAAAAAVVVV/wD/Var///9VVVVV/1X/////AKqq/6pVAACqAAAAAAAAAAAAAAAAAAAAAAAAAAAA////qv8Aqv+q
/6r/VVVVVQCqVf+qVQCqqqoAVVX/qv///6oAVVX/AKpVAFWqqgBVAABVqlX///8AVQBV/wBVVapVVf+qVf+qqv9VVf8Aqv//AACqVar//6oAVQAAAP9VVQD/
AKqqVf///1Wqqv//VQAAAKoAVVUA/6pV////////AAAAAAAAAAAAAAAA////AAAA/1X/VaqqVQD/qgBVqv//AP+qqqqq/wAAqlVVqlVV/1VVVQCqAKqq/1Wq
Vf//AAAAVaoA/1Wq/6r//6r/AFWqVf+qqlVVqqpVqqpV/6oAqlWqqv8Aqv//qqr/AFX/qv//qlX///+qVQBVAAAAqlX/Vf+q/6qq/6pVAAAAAAAAAAAAAAAA
AAAAAAAAAAAA////qqoA/6qqVQAA/1VV/wD//wD/AP+qVf9Vqqr/Vf////8AAFWqAABVVapVVf+qqv///1VVAKpVqgAAqgCq/6r/VVVVAP//VVWqAKoAAP+q
qv8AqlWqAFX///8AVf9VqqoAAFWqqqpVAACqVVX///9VAP+qqqr/AAAA////////AAAAAAAAAAAAAAAA////AAAAVaoAAKqq//+qVaoAqv//Vf//qv//Vf8A
/6oA/6qqVVWqVQD/qlWqVQCqVVX/qqoAqv9VAFWq//+qqgD/AFUA////qqqqAP9VAFUAVf8AVVWq/1X/qqpV/6r/qv8AqqoAqgAAVf///1WqqqpVqv//AKqq
//9V/1VVAAAAAAAAAAAAAAAAAAAAAAAAAAAA////VaoA/wBVVQCqqqpVqgD//6pVVVWq/wAA/6r/qv9VAAD/Vf///6r//6qqVf//VQD/VVVVVar//1UAVVUA
qv9VqgCqqgBVVf8AAFUAAP8AAP8AAKqq//+q//8AVQCqVf+qVVX/qv///wAAVVUAVar/AP9VqgD/qlVVAAAA////AAAAAAAAAAAAAAAA////AAAAqlVV/wAA
qv8AAP+q/6pVVf+q/////wAA/1VVVar/AAD/qqoAVQBVAKr//6r/VaoAVar/VVWqqqqqVVWqVf///6pVVapVqqqqAFUAAFWqVQAAAAAAVf//Vf////8AqgAA
AFX/AKpVqqoA/1UA/1X/Vf+qqv8A/6qq////AAAAAAAAAAAAAAAAAAAAAAAA////AAAA////AAAA////AAAA////AAAA////AAAA////AAAA////AAAAAAAA
////////AAAA////AAAA////AAAAAAAA////////AAAA////AAAA////AAAAAAAA////////AAAAAAAA////////AAAAAAAA////////AAAA////AAAAAAAA
AAAAAAAA////AAAA////AAAA////AAAA////AAAA////AAAA////AAAA////AAAA////AAAA////AAAA////AAAA////AAAA////AAAA////AAAA////AAAA
////AAAA////AAAA////AAAA////AAAA////AAAA////AAAA////AAAA////AAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAA
AAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAA
AAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAA
AAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAA
""", options: .ignoreUnknownCharacters)!
    static let across = 48
    static let text = "A dense code is not made of QR codes. Bitzy reads this one in its tests."

    /// A perfect picture of the code: `scale` pixels to a cell, white round it, turned `turns` quarter turns.
    static func picture(scale: Int, turns: Int = 0, margin: Int = 4) -> (pixels: [UInt8], side: Int) {
        let side = (across + margin * 2) * scale
        var pixels = [UInt8](repeating: 255, count: side * side * 3)
        for y in 0..<side {
            for x in 0..<side {
                var cx = x / scale - margin, cy = y / scale - margin
                guard cx >= 0, cy >= 0, cx < across, cy < across else { continue }
                for _ in 0..<turns { (cx, cy) = (cy, across - 1 - cx) }
                for c in 0..<3 { pixels[(y * side + x) * 3 + c] = cells[(cy * across + cx) * 3 + c] }
            }
        }
        return (pixels, side)
    }

    @Test func readsACodeFromTheTool() throws {
        let (pixels, side) = Self.picture(scale: 4)
        #expect(String(decoding: try Dense.read(pixels, width: side, height: side), as: UTF8.self) == Self.text)
    }

    @Test func readsItAnyWayUp() throws {
        for turns in 1..<4 {
            let (pixels, side) = Self.picture(scale: 3, turns: turns)
            #expect(String(decoding: try Dense.read(pixels, width: side, height: side), as: UTF8.self) == Self.text)
        }
    }

    @Test func readsFourBytesAPixel() throws {
        let (pixels, side) = Self.picture(scale: 4)
        var wide = [UInt8](repeating: 255, count: side * side * 4)
        for i in 0..<side * side { for c in 0..<3 { wide[i * 4 + c] = pixels[i * 3 + c] } }
        #expect(String(decoding: try Dense.read(wide, width: side, height: side, step: 4), as: UTF8.self) == Self.text)
    }

    @Test func mendsDamage() throws {
        var (pixels, side) = Self.picture(scale: 4)
        // A grey smear across the middle of the data, and every pixel dimmed.
        for y in side / 2..<side / 2 + 12 { for x in side / 4..<side * 3 / 4 { for c in 0..<3 { pixels[(y * side + x) * 3 + c] = 128 } } }
        for i in pixels.indices { pixels[i] = UInt8(Double(pixels[i]) * 0.8 + 20) }
        #expect(String(decoding: try Dense.read(pixels, width: side, height: side), as: UTF8.self) == Self.text)
    }

    @Test func refusesWhatItCannotRead() {
        var (pixels, side) = Self.picture(scale: 4)
        #expect(throws: Dense.Miss.noCode) { try Dense.read([UInt8](repeating: 255, count: 300 * 300 * 3), width: 300, height: 300) }
        // The frame is whole, and everything inside it is one grey.
        let from = 8 * 4, to = side - 8 * 4
        for y in from..<to { for x in from..<to { for c in 0..<3 { pixels[(y * side + x) * 3 + c] = 128 } } }
        do {
            _ = try Dense.read(pixels, width: side, height: side)
            #expect(Bool(false), "a grey square read as a code")
        } catch {
            // The frame was found and measured, and the code says so.
            #expect(error.stage != .noCode)
            #expect(error.across == Self.across)
            #expect(error.pixels == 4)
            #expect(error.code.hasPrefix("D\(error.stage.rawValue)-\(Self.across)-4"))
        }
    }

    @Test func missCodes() {
        #expect(Dense.Miss.noCode.code == "D1")
        #expect(Dense.Miss(stage: .noHeader, across: 117, pixels: 6).code == "D2-117-6")
        #expect(Dense.Miss(stage: .unreadable, across: 117, pixels: 6, m: 1, r: 20, scatter: [12, 15, 30]).code == "D3-117-6-120-12-15-30")
        #expect(Dense.Miss(stage: .unreadable, across: 185, pixels: 9, m: 3, r: 7, scatter: [40, 41, 42]).code == "D3-185-9-307-40-41-42")
        let sharp = Dense.Miss(stage: .unreadable, scatter: [10, 10, 10]), soft = Dense.Miss(stage: .unreadable, scatter: [30, 30, 30])
        #expect(sharp.tellsMore(than: soft))
        #expect(soft.tellsMore(than: .noCode))
    }

    @Test func sameNumbersAsTheTool() {
        var random = Dense.Random(12345)
        #expect([random.next(), random.next(), random.next()] == [3336926330, 1697253807, 2816511904])
        var other = Dense.Random(7)
        #expect(other.below(1000) == 0)
        #expect(Dense.crc32(Array("123456789".utf8)) == 0xCBF4_3926)
        #expect(Dense.crc16(Array("123456789".utf8)) == 0x29B1)
        let plan = Dense.Plan(n: 177, m: 3, r: 28)
        #expect(plan.capacity == 28842)
        #expect(plan.bits == 263736)
        #expect(Array(plan.pilotLevels.prefix(6)) == [2, 7, 3, 0, 7, 7])
        #expect(Array(plan.order.prefix(4)) == [161951, 114340, 151492, 192642])
        #expect(Array(plan.flips.prefix(8)) == [1, 1, 0, 1, 1, 1, 0, 0])
    }

    @Test func errorCorrectingCodeMatchesTheTool() {
        let code = Dense.Code(bits: 1200, message: 600)
        #expect(Array(code.of.prefix(6)) == [150, 112, 441, 14, 466, 485])
        // A word with a few bits wrong, and not very sure of any, comes back right.
        var word = [UInt8](repeating: 0, count: 1200)
        for k in stride(from: 0, to: 600, by: 7) { word[k] = 1 }
        word = code.encoded(word)
        var sure = word.map { Float($0 == 0 ? 2 : -2) }
        for j in stride(from: 5, to: 1200, by: 53) { sure[j] = -sure[j] }
        let found = code.decoded(sure)
        #expect(found.ok)
        #expect(found.bits == word)
    }
}
