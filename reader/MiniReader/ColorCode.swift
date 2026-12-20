import CoreImage
import Foundation

/// A colour code is three ordinary QR codes printed on top of each other in cyan, magenta and yellow.
/// Cyan ink shows only in red light, magenta only in green and yellow only in blue, so each colour of
/// light in a picture holds one of the three codes. Together they hold three times what one code can.
///
/// `tools/color.js` makes them. The packed text is cut in three: the magenta code starts `miniapp:3/`,
/// the cyan one `1/` and the yellow one `2/`. An ordinary scanner looking at a colour code reads the
/// magenta one alone, because green light is most of what makes a colour look bright.
nonisolated enum ColorCode {
    private static let starts = ["miniapp:3/", "1/", "2/"]

    /// True for the one layer an ordinary scanner reads. The other two are still in the picture.
    static func isFirstLayer(_ text: String) -> Bool {
        text.trimmingCharacters(in: .whitespacesAndNewlines).lowercased().hasPrefix(starts[0])
    }

    /// The whole packed text, from the three layers in any order. Nil while one is missing.
    static func join(_ texts: [String]) -> String? {
        var whole = "miniapp:"
        for start in starts {
            guard let layer = texts.first(where: { $0.hasPrefix(start) }) else { return nil }
            whole += layer.dropFirst(start.count)
        }
        return whole
    }

    /// The text of every QR code in a picture. A colour code comes back as one text, already joined.
    static func texts(in image: CIImage) -> [String] {
        let plain = codes(in: image)
        // Only look closer when nothing was read, or when one layer of a colour code was.
        guard plain.isEmpty || plain.contains(where: isFirstLayer) else { return plain }

        var layers = plain
        let lights = [CIVector(x: 1, y: 0, z: 0, w: 0), CIVector(x: 0, y: 1, z: 0, w: 0), CIVector(x: 0, y: 0, z: 1, w: 0)]
        for light in lights {
            // A grey picture of one colour of light alone.
            let grey = image.applyingFilter("CIColorMatrix", parameters: [
                "inputRVector": light, "inputGVector": light, "inputBVector": light,
            ])
            layers += codes(in: grey)
        }
        guard let whole = join(layers) else { return plain }
        return plain.filter { !isFirstLayer($0) } + [whole]
    }

    private static func codes(in image: CIImage) -> [String] {
        let detector = CIDetector(ofType: CIDetectorTypeQRCode, context: nil,
                                  options: [CIDetectorAccuracy: CIDetectorAccuracyHigh])
        return (detector?.features(in: image) ?? []).compactMap { ($0 as? CIQRCodeFeature)?.messageString }
    }
}
