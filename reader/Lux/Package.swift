// swift-tools-version: 5.9
import PackageDescription

// The reader of Lux codes. It is a package inside this repository, not one from outside: nothing is downloaded.
// See README.md beside this file for what each part is and where it came from.
let package = Package(
    name: "Lux",
    platforms: [.iOS(.v17), .macOS(.v14)],
    products: [
        .library(name: "Lux", targets: ["Lux", "AGQRKit"]),
        .library(name: "LuxCapture", targets: ["LuxCapture"]),
    ],
    targets: [
        // Always optimised, in a debug build of the app too: without that, one photo takes minutes. Xcode allows
        // flags like these only in a package that is used from a folder.
        .target(name: "CLux", cSettings: [.unsafeFlags(["-O3", "-ffast-math"])]),
        .target(name: "AGQRKit"),
        .target(name: "Lux", dependencies: ["CLux", "AGQRKit"]),
        .target(name: "LuxCapture", dependencies: ["Lux", "AGQRKit"]),
    ]
)
