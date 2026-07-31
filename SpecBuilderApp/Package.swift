// swift-tools-version: 5.9
import PackageDescription

let package = Package(
    name: "SpecBuilderApp",
    platforms: [.macOS(.v13)],
    targets: [
        .executableTarget(
            name: "SpecBuilderApp",
            path: "Sources/SpecBuilderApp"
        )
    ]
)
