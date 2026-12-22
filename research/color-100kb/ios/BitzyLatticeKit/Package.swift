// swift-tools-version: 5.9
// BitzyLatticeKit — Standalone Offline 100 KB Optical Code Decoder (Milestone M5)
// Research prototype from Gemini Neon Medium. Zero external dependencies; isolated from production MiniReader.

import PackageDescription

let package = Package(
    name: "BitzyLatticeKit",
    platforms: [
        .iOS(.v17),
        .macOS(.v14),
    ],
    products: [
        .library(name: "BitzyLatticeCore", targets: ["BitzyLatticeCore"]),
        .library(name: "BitzyLatticeiOS", targets: ["BitzyLatticeiOS"]),
        .executable(name: "bitzy-decode", targets: ["BitzyDecodeCLI"]),
    ],
    targets: [
        .target(
            name: "BitzyLatticeCore",
            dependencies: [],
            linkerSettings: [
                .linkedFramework("Accelerate"),
                .linkedFramework("CryptoKit"),
                .linkedFramework("CoreGraphics"),
                .linkedFramework("ImageIO"),
            ]
        ),
        .target(
            name: "BitzyLatticeiOS",
            dependencies: ["BitzyLatticeCore"],
            linkerSettings: [
                .linkedFramework("AVFoundation"),
                .linkedFramework("SwiftUI"),
                .linkedFramework("CoreImage"),
            ]
        ),
        .executableTarget(
            name: "BitzyDecodeCLI",
            dependencies: ["BitzyLatticeCore"]
        ),
        .testTarget(
            name: "BitzyLatticeCoreTests",
            dependencies: ["BitzyLatticeCore"]
        ),
    ]
)
