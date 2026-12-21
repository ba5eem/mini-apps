import CoreImage
import Foundation

/// Reads a dense code (see `Dense`) from a picture: this is the part that needs Core Image.
nonisolated extension Dense {
    /// The bytes of the dense code in a picture. A phone's still of a screen is so sharp that the
    /// screen's own dots get in the way, so the picture is made smaller first, and smaller again if
    /// that didn't read.
    static func read(_ image: CIImage) throws(Miss) -> Data {
        var miss = Miss.noCode
        for side in [2400.0, 1500.0] {
            guard let picture = pixels(of: image, side: side) else { continue }
            do {
                return try read(picture.bytes, width: picture.width, height: picture.height, step: 4)
            } catch {
                // Keep the most telling reason: a code that was found says more than none.
                if miss == .noCode || error == .unreadable { miss = error }
            }
        }
        throw miss
    }

    /// The picture as red, green, blue and a spare byte for each pixel, its longer side `side` at most.
    private static func pixels(of image: CIImage, side: Double) -> (bytes: [UInt8], width: Int, height: Int)? {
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
