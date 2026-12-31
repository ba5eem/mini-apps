// Just enough of UIKit, Core Image, VisionKit and SwiftUI to type-check ScannerView.swift on Linux.
// The shapes and the isolation follow Apple's declarations; nothing here does anything.
import Foundation

nonisolated final class UIImage: @unchecked Sendable {}
nonisolated final class CIImage {
    var extent: CGRect { .zero }
    init?(image: UIImage) {}
    init?(data: Data) {}
}

nonisolated struct RecognizedItem: Sendable {
    struct Barcode: Sendable { var payloadStringValue: String? }
}
nonisolated enum RecognizedItemKind { }
extension RecognizedItem {
}
// The real one is an enum with .text and .barcode.
nonisolated enum Item: Sendable {
    case text(String)
    case barcode(RecognizedItem.Barcode)
}

@MainActor protocol DataScannerViewControllerDelegate: AnyObject {
    func dataScanner(_ dataScanner: DataScannerViewController, didAdd addedItems: [Item], allItems: [Item])
    func dataScanner(_ dataScanner: DataScannerViewController, didUpdate updatedItems: [Item], allItems: [Item])
    func dataScanner(_ dataScanner: DataScannerViewController, didRemove removedItems: [Item], allItems: [Item])
}
extension DataScannerViewControllerDelegate {
    func dataScanner(_ dataScanner: DataScannerViewController, didAdd addedItems: [Item], allItems: [Item]) {}
    func dataScanner(_ dataScanner: DataScannerViewController, didUpdate updatedItems: [Item], allItems: [Item]) {}
    func dataScanner(_ dataScanner: DataScannerViewController, didRemove removedItems: [Item], allItems: [Item]) {}
}

@MainActor class DataScannerViewController {
    enum QualityLevel { case balanced, fast, accurate }
    struct RecognizedDataType: Hashable, Sendable {
        enum Symbology: Sendable { case qr }
        static func barcode(symbologies: [Symbology]) -> RecognizedDataType { RecognizedDataType() }
    }
    static var isSupported: Bool { true }
    weak var delegate: (any DataScannerViewControllerDelegate)?
    init(recognizedDataTypes: Set<RecognizedDataType>, qualityLevel: QualityLevel, isHighlightingEnabled: Bool) {}
    func startScanning() throws {}
    func stopScanning() {}
    func capturePhoto() async throws -> UIImage { UIImage() }
}

@MainActor struct UIViewControllerRepresentableContext<Representable: UIViewControllerRepresentable> {
    let coordinator: Representable.Coordinator
}
@MainActor protocol UIViewControllerRepresentable {
    associatedtype UIViewControllerType
    associatedtype Coordinator
    typealias Context = UIViewControllerRepresentableContext<Self>
    func makeCoordinator() -> Coordinator
    func makeUIViewController(context: Context) -> UIViewControllerType
    func updateUIViewController(_ uiViewController: UIViewControllerType, context: Context)
    static func dismantleUIViewController(_ uiViewController: UIViewControllerType, coordinator: Coordinator)
}

nonisolated enum ColorCode {
    static func isFirstLayer(_ text: String) -> Bool { false }
    static func texts(in image: CIImage) -> [String] { [] }
    static func missing(from texts: [String]) -> [String] { [] }
    static func read(_ image: CIImage, known: [String] = []) -> (whole: String?, layers: [String]) { (nil, []) }
}

// DensePicture.swift's two, without Core Image.
nonisolated extension Dense {
    static func read(_ image: CIImage, thorough: Bool = true, markers: Set<String> = []) throws(Miss) -> Data { throw .noCode }
    static func reading(_ image: CIImage, thorough: Bool = true, markers: Set<String> = [], failed: [Miss] = []) throws(Miss) -> Read { throw .noCode }
    static func save(missed image: CIImage, part: Box? = nil) -> URL? { nil }
}
nonisolated enum LuxCode {
    enum Content { case packed(Data), otherFile, unreadable, nothing }
    static func isMarker(_ text: String) -> Bool { text.lowercased().hasPrefix("miniapp:*lux") }
    static func read(_ image: CIImage) async -> Content { .nothing }
}
