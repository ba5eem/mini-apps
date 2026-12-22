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

    /// A 78-cell code with a marker in its middle (9 bits a cell, rate 4/32).
    static let marked = Data(base64Encoded: """
AAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAA
AAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAA
AAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAA
AAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAA
AAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAA
AAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAA////AAAA////AAAA////AAAA////AAAA////AAAA////AAAA////AAAA////AAAA////AAAA////AAAA////
AAAA////AAAA////AAAA////AAAA////AAAA////AAAA////AAAA////AAAA////AAAA////AAAA////AAAA////AAAA////AAAA////AAAA////AAAA////
AAAA////AAAA////AAAA////AAAA////AAAA////AAAA////AAAA////AAAA////AAAA////AAAA////AAAA////AAAAAAAAAAAAAAAA////AAAA////AAAA
////////AAAA////AAAAAAAA////AAAA////////AAAAAAAA////AAAA////////AAAAAAAA////AAAA////AAAA////AAAA////AAAA////AAAA////AAAA
////AAAA////AAAA////AAAA////AAAA////AAAA////AAAA////AAAA////AAAA////////AAAA////AAAAAAAA////AAAA////AAAA////////AAAA////
AAAAAAAA////AAAA////AAAA////AAAA////AAAAAAAAAAAAAAAAAAAAAAAA////Sf9tAP9tSbYAkpK2AP//29u2ACRt2ySStv+2JCQASZIA2wDbtgD//222
tkkkbf8kbUkA//8AbQAASUkASQBttrbbAP+SJNuSAP+SSQD/20mSAABttm0AkknbJNv/bZIAtiTbJCRt/wDb/yTbSf//AAC2ANttkm2StpK2AEkkJAAkbdsA
//9J/23//9ttbQCSAEm2JG2SJJKSbdvbkgBtJG22tgBJAP//AG3bkiQkbUn/AJK2////ttskAG0AJNsAbduSJG1ttttJtkltSQBJkraSAAAA////AAAAAAAA
AAAAAAAA////AAAA20nb2wAAbZJJ/9sAbUnb221JSf9tAElt/9tttrZJbSSSSW22JG2SbbYAtv8Akkm2/7a2ACRt2wCSbbYk2wBJ/yRJ/5IkkpLb223/tm1J
bW1ttkm2tpIk27b/kiRt/9sAJABJkrYASdttAADbbQDbkv9tJJIAbdtJ/23bkrZt25L///8kSW1tSf9JAG0kJP8ktttJbQD/ANtttm3///8ASQD/ttu2kiQA
km0A/yS2AAC2JCT/krb/traS2/8kbUltkpLbbUnbACTbtiT/Sdsk/9sk////AAAAAAAAAAAAAAAAAAAAAAAAAAAAtgAASbb/29v/JLZJbSSSJP9tkpIAJP+2
bdskSdskALYkAG2SttsAJNv/bW0kACSStrYk29skACS2JCQAANu220ltJP8kbSTbJLZtktu2/wBt29tJSbYk25K2kpL/ktv/20ltbdv/km3/tgDbJAAAbZJt
/wAkAEkkkpKS20nbkpLbtm2StgBtkrb///9tJNskJNskSUnbbf8kSZK2JCRtktvbbf9JJEkkbSRt20m2tm3bJNvbJCRJSZIkSZIk2wAASQBt/wC22yQASSRt
ALZtAG3/////////AAAAAAAAAAAAAAAA////////kv8AkpL/JP8kJCSStgCS/0mStrZJbZJJAJKSSW3/JCQk27Zt/yS2SbYkAACS25IkJEnbkiT/25KSJJK2
SbYk/9sAACRJ/20kALa2JNskJEm2tv8k/0kAbf+SbbZJkiRJAP9JtgAk/7Yk2222tm3bAEmSSdvbbZL/trYA/yTbSQCS29u2/7YASQCSkrbbJAAk/yQktgBJ
bQCS/9u2ktskJLbbSUnbJEmS29u2tgBtJLYkAG0kSbZtbQBtktv/JP9J2/9tkrbb//+2kiSS221tbQBJAAAAAAAAAAAAAAAAAAAAAAAAAAAA////223/2wD/
SQAAJG1tbQCSkpJt/5LbACRtbZKSbf9Jtv9tSQD/tiS2AADbSdvb2/8AkrZJSW3//9u2/5L/trb/ttv/JP+SSf8Akm3/SduSttuSAJL/JLa2JLZJtm3bAG1J
bbaStgBJkklt/0ltSW1J2wAAktsAbbYktv8k27aSJADbtrYkSSSStm3bkklttrb/krYk/7Yk/22SSZIkbW0AbST/JG1tSZJJANuStkkAbZIkbf/bSQBJJCQA
kttJkpJtJLYkJNu2kpJt/20A2wD/tv9tAAAA////AAAAAAAAAAAAAAAA////AAAA/wBJbdu2tra2/9tJttsA20lttpJt29v/bbYA/5IAtv8k2/8Atm22SUn/
bf8kJNvbbUlJSf9tSbYASdv//7YAAP+22yT/JLa2AJIAkkmSALZt/wD/tv+2SUlJ25LbtrYkkgAAJCQkbZJtbf8A2yRJkm0A/21tJLYA/7a2JCQk27Zttv9J
25JJSUmSAG3/ALYktrZttrYkbSSSSQDbkkkA///bJAC2tkmSbf/bkv8AAJL//23/ACQk222SJABJ/23bAEnb29sA/yQkSdv/JG1JbSQk////AAAAAAAAAAAA
AAAAAAAAAAAAAAAASSS2bSSSAElt//+2AG3bACTbbbbbtpIkbZKSAG1tAJIk/5IkbSTb/9sktiT/bduSkpIkSW1Jbba2tpKS25Jtttu2221ttpIA25Lbbba2
AJLbJG3///8kJG3/SST/222227ZtJG0A220kbQDbSZIAJJIAbUkAbUmSSZIkSduS/0lJkrZtkv9J2///kklJ27b/AAD/kpIk223/AADbSf/b2yT/SSQkktu2
JP+2bZKSbbaSAJIkAEnbJP/bJG3bbUnbSbZt/wBtkkkkkttttiRJkkkkAAAA////AAAAAAAAAAAAAAAA////////29sAtrZJ/21JbdvbbbYAJEm2JCSS2wBt
kttt2///Sf/bJP9JtgAAAP+2SbaSbZK2/7aS221tkm3btgDbANvbkkn//23bkgDbACRJ/9ttkm22bf//20lJtv+2Sf8ASQCStpKSbbZttm0k/0mSkgBJ/9sA
trZJtv+SkgC2/0kA/5JJJEmS2yT/trYk/0n/bUnbSQD/ANu2JP+2kkkk/5IAtrYkttu2bSTbSQD/kgBtAJIASZK2/7b/kkn/JNtJtgCSttuSttttAG1tANvb
JCTbSW3b////AAAAAAAAAAAAAAAAAAAAAAAA////223btkkkkiQkACRJbQAkkrZJkgDbACT/tkm22yRJbbYAJG3bAP+Stv//JG1Jkm0AkgDb2yRJtgAA////
tv8A/7bbkrbb221t27Yk29skbdvb/0mStv+SJLZJkgAAAG1JbbZJtm0A29u220n/JCRJtpIAJACS///b/wD/bUkAtpL/tklJkkm2/wCSbbZtSSRtkgAkktsA
Sdu2bUn/bbZt25LbbbYA/wBt2yRJbdskJJJJtrZtkpLb20lJtklJ/yT/tm2S25IAJJIAttsAkkkAkv8AAAAA////AAAAAAAAAAAAAAAA////AAAA/9vbbdtJ
SSS2tttJAP+SbW0kSSQkttu2bW1ttm3/AP//2///AJIAAP8Abf8k/0lJACT/Sf8A/wDbkm22Sf//SSQAkrbb25KSSbbb/0m2/wC2/21JSUm2bZLbJAAASf//
tiRtJNvbkv+SktskkpIA25JJtgBJbUlJkrbbbba2kkltbUnbbW0kbUkASQC2SbYAbZJJSSQk/yTb/20k/9ttJP+StpL/SQC2AJKSJP+2krbbtkkkkv//JCQk
2wAk/21tbZIk25LbANuS/0lJACT/2wBJ////AAAAAAAAAAAAAAAAAAAAAAAA////kiRJAJIkkv//JG1JkiQASW22JCQkbf9ttrbbJJLbJG1JJP+SkgD///9t
SbaS/5KS20kk/wBJSdvbbf9JtrYktgBtJP////8AJP//JADbtgBJkgD/JP+S2/9t20nbtm1JSUmSktsktiTbbUnbJEkA29uSkkkkSdsAAABtALb/krYAtrYk
SZK2AEkAAG22AG22SW0kbSRtkiQkbUltJCRtAP//kgAk/7aSkgD/tpJJbdttJEn/JP/bAP+SkiT/kgBJJP+S20kA2yRJbZIA/wAk//+2AAAA////AAAAAAAA
AAAAAAAA////AAAA/wDb/20AbZLbbdv/tgAAtpKSSdvbtm0k2wBttpJJAJK2ttsASdsA222SbdsAAEnbkkm2/wDbSUm2JG0kANvbtm1t25JJkklt27b/AAAk
bbYk/0lttm3bANuSkm3bJCRtAP/btv+22/+Skv9JkrYktv//bSTbkkkk2//bACTbtv///9u2SSS2krbbkgBtSW1J/5Lb/23/222SJAD/JEm2SW3bkgDbJG0A
SSRtkraSkiT/29v/2yRJttu227YA/yQA/21t/21JkiRt27a2/0lJJAAk////AAAAAAAAAAAAAAAAAAAAAAAA////AG0AbZKSANuStgAAkm22223/27b/bf+S
krbb25L/20lJAG2SJNsAAP9JSUkktm3/tkkkJCTbtpJJtm3b/9uSJEkkbbb/JEn/SW0A29tttkkkANvb/5K2tkn/Sf8AbUm2krb/AP9JtpJttkm2bST/JJIk
bZLb/0lJ/20kkiTbJNv/AJJJbSSStgC2bdsAtiSSJAAk27b/AG1JAJJt27YASUm2bUlJbQDbbba2/0mSbUlttgAkANtJ/0ltACRJ/22SkiS2kiT/trZJJG3b
2///trYk////////AAAAAAAAAAAAAAAA////AAAA/wD/kiT//0n/kpIk27ZJSbb/SW2Skkm225JJ2wBtbf8kACT/AP8kbdttJG1tJP/bAJIAtiQAtpIkSSRt
/0kk/7a2ktttJG0A/wC22wBJ/21tJJLbtrZJ/9tJAElJJG1t/5IASf+SttsA/0nb/7YA2222JP8kAP+22/+S/21tJABJJG3b2wCStraSbbZt/20kbSQkAP8k
Sf8AJG1tJNsAJAD/SUltSSSSJJJJ/0m2ACT/AAD/tm0kJP8kbdsASZK2bW0A29vbtgBt2/9JkpL/bZL/AAAAAAAAAAAAAAAAAAAAAAAAAAAA/////21JSW22
/7bb27b/bW3/Sdttkm3bJAAA25KSJEkAbf9tkrb/27aSbW1JAP//bZK2bf8A27aSbf9t/yS2ALb//9ttAJIAtgBt/yRJ/yQkbbbbbSRJANttJJL/Sba2SUmS
bQCStgBtbSQk/7bbtkkAJElJ27ZJSQD/JG2S/5IkbZIkbf/b/23/bW2SAP9tkiQkkrZtJG22bbaSJNskACRt29u227YkJEn/trYk/5JJSUkASSQAANuSJG22
///bkrZtALYAtrYk/21t/0lJALbbbf8AAAAA////AAAAAAAAAAAAAAAA////AAAASZJt/wD/AP8A/yRttpJt2yRtJLa2tv+S/9sAkpIA/0mSbSQkttuSkv8k
tpKS/yRtAACSbZLbktsAtm1tJG1tkklJ25K2220A///btttJ27YAbf+229ttkm3bkknbSdskSSRtbbbbkgC2/yQA2yS2JJJJbZLb2yT/kkm2/wBtkrYA/0kk
JAAAbdtJSbbbAJJJSST/bQDbAG0kbf9J/5JJbUkkSW2StpLbAEm2ANtttv8kkgBJ/5Ik27a2/23bJEm2ACTbJEnbbUkA/0kAbf/b/yRJ////AAAAAAAAAAAA
AAAAAAAAAAAAAAAASZKS2yS2Sf+Stm3bJG3/223b2yQAAAD//9sktkn//wAk/0ltJNsktm2SbQCSkm0kkv+22/+2/0m2JElJSW0ktiSS2wBJ29uSAG1JbbZJ
25K2kpJJ20n/AP/btpKStkkAJP9J//+S////ANsk220AbQBJ27ZtkpIASQC2AJJJAEmSANv/AJK2tpK2/7bbtv8kkm0AtpIk20m2SZLb/wAA//9tbbbb2/9t
/20k/wBJJAAktpLbAP//SUn/kiTbALYkSf///7b//wBttm22bbZtbQBt////////AAAAAAAAAAAAAAAA////////SdsAbSQkbba2AJJJJJL/krYASW3bttuS
SduSSdu2bduSACQkbQAAJCQkkm0kJP8k2yQAbQD/27b/AG0kbdv//5Lb/9sASZLbSbb/trbbtgCSSUnb27b//wBt/yQAtkkASbYAbW1tbUm2SQBJALaSbQAk
20nbSf9J/7Ztbf+2tknb221tSW1J//+2JCQAkm3b//+2JEmSALaS2/+225L/trYk//8kbQD/20mStpIAkv+225L/AABtbUkASUmSbba2bSSSJP8AtrZJ/yTb
223/tiRtAAAAAAAAAAAAAAAAAAAAAAAAAAAA////Sbbb/20k2wAktm3/JABttiRJJG1J/7aS25Lb/9v/JAAAkrYA25KSkgBtkiRJktuSbbZtJNvbSbZtJP+2
2//bkpJt29v/JLZJtrbb/5IAANsA/0n/SZK2tm0ASUm2JP+2ttsAbUn/tgDbtpKS//+SAG22/5L/SUkktiT/krZJALb/bbbbbSQkSba2ANv/ANu2ACRJtkkA
/yQAkgBJSdv/220kJP/b/wAk/5Lbkv//bba2tkkkALZtAJKSbbbbktvbtpIAbQC229uSAJIk27aSJNttAAAA////AAAAAAAAAAAAAAAA////AAAA/22S/0kA
JCTb20m2ANuStv8Abf8ASZJt29skttu2km2SACS2223/JAD/SdttJJLbAABt2ySS2yRJSZJt/yRJkv8A/wD//5L/SW0kJJJtSW22AP9JtklJSW22/9ttJCSS
JJKSAG0kbSSSSUnbkv8kbST/ttttAElJJADbSbb/km1JbW0AJG22AJKSbZIAbW0AkiQASUlJJG3/bQAkkkkkkm1tAJIAbbZt/20kJG1t2ySSANu2kiQAJLYA
SST/AG3/AG0kSZL/SW22SdtJbZK2trZt////AAAAAAAAAAAAAAAAAAAAAAAA////tpIkbZJJtpIA2/8k2wDbSZKS/23b29sktrbbJEkkJCT/JCTbAABJAP+S
/0nbAG2S20lJAG1tJLZtACS2/7b/AJK2/9v/AAAAJLYk/9uS/9u2bQD/JEn/AG2S/23/bSS2AEmSSW1tkraS29u2//9JJEm2JADbSbZJtpLbANtt/9uS27ZJ
tv9tSQD/JG1JSW0kACRJJG0AJNttSZIk/0lJANuS2/9tbQC2JAC2Sdv/trbbbUltAEnb2yS22wBJtkltkiRJ25K2/9sktm0kkv+SbSRJAAAA////AAAAAAAA
AAAAAAAA////AAAAJJLb/7YkAEnb2yS2tgAkSW2225JJ/0ltkiT/bW2StiS220mSJJJJkiRtJElJJCS2SZLb29u2ANsAkm2S/21J////////////////////
////////////////////////////////////////////////////////////////////////////////////////JJIkSZIAbSQA/9sA/yQktgDbALb/bf8A
bbb/bW22/yRt2222bQBJ223/kpK2JElJ2wAkbUnb/9ttANu229tJANsk////AAAAAAAAAAAAAAAAAAAAAAAA////ANu2bf+SALZJACRJAP+2tpJtJG22/9sA
JJIk/yT/JACS27b//5JJJP8AbQCSSW22tm1Jtm0Akrbb221JkgDb////////////////////////////////////////////////////////////////////
////////////////////////////////////////km1tJG1JAJK2/5LbbW3//ySStrYk/23b2/9tAJJJ27aSALYA//8AJLYAbQAk//9t20ltkrYkbQDb////
AEnbbbb/////////AAAAAAAAAAAAAAAA////AAAAkiRJkknb/9skSUlt29tJ/yRtJG0AANu2SZIktpK2tv9JAEmS27aSJLZtAEmS2yTb/yTbbZLb/9sAbUlt
AJJJ////////////////////////////////////////////////////////////////////////////////////////////////////////////AAAkAG3b
SUltbba2ANuSSQDbkv8kAJIkkkkAtkkk25IkALbb25K225JJACQAJLa2trb/kklJSW1Jttv/JAAAbf+2AAAAAAAAAAAAAAAAAAAAAAAAAAAA////25Jtkm22
JEnbbbaSSQCSktv//5K2SSSSJLZJ220kSduS/21tJNtJJLYktkkAtiRJtrYAbdttktv/tgAkbW22////////////AAAAAAAAAAAAAAAAAAAAAAAAAAAA////
////////////AAAA////////AAAAAAAAAAAAAAAAAAAAAAAAAAAA////////////JG1tbSRtbdvb/yRttra2tgCS/20AAADbAElJtkm2SQAA20kASSSSbbYA
223b2yQAtgCStv8kbdsASdsA2wCS/5JJAAAA////AAAAAAAAAAAAAAAA////AAAAtm3bkgAk2/8k/5LbtiRtJNsk2/9J/wAk2yQAkgDbSZIk20ltANtJ/wBJ
/9tJtm22//9tkraSbSS2ANu2Sdvb////////////AAAA////////////////////AAAA////////AAAA////////AAAA////AAAA////////////////////
AAAA////////////JG1tAJJtSduS2yRtkm1JtrZJ2yS2tkn/20n/bQBtbf/////bSf9JktvbACS2JJL/SZIASUkkJP//2wD/km2SbUlt////AAAAAAAAAAAA
AAAAAAAAAAAA////JAC2tv+SbbaStgAAJAAkACSStv/bSbYkkm1JtpJt/ySSSba2bdtJSf/b/wAkJAAAtiRt/7YA/7YkALaS//9t////////////AAAA////
AAAAAAAAAAAA////AAAA////AAAA////////AAAA////////AAAA////AAAAAAAAAAAA////AAAA/////////////ySSkm3/2wDbJEkk/wBt2yRtbQAkSUn/
tm0Akv+2JEnb2wAkJLb/AAAAkm0A2yT/27a227ZJANsk2yTbAG0kkm0AAAAA////AAAAAAAAAAAAAAAA////AAAAANvb/7a2tkn/ANv/kra2SQBJAG1tSQDb
ttttbW1JbbYkAAC2JG0AJJLb2wAktkkAbZK2JG0Abf8k2//bAJIA////////////AAAA////AAAAAAAAAAAA////AAAA////AAAA////////////AAAA////
AAAA////AAAAAAAAAAAA////AAAA/////////////5K2bW22bf9JbQBt/5L/AJK2JCQAAG22/5KSbZKStpIk20m2bbZt/yRtbf/bSdtJAElJ/21tbW3/bdsA
tpIAJP9J////AAAAAAAAAAAAAAAAAAAAAAAAAAAA29vbtrYA29sA223/AADbAJK2AEn/kv+S2wBJtpKSkrYAbUkk/7b/bUnbkpKSAEm2bZJttra2bdtJkpL/
AP/b////////////AAAA////AAAAAAAAAAAA////AAAA////AAAAAAAA////////AAAA////AAAA////AAAAAAAAAAAA////AAAA////////////kv8A221t
tiQAAG3/km3bSdtJkgBJbUlJbUm2AP+SbbaSbZIk/wBJ//9Jktv////btra2/5K220kk20m2AJKS29sk////////AAAAAAAAAAAAAAAA/////////9sAJAAk
AP8k222StiS2trbbSdv//wC2JLZttknbSUlJSbaSbUnbkiQkkiQkSUn/tgD//222/7bbAG1J2wC2////////////AAAA////////////////////AAAA////
AAAAAAAAAAAAAAAA////////AAAA////////////////////AAAA////////////25KSJCQk25L/2yRJSUlJ223//9u2AAAktgCS/20AtpK2AABt//9JJNsA
/wDbtkltJNtJALYAbf+SANvb/0nbbSRJAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAkkkkACTbANsA/yRt/yRt2/9Jtrbb/7bbAG3bJEnb2wDb/wDb20lJACSS
SZIASW0A/0m22yTbAG3bbbbbbQBt////////////AAAAAAAAAAAAAAAAAAAAAAAAAAAA////AAAA////AAAA////AAAA////AAAAAAAAAAAAAAAAAAAAAAAA
AAAA////////////JCT/SUkAJJIkttsAttskttsASW3bANttSUn/AG3bJLZJJG22/5Lb/9skkv//JEn/ktuS/9vbAP//trZtJG0kJP+S////////AAAAAAAA
AAAAAAAA////////AEkk/7YA221J2222tv8ktkkktgD/JG22bQCS29uSSUltSQD/Sf/bbQBJbdskACQktm1ttv8ktpIAAG1t223/////////////////////
////////////////////////AAAA////AAAA////////////////////////////////////////////////////tm3/AG3/JG1JtrYkbQAA////tpK2SW22
bf8k2222kpLb/21JSQD//23//yQk/yS2bW3/2/+2ACQktm22tm0kkgDbAAAAAAAAAAAAAAAAAAAAAAAAAAAA////SZKS25LbkrZJ/5JJ/wBtAEn/20m2kpIA
JCTb/9vb27Ztbbb/2///SW1tANv/kra2AP+SbSRttrZtJP+2km0k////////////AAAA////AAAAAAAAAAAAAAAAAAAA////////AAAA////AAAA////////
AAAAAAAAAAAAAAAAAAAA////////////////////kpLbJP8AtiSSkraSbdv/tiQAJG0k/7a2JNsAJCRJANtJtv+2kv//SdvbkgBJ/7aSktskkm0Attu220mS
2/8kbbaSAAAA////AAAAAAAAAAAAAAAA////AAAAkgC2kpKSkrZtJP/bSUltbdsAALaSJEkkbSQk2wBtbbYAkgCS/21J/5L/tpLb/9vbttu2Sdu2kkkktv8k
bUn/////////////////AAAAAAAAAAAA////AAAA////AAAAAAAA////AAAA////AAAA////////AAAAAAAA////////////AAAA/////////////9sAJLYA
kraSJADbkiT/tiT/20n/bW22SbZJtgC2kkmSSbaS/9ttSdsAtkmSbZIAJEm2221tACSSkm1JALa2krbb////AAAAAAAAAAAAAAAAAAAAAAAA/////0ltAG22
SZKSktv/ANuS/7b/SZKSkm3//yTbSUkkSW1JSdu2AJIAbSQkSW0kkm0Attvb20lJ29skAJJtSbYk////////////////////////////////////AAAA////
AAAA////////////AAAA////////AAAA////AAAAAAAAAAAA////////////////tpLbALbbtm0kbdsktm0kbdtttpIk/0m2AP+2tpLbSST/bUltbUmS20lJ
tkn//wCS27bb/0m22yRtbUkA/0nbkpIAAAAA////AAAAAAAAAAAAAAAA////AAAAJJKSSQBt/21tttuS2yRtkpKSbZIktgCSAAAAALYAkm2Skm1tkpIkJLb/
/5IAALZtbW3/SW0kkm22kpIktm3/////////////AAAA////AAAAAAAAAAAAAAAA////////////////////////AAAA////////AAAA////AAAAAAAAAAAA
////////////////AABJkv8k223b/20ktm0k25JJbUnbAAAktiSSbQAkktuSkknbkm22Sf+SJNv/bbaS2/8kJG0AtrYAAP/bkgBJSbbb////AAAAAAAAAAAA
AAAAAAAAAAAA////tpKS2ySSkm2SJG22kgAAkklJSZLbSQD/JLYkkkn/29u2trYAkkkkkgBt25L/bbZJAEnbtv+2/7YAJG2Stm3b////////////AAAAAAAA
////AAAA////////AAAA////AAAAAAAAAAAA////AAAAAAAAAAAAAAAA////////////AAAAAAAA////////////25JJbdtt///bANuSAG0AttuStgAAkiQk
tiQA25L/ANsk/7Yk20lJ/9sAtiQAbbbbSSS2ktskkm0kSUn/25KSSbaS////////AAAAAAAAAAAAAAAA////AAAA29u2//+2JP/b/7aSANu2AEkA20mSkgAk
ACSSACQkSSRtAP+2ANuSbZKSktsASZIkJCTbAG0AJNu2tra2SST/////////////////////////////////////////////AAAAAAAAAAAAAAAA////AAAA
////////AAAAAAAA////////AAAA////////////JJIAALZJJNvbtpIAAAAkACRtJJJJ/5IA220A25JtSdu225JtAP//JNtJALb/ttv/ACSSbduSkgAAtkkA
tv/b/21JAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAA//8kSSRJ2/9JACT/27Yk29vbACSSAP8AAAC2/20A/5KSALZJSZIAJAD/JJIk/21JAP9tJG0AALa2tgCS
25KS////////////AAAAAAAAAAAAAAAAAAAAAAAAAAAA////////////AAAAAAAAAAAAAAAAAAAA////////////////AAAA////////////////bf+220kA
kgCS/7ZtbSSSSUn/SW2Sbf+2/yS2tkn/29tJtm3bSSQA25IA/yRJALa2SduSkiQAbSRtkrYkSST/ALZJAAAA////AAAAAAAAAAAAAAAA/////////wBt/0lJ
SUlJ/0nb223/27b/tiRJbSQkktvb/5LbSSS2tm3/ALYkJElJtiT/27YASduSbf//tv+2JLYkANsk////////////AAAA////////////////////AAAA////
AAAAAAAA////////AAAAAAAAAAAAAAAA////AAAAAAAAAAAAAAAA/////////////9v/bSQkJEn/2///bdsktv//SbZJ/9u2kv//traSkraSJP+Sbf9Jtm3b
2/+S/5JtJLZtAJK2JCQkkrYkSW1tkraS////AAAAAAAAAAAAAAAAAAAAAAAAAAAAttuSbZK2kpLbbSTb/7bbACSSANu2kv+2kklJJG1J/5LbAEm2ttvbJP//
SSQk2/+2/7ZJSZLbJLbb/5JJANsk////////////AAAA////AAAAAAAAAAAA////AAAA////AAAAAAAA////////////////AAAAAAAA////////////AAAA
////////////////JEm2/9tJAP+StkkkJP//ktskAEmSbQD/JEkkJCRJbUkkbW3///8ASW22ANtJ29ttttsAACTbkpIAtv8kkiQAJP9tAAAA////AAAAAAAA
AAAAAAAA////////ANuSbW3b//9t/9uS2wAAbQBtAG22bbaSttsk/ySSSSS2SW3bJABJbW0kAJK2ANtJ2yTbtpJt/9v/kkltbf+S////////////AAAA////
AAAAAAAAAAAA////AAAA////AAAAAAAAAAAA////AAAA////////////AAAA////////////////////////////Sf+2bf+2bbZJANsk/5JJJG3bJNv/kgAk
SZK2221J/9tt2wBt221Jkv8AkrYA/5KSACTb20ltSbZJJABJAElJ20lJ////AAAAAAAAAAAAAAAAAAAAAAAA////SSQk/21tkv//bQBJtkkkkm1ttiQkSW3/
kiS2AG22bZIk/222/23b27ZJtpL/JEltJLYkJLYA///b/wAAbdv/////////////AAAA////AAAAAAAAAAAA////AAAA////AAAA////AAAA////AAAAAAAA
AAAA////////AAAAAAAA/////////////////////0kAALa2kiT/SbYktv+2tkkA/7a2JG0AALb/SSQAANuSJEkA2ySSSW3/JAAkJJL/tkkkAP8ASbZtAAC2
bW3/AADb////////AAAAAAAAAAAAAAAA////AAAAAG0A2/8AkiQA221Jkrbb29tt/0kAkpIkbdsA/5KS/yQA2yS2SQC2JJJJSf9JANuSAAAk27YktpIAkiS2
kgBJ////////////AAAA////////////////////AAAA////////AAAA////AAAA////////////////////AAAAAAAA/////////////////////20kACT/
/9vbbZJttv9t/7Zt2wD/tv8AJJJJSbaSJACSkpLbAEkkSUlJSST/JG0AtpL/bdtJ29tt29tJkra2SUnbAAAAAAAAAAAAAAAAAAAAAAAAAAAA//////+2SZJJ
/9v/Sf9ttknbSW3/JG2SAJK2SbbbbW0ASQAk/wBJ25L/SQD/bZLbACQktrZttknbAJLb2///ANtJ////////////AAAAAAAAAAAAAAAAAAAAAAAAAAAA////
AAAA////AAAAAAAAAAAAAAAA////AAAA////////////AAAA////////////////AAAk29ttkiTbJG2SJG3b/0mSSST/ANuSbdtt2/9J//+Skm1tkknbANsk
tklt/wDbSW1J/7YAkpK2/5JJbbZJ2wCSAAAA////AAAAAAAAAAAAAAAA////AAAA//+SSQBJJP9JSQC2/wBtJG22SduSSZJttv///7YAtiS2ALa22/9JSdsk
bf+S/0m2ttu2JNtJ20ltAG22ACTb////////////////////////////////////////////////////////////////////////////////////////////
////////////////bZJJSduSbZIAJLb/kiRJtgDbbW3/JEn/bf8kJP+2JJL/bf/bkiQAtm1Jbdu2/7YAANskbba2bQDb27YkbQAAkkkA////AAAAAAAAAAAA
AAAAAAAAAAAA////km3/kpKSbf+2JACSkrbb25Lb/wBtbUkkSZLb2wC2SbYAkgAAAEnbbQCSSW2StgAkbQCSkm0ASSSSbSSSkiQA////////////////////
////////////////////////////////////////////////////////////////////////////////////////ttv/ALb/JCRJkgC2/7a2AJJttpJtSUn/
ACQA/22SkklJbduS27a2/yS2SZJtJJIA20ltkgAAJNtJkknb29sk/yRtAAAA////AAAAAAAAAAAAAAAA////AAAA/7bbAEkk/0lJACSSAJJJAP+S27YA29uS
bdskAAAkAEn/SQCSkklJtiRtSW2SJJJtbZIkkv/bbdvbAP+SbZKS////////////////////////////////////////////////////////////////////
////////////////////////////////////////JJK2ANskbSTb/9sAACRttv9JAP9tJP8ASbaSkrZJ2yTb20mS20mSbbaSSZJJJNsktm3/kgAkAEn//5Lb
bW0A27YA////AAAAAAAAAAAAAAAAAAAAAAAA////SQBtktvbAJK2SZK2kv9J2yQk/0kA20m229u227aSALaS/yRttrZJSQC2Sf//kklJkgAktrYAJG3bbf8A
ACRtJG2SJEnbkv+2JCT/ACTbbbb/JEkk2/9JACT/bUmSJAD/JNttAG2StgBttiT/AP+2AG0A2yQkttvbSSRJAJIA25KSSSS2km1Jkv/bbdsk20kk29u2Sdvb
tgDb/0mStraSSQDbtm3btv9JbQAAAJK2SZK225Lb/wAk/9uSktvbJCT/27aS2yTb25JJkm1JSf9JSbYAAAAA////AAAAAAAAAAAAAAAA////AAAA/wBJbUmS
JG0AJEltJJIAJP//traSSUltAJJtkrYAAJKSJNv/kv9JANv/bduSAEltJNtJtiTbkpK220ltkrbbALa2ACSSJP+2JNskbZJtJLZtACS2JCRJ/7ZtAAD//222
kpL/kiRt20m2JEm2kiS2AJIAJP9tJEnbkgCS/9u2/////5JJJG2SJJJJbZL/tgBJSQAASW0kJAAktklt/yQkSba2SUnbSdvbbUkk/21JSdsA/0ltSQAAbf//
bQC2bdttJCS227aSbSTbJCQkAP+2ANvb////AAAAAAAAAAAAAAAAAAAAAAAA////27ZJtrZJtkm2kiRJSf+SbdskAADb2yQAkkltkv/bkv8AkpIkSdv/JG0k
JJIkbUkkkiT/SbZtJP8Akm0AJCRJACRtSQD/bf8A/yRtSSTbJABJALZt//9J/wCSJJJtkv+SbW22bUkkJADbJLbbSba2/9vbJLYkAP//tgCSkiRt//+2/5L/
27ZtJLZJJG0AttvbkrZtJABJ25JtJEmS//8A/wAAbW1JtgAkktskSUnbbW1tANu2bQCStklJJEn/ANv/SZKSSST/AEnbkkn//yQAJCT/AAAA////AAAAAAAA
AAAAAAAA////AAAAJJLb/5LbSSSSbSSSSQBJkkn/SQAAAADbJAAkAEm2/wBJ/9tJJNsk2wAAkv+SJCS2bQAktm1JkrbbkiQkkknbAAAkSW1JSQBJ25Lb/yS2
bdttSQCSkgDbbbZt27aSkiS2JNsk/23/AP8AJCSStkkASQAkkttt25KS/0mSkiRJkpIkSdu22yS2trZtACQA2//btpK2bW0A20n/bba2tv8A20kA/wBJtrYA
25JtttskSQDbAABJ/9skACSStklJ221tAACStkm2/0kAtrYktrYAtiT/////AAAAAAAAAAAAAAAAAAAAAAAA////25L/2wBJkm0AAJIkAJK2AACS2wCSkgBt
kpJJJAC2ACSS/yQk/5IASQAAANuS27b/AP9ttkkkbSS2bbb/SW1J/9tJ/wC2krZJbSQA25KSJNtJAP8A/0ltSZJttgD/20n//0lttrYA///bJABJbba2JLaS
Sdv/ALaSJEltJNu2ALYkSW0kSW3//222bSTb20lt2wD/JNtJJG1J220AtgBtAADb/wAASZIAbW1tJCQAbUmStkmSbf+2JABt2yRtbW3/ANu2SZIkSUn/bZLb
bW3bkrb/AAAA////AAAAAAAAAAAAAAAA////AAAASUmS/5JJAJK2JP/bJEkktgC2bdu2/7b/JNvbSUn/trYA/0mSktu2SUlt2/+2SUn//7a2bdu2bW1JSUn/
ACTb////bbZJ2/+2/5KStkmS2/+SbUkkSSRt27YkSbYAALZt29v/JJIkALaSAJIk223/tiS2kgD/bUkA/0n/2wC2JG0kSdskSf8AAP/btraSAEm2/wAktv+S
Sf+SSf9JbSSSbbYkkv/bbUkA/23/2yQk2yS2SdskSQBJAACS27Yk/0mS2yQk/5LbbQCSJEmSJLb/SQAA////AAAAAAAAAAAAAAAAAAAAAAAA////JJIkJAC2
AG2S/wD/221JJAAk/wAAbW1JALaS2/+SJCTbSbbbJCQASbZttrZt20n//0mSJG1t221JAElJbZJtJLYkJCQA/20AJG2SkraS29tJbW2SkrYAtra2km1ttgBt
kgDb2wBJ2yT/tra2JNtJSduSkv//JNsktm2229sk//9J/0mS/5L//wDbACQk25JtbQDbAEm2bf8A/0n/bQBt/20ktrYAbW2SAJIAtgBtJJKStgBJtm0AtpIA
ACRJbSS2bUmS/9tttm0kSSRJbSTbJG0kAAAA////AAAAAAAAAAAAAAAA////AAAA/7a2/7ZtbQC2ACT//7aSkkm2kiQAtgCSbdtJbUltttv/AP+StkltbduS
tknbAEkkttv/bQBJSW0ktiRtJG2Skm3/SbZtJLYkSdtttpK2bSRJJLYAttsAkpL///+2kiT/tiQAbW1JSST/JP//SZL/SduS2yRt2wC2/22SttvbJLYkSW0k
ACQkJG22bdu2kiS2JNv/kkm2JG2S/ySStiRtJP//bf+2bf8kSdvbbUnbttsk2yT/AP9JkgC22//bkiT/AP///yS2/wCSbUm2tpIkAAAk////AAAAAAAAAAAA
AAAAAAAAAAAA////tkm2krb/Sf8A/0kAJLa2JP/bSf+2/0nbJJL/bUlJtrZt29sktgD/27ZJJG0A/23b/22220mStgC2tv9JSUkAAP//JCQAtrbbSdvbSdtt
kv9J25KStiRtJEkAtrYAJAAAtm1J29v/ktv/kiRttpKSbQAkJP+S29tJSUkk/wCS/wC2SdtJAAC2SQDbJNu2bW0AbSS2AAD//21JtttJkpLbAG1tbbb/2wCS
/yRJ/0kkSW0AbUnbktttbf/btm0kkm2S/wC2bdsA/wC2kv+22/8AJNsAAAAA////AAAAAAAAAAAAAAAA////AAAAbUn/2yTbbbZJ/0kkkpIAkgCStgBJkrb/
JEnbkrZtACRtSQCSkgBJtrZtbf+SSdv/SQBtJP+S29sA/7a2trYAJEm2bdu2/wAkAP+SAEltANttkkmStraS/5JJtv8kSf9JbW3b/20AtpKS29sk25LbAAAA
/wAAAADbtrZJkv9JbbZJ2/+2tpJJ/0kkAG0k20kAbf+2/5Jt221J27YAAABJtgAkALZJ/wC2/0ltAABtACQASW22Sdsk27aSALaSAG2StrZJkv9tALb/bQBt
AEmSkrYA////AAAAAAAAAAAAAAAAAAAAAAAA////km22AJJJtkmS/0m2ttsk221t//8kALYk27bb/20AbQC22yT/220ASSQk2/9JJEltSf8kJNsk//9t2/8k
//+SSSSS29tJSf9tJG3/JCQkAEn/AJJt/9sk//9t2ySStm2S/yTbkknb/9vb29tJJEn/tkm2/7Yk2/8AtkkAAEkAALYASf/b2/9JbQD/tv/bSdv//yQAtiRt
kpIkkgDbALa2AJL/tiT/2yRt29skJP9tAG2SbZLb/9tJbZJJSZJJJG1J222S/20AtgD/bdvbbQC2AG2SAAAA////AAAAAAAAAAAAAAAA////AAAA/20kSbb/
kgAktgAAJG2SktsAALaSkklJtv+2bUn/AP8kAJKSJEkkbW3//wAk/20k2wCSttuStiS225IAbZJJACT//yRtkiS2AJJt/5JJJCRt/7aSJP8ASQAk2yRJANsk
kkn/bdsASQDb/wD/25L/2/+S/5K2ALZJJEnbALZJ2/+S27b//0lJJLaSkv9JJEmSbf8AbbZJJP+S2/+StkkAbQAAtgBJJAD//wAkSZLb/yQkkpK2AJKSbUm2
bf9ttm3bSbYkttv/25L/29ttSba2ANvb////AAAAAAAAAAAAAAAAAAAAAAAA////tpIAkgC2kkkkAP9t/9ttkiQAbf///yQAtgCSSUkAkv9t/5IA223btkm2
2wBtJAAkSUm2bf+SACT/tgAk/7a2/yS2SQD/SZLbkgC2km1J20m2tpK2bbaSJAC2/7YkJNsAbf9tbSQkkklJJG2SAG3bttvb/9v/JABJSSRtkm22kv8Atrb/
SbbbbUkkJEn/AABJtm22JG0AJLYASQD/tpLbJNttAJJJSQBtkv9J20lJkm2S222SbUmSALb/bZLb/9u2bQDbbba2SSS225JtJEmS20m2AAAA////AAAAAAAA
AAAAAAAA////AAAAtttJtklJtm3/bdv/ACS2kkkktiT/tgC2kiSStkm2SQC2tpJJtm1t2wDbktuSkra2tpJJJCRt/ySSkrYk220ktkm2bUn/220kANuStv/b
bf9JJG1JtpLb220kkgAkSUlJ20m2ACSSbSRtSbYAAP9Jbf9JSf8A25IAbf///23/29sAbSTbbUn/JCSSACQA/21JkpIASZJtbbYkkm0AJCS2tpJJJADb29vb
AP/btv/b2wAk2yTbSSRJ/9u2tpIA/5K2ACSSJElt/0kk/5Lb/0mSALaS////AAAAAAAAAAAAAAAAAAAAAAAA////tm0kJNtt2wAA/wBt/wAAJG1tkrZJ/9uS
AADbJNuS2/+2JEn/2ySS2wAA/0lJkgDb/0ltALaSkra2///btrZtJG2S/9uSALZJJP/b2//btgBtAG0A/7a2/wBJ2//btttJJNu2SZL/bf8kbQDbJADb/9sA
//+2ttuSJNuSbQDbSdttAJJtJJK2/ySSJJKSkkkkkgAA2/9ttm0AJP+2Sbb//0m2bdtJ2yQAAABtbQAk27ZJ/9vbSf//AAAk/9u2/7a2SW1J/yTbbUltSQBJ
kiS2/9skAAAA////AAAAAAAAAAAAAAAA////AAAAbW22/21Jkm0k2yRttm1tbW1tttsktv+SSUnbtiRJJLYAbbaSAJL/SdvbALYk220A25K2JCQAkiSSACT/
/5JJJCT/JJJJ/7ZJktv/AAAk//+SSQDb2wD/JACSkgD/AG0k2wC2tiT/220kANuSSQAAkgBJ2yRJ/0n/ACRt/5KS25Lb2/8k2/9t//+2SbZJAABtSbYkANvb
2wCS/5L//5L/2/+2bZIASdtt25K2km3/kv8kSQBJ/wBJtgDb/21tttsA/yTbkgCS/0lJSUm2ACRtAEnb////AAAAAAAAAAAAAAAAAAAAAAAA////tpL/SSQA
bSTbtgC2SZIk25Lb/yTbAP//AG1tbQBtSUmS///bJP8AACQkJG22AABtbZK2Sf8AtgCSAG2StiSS/yRJ/0nbkkltbUltAElJJCQkSW0ktm0AbQD/tiRJbUn/
20kktm0kAEnbANskANvbbf/bSf8k/9uSbQD/JJJJtm3/tv9tANuSkpK2tkn//20kkm22kgC2kiQASSTbbUltkm3bSf//2yQAbQDbkttJAEm2ALb/JG1J20n/
kpK2JCRJ20n/221J/0kAbZK2bUlJSbaSAAAA////AAAAAAAAAAAAAAAA////AAAA2wD/SUmS2wC220mStpKS221JbSTbAP8kJNsAJNsktv9ttkkAJP8k20lJ
SQBJSZK2kv8kSdv/km22kpK2km1tJG2S2yRJtgDbSSRtJG1JkiSS2/+227b/JLZJ/20ASUltJG1tAEm2/yTbJP+Stkkkkkn/JJLb/20kAP+2tm2220m2/wDb
/wC2tra227YA29v/tpIkSdtt20kkAElJbUmSJCTb2ySS/wCSSQDbkgAkJJJJkrYkJEkAkrYk29u2ALbb2wBt27ZtALaS//9t/20AAG0k////AAAAAAAAAAAA
AAAAAAAAAAAA////bQBJtknbbSRJSSQAbW1tAABJ220ASZJJbdv/bf9JJG0kJLYAkpIkkiQAtgD/SbYkbdtt2wC2SZK2JACStgAASW3/ktuSkpJttm3/krYA
220ASdsAANtttv+Sbf9Jttv//5KSbSSSJG22//+SAAAAttu2kv8AJCRtAP9t/wCStiQA2wD/AEn/AEmS//+2krb/ACS2/ySSJNtJ29v/krYkkgD/tv9J/wAA
kiRt27b/2wBJtpK2bbYk25K2Sf9JkiS2AP9tkrYk20m2tv9t/9u2tv8AAAAA////AAAAAAAAAAAAAAAA////AAAA/9uSbf9JSUmSkkmS/7aSALbbtv+SSQAk
bZKS2/9J2wBttiT/2yRttgC2JJJtkgD//0mSbSRJSUkAJABttrYAktuSSf//tm1ttm2SSQD//5K2kiQk/9u2JCQk220k2yQktpKStklJJAC22yQkSW1t/5Lb
km3/tv8A/wAAbSRJAACSANsAJP9JJNtttrZJktskSSTbSW0A29skbdsAAP8A/222krZJALYA/0lJkm0A//9JbbYk221JbW1t20kA2yQktrZtkrbbJCQA//9J
kpIktgAk////AAAAAAAAAAAAAAAAAAAAAAAA////bW2SAP8ASW1tAACSSbaSkrYkJP8A/9sAkm0kJAD//9ttAAC2JNtt2wCS/5KStiTbbQDb/yT/bdttJAAA
SbbbbZIAAEkAbSSS/9ttAEkAkgBJANtJ25L///9J220A/7YASdtt2ySStkmSbbYkJLa2AACSJLb/SW3b/wAAbZIkSbbbSW3/JLa2AABJbSQAJP/bbQAkAEkA
SW2S/0kk/9uSAG3bJAAkJNtJ/5JtJJLb2/8AAG1Jtm3b/0lJALa2AADbSQC2kgBtSba2AJJtSSS2/7ZtAAAA////AAAAAAAAAAAAAAAA////AAAA2222krYA
tiQA/9tJ25IA2////7YktrYkbf8AAJJJSSTbSQD/kpIAbbYA220kAG1tbZLbAABJktttAEnbkm1J/9v/ALaSbUltSW3b221tSSS225K2JJIAtm3/ANv/JACS
2yTbAEm22//bkgBJ29tJJCT/bdttSW2SAG1JSW2225K2tm3/kiQkJCQkJElt//8kJAAktm0k2ySSkiQA27Zt/0nbJNuSAEkkJCQk/20AALZJJG0AANskSbaS
bUkA/23b/7a2tkkktv/b20kAtm22SUlt////AAAAAAAAAAAAAAAAAAAAAAAA////AAAAAAAA////////AAAA////AAAAAAAA////////AAAA////AAAAAAAA
////AAAA////////AAAA////AAAAAAAA////////AAAA////AAAAAAAA////////AAAAAAAA////////AAAA////AAAA////AAAA////AAAAAAAA////////
AAAA////AAAA////AAAA////AAAA////AAAAAAAA////AAAA////////AAAA////AAAA////AAAAAAAA////AAAA////////AAAA////AAAA////AAAAAAAA
AAAAAAAA////AAAA////AAAA////AAAA////AAAA////AAAA////AAAA////AAAA////AAAA////AAAA////AAAA////AAAA////AAAA////AAAA////AAAA
////AAAA////AAAA////AAAA////AAAA////AAAA////AAAA////AAAA////AAAA////AAAA////AAAA////AAAA////AAAA////AAAA////AAAA////AAAA
////AAAA////AAAA////AAAA////AAAA////AAAA////AAAA////AAAA////AAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAA
AAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAA
AAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAA
AAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAA
AAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAA
AAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAA
""", options: .ignoreUnknownCharacters)!
    static let markedAcross = 78
    static let markedText = "A dense code can carry a small QR code in its middle, so that the camera notices it. This one does."

    @Test func readsACodeWithAMarker() throws {
        let scale = 3, margin = 4, across = Self.markedAcross, side = (across + margin * 2) * scale
        var pixels = [UInt8](repeating: 255, count: side * side * 3)
        for y in 0..<across * scale {
            for x in 0..<across * scale {
                for c in 0..<3 { pixels[((y + margin * scale) * side + x + margin * scale) * 3 + c] = Self.marked[(y / scale * across + x / scale) * 3 + c] }
            }
        }
        let data = try Dense.read(pixels, width: side, height: side)
        #expect(String(decoding: data, as: UTF8.self) == Self.markedText)
        // The marker names the bytes the code holds.
        #expect(Dense.marker(for: data) == "miniapp:*44C0")
        #expect(Dense.isMarker(" MINIAPP:*0A1B\n"))
        #expect(!Dense.isMarker("miniapp:/C602"))
        #expect(Dense.marker(for: Data([1, 2, 3])) == "miniapp:*ADAD")
        #expect(Dense.Plan(n: 109, m: 2, r: 16, marker: true).capacity == 3897)
    }

    /// A photograph is read a part at a time: the code is found in a small copy and cut from the full one.
    @Test func readsACodeFromPartOfAPhotograph() throws {
        // A grey table, a screen with a black edge, and on the white screen a code that fills little of it.
        let wide = 2400, high = 1800, scale = 5, across = Self.markedAcross
        var photo = [UInt8](repeating: 150, count: wide * high * 3)
        func fill(_ x: Range<Int>, _ y: Range<Int>, _ value: UInt8) {
            for row in y { for i in (row * wide + x.lowerBound) * 3..<(row * wide + x.upperBound) * 3 { photo[i] = value } }
        }
        fill(200..<2200, 150..<1650, 10)
        fill(230..<2170, 180..<1620, 245)
        let left = 420, top = 700
        for y in 0..<across * scale {
            for x in 0..<across * scale {
                for c in 0..<3 { photo[((y + top) * wide + x + left) * 3 + c] = Self.marked[(y / scale * across + x / scale) * 3 + c] }
            }
        }
        var cuts: [Dense.Box] = []
        func cut(_ part: Dense.Box, _ side: Double) -> Dense.Pixels? {
            cuts.append(part)
            let shrink = max(1, part.longer / side), w = Int(part.width / shrink), h = Int(part.height / shrink)
            var bytes = [UInt8](repeating: 255, count: w * h * 3)
            for y in 0..<h {
                for x in 0..<w {
                    let from = (min(high - 1, Int(part.y + Double(y) * shrink)) * wide + min(wide - 1, Int(part.x + Double(x) * shrink))) * 3
                    for c in 0..<3 { bytes[(y * w + x) * 3 + c] = photo[from + c] }
                }
            }
            return (bytes, w, h)
        }
        let data = try Dense.read(width: Double(wide), height: Double(high), cut: cut)
        #expect(String(decoding: data, as: UTF8.self) == Self.markedText)
        // The whole photograph once, to find the code, and then the code alone: not the screen round it.
        #expect(cuts.count == 2)
        #expect(cuts.last.map { $0.longer < 600 && $0.x > 300 && $0.y > 600 } == true)
        // The same photograph with glare on it, so that black is grey.
        for i in photo.indices { photo[i] = UInt8(130 + Double(photo[i]) * 110 / 255) }
        #expect(String(decoding: try Dense.read(width: Double(wide), height: Double(high), cut: cut), as: UTF8.self) == Self.markedText)
        // Nothing to find in a plain picture.
        #expect(throws: Dense.Miss.noCode) {
            try Dense.read(width: 400, height: 300) { _, _ in ([UInt8](repeating: 128, count: 400 * 300 * 3), 400, 300) }
        }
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

    /// The code with a marker, `scale` pixels to a cell, seen through a lens that bows straight lines: each
    /// place is seen from 1 + `bow` r^2 times as far from the middle, r being 1 at the middle of an edge.
    /// `blur` is how far the lens spreads light, in pixels.
    static func photographed(scale: Double, bow: Double, blur: Int = 0) -> (pixels: [UInt8], side: Int) {
        let margin = 8.0, side = Int((Double(markedAcross) + margin * 2) * scale), middle = Double(side) / 2
        func light(_ v: Double) -> Double { v <= 0.04045 ? v / 12.92 : pow((v + 0.055) / 1.055, 2.4) }
        func value(_ v: Double) -> Double { v <= 0.0031308 ? v * 12.92 : 1.055 * pow(v, 1 / 2.4) - 0.055 }
        let lights = (0..<256).map { light(Double($0) / 255) }
        var seen = [Double](repeating: 0, count: side * side * 3)
        for y in 0..<side {
            for x in 0..<side {
                // The mean of 3 x 3 places in the pixel.
                for part in 0..<9 {
                    let u = (Double(x) + (Double(part % 3) + 0.5) / 3 - middle) / middle, v = (Double(y) + (Double(part / 3) + 0.5) / 3 - middle) / middle
                    let far = 1 + bow * (u * u + v * v)
                    let cx = Int(((u * far + 1) * middle / scale - margin).rounded(.down)), cy = Int(((v * far + 1) * middle / scale - margin).rounded(.down))
                    let inside = cx >= 0 && cy >= 0 && cx < markedAcross && cy < markedAcross
                    for c in 0..<3 { seen[(y * side + x) * 3 + c] += (inside ? lights[Int(marked[(cy * markedAcross + cx) * 3 + c])] : 1) / 9 }
                }
            }
        }
        // The blur: a running mean across and then down, three times over.
        for step in blur > 0 ? [3, side * 3, 3, side * 3, 3, side * 3] : [] {
            let before = seen
            for i in seen.indices {
                var sum = 0.0, count = 0.0
                for k in -blur...blur {
                    let from = i + k * step
                    if from >= 0 && from < before.count { sum += before[from]; count += 1 }
                }
                seen[i] = sum / count
            }
        }
        return (seen.map { UInt8((value(min(1, max(0, $0))) * 255).rounded()) }, side)
    }

    /// A lens bows straight lines, so the cells far from the corners are not where the corners say.
    @Test func readsABentPicture() throws {
        for bow in [-0.04, 0.04] {
            let (pixels, side) = Self.photographed(scale: 5, bow: bow)
            #expect(String(decoding: try Dense.read(pixels, width: side, height: side), as: UTF8.self) == Self.markedText)
        }
    }

    /// A lens blurs light, and pixel values are not light.
    @Test func readsABlurredPicture() throws {
        let (pixels, side) = Self.photographed(scale: 5, bow: 0, blur: 2)
        #expect(String(decoding: try Dense.read(pixels, width: side, height: side), as: UTF8.self) == Self.markedText)
    }

    /// Glare on a screen turns black grey: here to half as bright as white, and more.
    @Test func readsThroughGlare() throws {
        for black in [110.0, 130, 150] {
            var (pixels, side) = Self.picture(scale: 4)
            for i in pixels.indices { pixels[i] = UInt8(black + Double(pixels[i]) / 255 * (240 - black)) }
            #expect(String(decoding: try Dense.read(pixels, width: side, height: side), as: UTF8.self) == Self.text)
        }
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
