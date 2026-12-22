import CoreImage
import Foundation

/// Reads a dense code (see `Dense`) from a picture: this is the part that needs Core Image.
nonisolated extension Dense {
    /// The bytes of the dense code in a picture. The code is found in a small copy of the picture and
    /// then read from the part of the full picture that holds it (see `read(width:height:step:cut:)`).
    static func read(_ image: CIImage) throws(Miss) -> Data {
        let all = image.extent
        guard !all.isInfinite, !all.isEmpty else { throw .noCode }
        return try read(width: all.width, height: all.height, step: 4) { part, side in
            // Core Image counts up from the bottom of a picture, and the pixels count down from the top.
            let place = CGRect(x: all.minX + part.x, y: all.maxY - part.y - part.height, width: part.width, height: part.height)
            return pixels(of: image.cropped(to: place.intersection(all)), side: side)
        }
    }

    /// Saves a picture that didn't read, so that it can be shared and looked at later. There is one
    /// file, written over each time.
    static func save(missed image: CIImage) -> URL? {
        guard let space = CGColorSpace(name: CGColorSpace.sRGB),
              let data = CIContext().pngRepresentation(of: image, format: .RGBA8, colorSpace: space) else { return nil }
        let file = FileManager.default.temporaryDirectory.appending(path: "bitzy-missed-code.png")
        do { try data.write(to: file) } catch { return nil }
        return file
    }

    /// The picture as red, green, blue and a spare byte for each pixel, its longer side `side` at most.
    private static func pixels(of image: CIImage, side: Double) -> Pixels? {
        var image = image
        let scale = side / max(image.extent.width, image.extent.height)
        if scale < 1 {
            image = image.applyingFilter("CILanczosScaleTransform", parameters: [kCIInputScaleKey: scale, kCIInputAspectRatioKey: 1.0])
        }
        let extent = image.extent.integral
        let width = Int(extent.width), height = Int(extent.height)
        guard width > 8, height > 8, width * height < 40_000_000, let space = CGColorSpace(name: CGColorSpace.sRGB) else { return nil }
        var bytes = [UInt8](repeating: 255, count: width * height * 4)
        CIContext().render(image, toBitmap: &bytes, rowBytes: width * 4, bounds: extent, format: .RGBA8, colorSpace: space)
        return (bytes, width, height)
    }
}
