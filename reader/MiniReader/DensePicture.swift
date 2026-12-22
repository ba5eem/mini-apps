import CoreImage
import Foundation

/// Reads a dense code (see `Dense`) from a picture: this is the part that needs Core Image.
nonisolated extension Dense {
    /// The bytes of the dense code in a picture. The code is found in a small copy of the picture and
    /// then read from the part of the full picture that holds it. `thorough` and `markers` are as in
    /// `read(width:height:step:thorough:markers:cut:)`.
    static func read(_ image: CIImage, thorough: Bool = true, markers: Set<String> = []) throws(Miss) -> Data {
        try reading(image, thorough: thorough, markers: markers).data
    }

    /// As `read`, and also what the code looked like in the picture. `failed` is what the pictures
    /// before this one ended in, as in `reading(width:height:step:thorough:markers:failed:cut:)`.
    static func reading(_ image: CIImage, thorough: Bool = true, markers: Set<String> = [], failed: [Miss] = []) throws(Miss) -> Read {
        let all = image.extent
        guard !all.isInfinite, !all.isEmpty else { throw .noCode }
        return try reading(width: all.width, height: all.height, step: 4, thorough: thorough, markers: markers, failed: failed) { part, side in
            // Core Image counts up from the bottom of a picture, and the pixels count down from the top.
            let place = CGRect(x: all.minX + part.x, y: all.maxY - part.y - part.height, width: part.width, height: part.height)
            return pixels(of: image.cropped(to: place.intersection(all)), side: side)
        }
    }

    /// Saves a picture that didn't read, so that it can be shared and looked at later. There is one
    /// file, written over each time. With `part` (see `Miss.part`), only that part of the picture is
    /// saved, every pixel of it: the code is all that matters, and a smaller file is quicker to save
    /// and to send.
    static func save(missed image: CIImage, part: Box? = nil) -> URL? {
        var image = image
        if let part {
            let all = image.extent
            let place = CGRect(x: all.minX + part.x, y: all.maxY - part.y - part.height, width: part.width, height: part.height)
            let cut = image.cropped(to: place.intersection(all))
            if !cut.extent.isEmpty, !cut.extent.isInfinite { image = cut }
        }
        guard let space = CGColorSpace(name: CGColorSpace.displayP3),
              let data = CIContext().pngRepresentation(of: image, format: .RGBA8, colorSpace: space) else { return nil }
        let file = FileManager.default.temporaryDirectory.appending(path: "bitzy-missed-code.png")
        do { try data.write(to: file) } catch { return nil }
        return file
    }

    /// The picture as red, green, blue and a spare byte for each pixel, its longer side `side` at most.
    ///
    /// The numbers are Display P3's, the colour space an iPhone's camera records in. Turned into
    /// sRGB, the strongest colours of a screen would not fit and would be cut off at 0 or 255. The
    /// curve from number to light is the same in both, and what each colour is called makes no odds
    /// to a reader that learns the colours from the picture.
    private static func pixels(of image: CIImage, side: Double) -> Pixels? {
        var image = image
        let scale = side / max(image.extent.width, image.extent.height)
        if scale < 1 {
            image = image.applyingFilter("CILanczosScaleTransform", parameters: [kCIInputScaleKey: scale, kCIInputAspectRatioKey: 1.0])
        }
        let extent = image.extent.integral
        let width = Int(extent.width), height = Int(extent.height)
        guard width > 8, height > 8, width * height < 40_000_000, let space = CGColorSpace(name: CGColorSpace.displayP3) else { return nil }
        var bytes = [UInt8](repeating: 255, count: width * height * 4)
        CIContext().render(image, toBitmap: &bytes, rowBytes: width * 4, bounds: extent, format: .RGBA8, colorSpace: space)
        return (bytes, width, height)
    }
}
