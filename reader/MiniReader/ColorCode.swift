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
        let plain = codes(in: image).compactMap(\.messageString)
        // Only look closer when nothing was read, or when one layer of a colour code was.
        guard plain.isEmpty || plain.contains(where: isFirstLayer) else { return plain }
        guard let whole = read(image).whole else { return plain }
        return plain.filter { !isFirstLayer($0) } + [whole]
    }

    /// Reads a colour code from a picture. `layers` says how many of the three were read, which is
    /// worth telling the person when it isn't all of them.
    static func read(_ image: CIImage) -> (whole: String?, layers: Int) {
        var found: [String] = []
        let lights = [CIVector(x: 1, y: 0, z: 0, w: 0), CIVector(x: 0, y: 1, z: 0, w: 0), CIVector(x: 0, y: 0, z: 1, w: 0)]
        for picture in views(of: image) {
            for light in lights {
                // A grey picture of one colour of light alone.
                let grey = picture.applyingFilter("CIColorMatrix", parameters: [
                    "inputRVector": light, "inputGVector": light, "inputBVector": light,
                ])
                found += codes(in: grey).compactMap(\.messageString)
                if let whole = join(found) { return (whole, starts.count) }
                // The same again with every part pushed towards black or white, compared with what is
                // around it. It helps when the colours bleed into each other or the light is uneven.
                let reach = max(picture.extent.width, picture.extent.height) / 30
                let bold = grey.clampedToExtent()
                    .applyingFilter("CIUnsharpMask", parameters: [kCIInputRadiusKey: reach, kCIInputIntensityKey: 4.0])
                    .cropped(to: picture.extent)
                found += codes(in: bold).compactMap(\.messageString)
                if let whole = join(found) { return (whole, starts.count) }
            }
        }
        let layers = starts.filter { start in found.contains { $0.hasPrefix(start) } }.count
        return (nil, layers)
    }

    /// The picture to try, closest first: the code alone at a size that is easy to read, then the
    /// whole picture smaller, then the whole picture as it came. A phone's still of a screen is so
    /// sharp that the screen's own dots get in the way, and making it smaller smooths them out.
    private static func views(of image: CIImage) -> [CIImage] {
        var views: [CIImage] = []
        let first = codes(in: image).first { isFirstLayer($0.messageString ?? "") }
        if let bounds = first?.bounds {
            let around = bounds.insetBy(dx: -bounds.width * 0.15, dy: -bounds.height * 0.15).intersection(image.extent)
            if !around.isEmpty { views.append(sized(image.cropped(to: around), to: 900)) }
        }
        if max(image.extent.width, image.extent.height) > 2000 { views.append(sized(image, to: 2000)) }
        views.append(image)
        return views
    }

    /// The picture made smaller, so its longer side is `side` points. Small pictures are left alone.
    private static func sized(_ image: CIImage, to side: CGFloat) -> CIImage {
        let scale = side / max(image.extent.width, image.extent.height)
        guard scale < 1 else { return image }
        return image.applyingFilter("CILanczosScaleTransform", parameters: [kCIInputScaleKey: scale, kCIInputAspectRatioKey: 1.0])
    }

    private static func codes(in image: CIImage) -> [CIQRCodeFeature] {
        let detector = CIDetector(ofType: CIDetectorTypeQRCode, context: nil,
                                  options: [CIDetectorAccuracy: CIDetectorAccuracyHigh])
        return (detector?.features(in: image) ?? []).compactMap { $0 as? CIQRCodeFeature }
    }
}
