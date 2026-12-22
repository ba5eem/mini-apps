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
        let detector = makeDetector()
        let plain = codes(in: image, with: detector).compactMap(\.messageString)
        // Only look closer when nothing was read, or when one layer of a colour code was.
        guard plain.isEmpty || plain.contains(where: isFirstLayer) else { return plain }
        guard let whole = read(image, known: plain, detector: detector).whole else { return plain }
        return plain.filter { !isFirstLayer($0) } + [whole]
    }

    /// The inks of the layers that are not among these texts, such as `["yellow"]`.
    static func missing(from texts: [String]) -> [String] {
        zip(starts, ["magenta", "cyan", "yellow"]).filter { start, _ in !texts.contains { $0.hasPrefix(start) } }.map(\.1)
    }

    /// Reads a colour code from a picture. `known` is any layers read already, by the live camera or
    /// from an earlier picture, so only the rest are looked for. `layers` is every layer in hand
    /// afterwards, which is worth keeping when it isn't all three.
    /// One detector does every look at the picture; making one is slow, and a read can take 19 looks.
    static func read(_ image: CIImage, known: [String] = [], detector: CIDetector? = nil) -> (whole: String?, layers: [String]) {
        var found = known.filter { text in starts.contains { text.hasPrefix($0) } }
        if let whole = join(found) { return (whole, found) }
        let detector = detector ?? makeDetector()
        // The magenta layer usually reads from the picture as it is. That says where the code is, and
        // it counts as a layer read, so the closer looks only have to find the other two.
        let first = codes(in: image, with: detector).first { isFirstLayer($0.messageString ?? "") }
        if let text = first?.messageString, !found.contains(where: { $0.hasPrefix(starts[0]) }) {
            found.append(text)
            if let whole = join(found) { return (whole, found) }
        }
        // Red light shows the cyan layer, green the magenta one and blue the yellow one. `apart` takes
        // the other colours away from each, for a screen or camera whose colours bleed into each
        // other. A wide-colour screen showing an ordinary picture adds red to every green and cyan
        // square, so red has green taken away hardest.
        let lights: [(start: String, alone: CIVector, apart: [CIVector])] = [
            (starts[1], CIVector(x: 1, y: 0, z: 0, w: 0), [CIVector(x: 2, y: -0.6, z: -0.6, w: 0), CIVector(x: 2.5, y: -1.5, z: 0, w: 0)]),
            (starts[0], CIVector(x: 0, y: 1, z: 0, w: 0), [CIVector(x: -0.6, y: 2, z: -0.6, w: 0)]),
            (starts[2], CIVector(x: 0, y: 0, z: 1, w: 0), [CIVector(x: -0.6, y: -0.6, z: 2, w: 0), CIVector(x: 0, y: -1, z: 2, w: 0)]),
        ]
        for picture in views(of: image, around: first?.bounds) {
            for light in lights where !found.contains(where: { $0.hasPrefix(light.start) }) {
                // A grey picture of one colour of light alone.
                let grey = picture.applyingFilter("CIColorMatrix", parameters: [
                    "inputRVector": light.alone, "inputGVector": light.alone, "inputBVector": light.alone,
                ])
                var attempts = [grey, hard(grey)]
                for apart in light.apart {
                    let cleaned = picture.applyingFilter("CIColorMatrix", parameters: [
                        "inputRVector": apart, "inputGVector": apart, "inputBVector": apart,
                    ])
                    attempts += [cleaned, hard(cleaned)]
                }
                // And with every part pushed towards black or white, compared with what is around
                // it, for uneven light.
                let reach = max(picture.extent.width, picture.extent.height) / 30
                attempts.append(grey.clampedToExtent()
                    .applyingFilter("CIUnsharpMask", parameters: [kCIInputRadiusKey: reach, kCIInputIntensityKey: 4.0])
                    .cropped(to: picture.extent))
                for attempt in attempts {
                    let texts = codes(in: attempt, with: detector).compactMap(\.messageString)
                    guard let layer = texts.first(where: { $0.hasPrefix(light.start) }) else { continue }
                    found.append(layer)
                    break
                }
            }
            if let whole = join(found) { return (whole, found) }
        }
        return (nil, found)
    }

    /// Three grey pictures of one video frame, one for each colour of light, for reading a moving code
    /// (see `Beam`). A video frame is gone too soon to try every way of pulling the colours apart, as
    /// `read` does for a still. So `turn` picks one way, and the caller counts it up frame by frame:
    /// each colour alone, each with the others taken away, then both again with dim parts cut to black.
    static func greys(of image: CIImage, turn: Int) -> [CIImage] {
        let alone: [(CGFloat, CGFloat, CGFloat)] = [(1, 0, 0), (0, 1, 0), (0, 0, 1)]
        let apart: [(CGFloat, CGFloat, CGFloat)] = [(2.5, -1.5, 0), (-0.6, 2, -0.6), (-0.6, -0.6, 2)]
        return (turn % 2 == 0 ? alone : apart).map { mix in
            let light = CIVector(x: mix.0, y: mix.1, z: mix.2, w: 0)
            let grey = image.applyingFilter("CIColorMatrix", parameters: [
                "inputRVector": light, "inputGVector": light, "inputBVector": light,
            ])
            return turn % 4 < 2 ? grey : hard(grey)
        }
    }

    /// A grey picture with its dim parts made black and its bright parts white. A colour that should be
    /// missing but shows faintly, up to about a third of full strength, goes to black.
    private static func hard(_ grey: CIImage) -> CIImage {
        let gain = CIVector(x: 4, y: 0, z: 0, w: 0)
        return grey.applyingFilter("CIColorMatrix", parameters: [
            "inputRVector": gain, "inputGVector": gain, "inputBVector": gain,
            "inputBiasVector": CIVector(x: -1.4, y: -1.4, z: -1.4, w: 0),
        ])
    }

    /// The picture to try, closest first: the code alone at a size that is easy to read, then the
    /// whole picture smaller, then the whole picture as it came. A phone's still of a screen is so
    /// sharp that the screen's own dots get in the way, and making it smaller smooths them out.
    /// `bounds` is where the code is, when its magenta layer was read.
    private static func views(of image: CIImage, around bounds: CGRect?) -> [CIImage] {
        var views: [CIImage] = []
        if let bounds {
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

    /// Made once for each picture and used for every look at it. It isn't shared between pictures,
    /// because two pictures can be read at the same time on different threads.
    private static func makeDetector() -> CIDetector? {
        CIDetector(ofType: CIDetectorTypeQRCode, context: nil, options: [CIDetectorAccuracy: CIDetectorAccuracyHigh])
    }

    private static func codes(in image: CIImage, with detector: CIDetector?) -> [CIQRCodeFeature] {
        (detector?.features(in: image) ?? []).compactMap { $0 as? CIQRCodeFeature }
    }
}
