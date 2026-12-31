import CoreGraphics
import Foundation
import Lux

/// Reads a Lux code from one saved photo, screenshot or still picture. The camera reads better, because it adds up several.
public enum LuxPhoto {
    public enum Outcome: Sendable {
        case file(name: String, mediaType: String, content: Data)
        /// A Lux code is there, but this one picture of it is not enough.
        case unreadable
        /// There is no Lux code in it, or it is no picture.
        case nothing
    }

    public static func read(_ file: Data) async -> Outcome {
        await onReaderQueue { PhotoPixels(file) }
    }

    public static func read(_ image: CGImage) async -> Outcome {
        await onReaderQueue { PhotoPixels(image) }
    }

    private static func onReaderQueue(_ open: @escaping @Sendable () -> PhotoPixels?) async -> Outcome {
        await withCheckedContinuation { continuation in
            LuxReader.shared.queue.async {
                continuation.resume(returning: autoreleasepool { open().map(read) ?? .nothing })
            }
        }
    }

    private static func read(_ photo: PhotoPixels) -> Outcome {
        let scan = PictureScan()
        scan.begin()
        let seen = photo.withBytes {
            scan.add(rgba: $0, width: photo.width, height: photo.height, stride: photo.stride, isFirst: true, at: ScanClock.now())
        }
        if case .file(let file)? = scan.solve(isLast: true)?.ending {
            return .file(name: file.name, mediaType: file.mediaType, content: Data(file.content))
        }
        return seen.info.outcome == .nothing ? .nothing : .unreadable
    }
}
