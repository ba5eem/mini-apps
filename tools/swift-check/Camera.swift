// Stand-ins for Apple's camera and QR finder. They do nothing: they let the compiler check the language
// and the concurrency rules in BeamView.swift's camera, and nothing else.
import Foundation
nonisolated enum Beam { static func isPacket(_ t: String) -> Bool { true } }
nonisolated final class CIContext {}
nonisolated final class CIImage { init(cvPixelBuffer: CVPixelBuffer) {} }
nonisolated final class CVPixelBuffer {}
nonisolated final class CMSampleBuffer {}
nonisolated func CMSampleBufferGetImageBuffer(_ b: CMSampleBuffer) -> CVPixelBuffer? { nil }
nonisolated struct Dim { var width: Int32; var height: Int32 }
nonisolated final class FormatDescription {}
nonisolated func CMVideoFormatDescriptionGetDimensions(_ f: FormatDescription) -> Dim { Dim(width: 1, height: 1) }
nonisolated func CMFormatDescriptionGetMediaSubType(_ f: FormatDescription) -> UInt32 { 0 }
nonisolated let kCVPixelFormatType_420YpCbCr8BiPlanarVideoRange: UInt32 = 1, kCVPixelFormatType_420YpCbCr8BiPlanarFullRange: UInt32 = 2, kCVPixelFormatType_32BGRA: UInt32 = 3, kCVPixelBufferPixelFormatTypeKey = "k"
nonisolated struct CMTime { init(value: Int64, timescale: Int32) {} }
nonisolated enum ColorCode { static func greys(of: CIImage, turn: Int) -> [CIImage] { [] } }
nonisolated final class VNBarcode { var payloadStringValue: String? }
nonisolated final class VNDetectBarcodesRequest { enum S { case qr }; var symbologies: [S] = []; var results: [VNBarcode]? }
nonisolated struct VNOpt: Hashable { static let ciContext = VNOpt() }
nonisolated final class VNImageRequestHandler { init(ciImage: CIImage, options: [VNOpt: Any]) {}; init(cvPixelBuffer: CVPixelBuffer, options: [VNOpt: Any]) {}; func perform(_ r: [VNDetectBarcodesRequest]) throws {} }
nonisolated final class AVCaptureOutput {}
nonisolated final class AVCaptureConnection {}
nonisolated protocol AVCaptureVideoDataOutputSampleBufferDelegate: AnyObject {}
nonisolated final class AVCaptureVideoDataOutput { var videoSettings: [String: Any] = [:]; var alwaysDiscardsLateVideoFrames = false; func setSampleBufferDelegate(_ d: AVCaptureVideoDataOutputSampleBufferDelegate, queue: DispatchQueue) {} }
nonisolated final class AVCaptureDeviceInput { init(device: AVCaptureDevice) throws {} }
nonisolated struct Rate { var minFrameRate: Double; var maxFrameRate: Double }
nonisolated final class AVCaptureDevice {
    enum Kind { case builtInWideAngleCamera }; enum Media { case video }; enum Position { case back }
    enum FocusMode { case locked, continuousAutoFocus }; enum ExposureMode { case locked, continuousAutoExposure }; enum WhiteBalanceMode { case locked, continuousAutoWhiteBalance }
    final class Format { var formatDescription = FormatDescription(); var isVideoBinned = false; var isVideoHDRSupported = false; var videoSupportedFrameRateRanges: [Rate] = [] }
    static func `default`(_ k: Kind, for: Media, position: Position) -> AVCaptureDevice? { nil }
    var formats: [Format] = []; var activeFormat = Format(); var activeVideoMinFrameDuration = CMTime(value: 1, timescale: 1); var activeVideoMaxFrameDuration = CMTime(value: 1, timescale: 1)
    var automaticallyAdjustsVideoHDREnabled = true; var isVideoHDREnabled = false
    var focusMode = FocusMode.locked; var exposureMode = ExposureMode.locked; var whiteBalanceMode = WhiteBalanceMode.locked
    func isFocusModeSupported(_ m: FocusMode) -> Bool { true }; func isExposureModeSupported(_ m: ExposureMode) -> Bool { true }; func isWhiteBalanceModeSupported(_ m: WhiteBalanceMode) -> Bool { true }
    func lockForConfiguration() throws {}; func unlockForConfiguration() {}
}
nonisolated final class AVCaptureSession { enum Preset { case hd1920x1080 }; var inputs: [AVCaptureDeviceInput] = []; var isRunning = false; var sessionPreset = Preset.hd1920x1080
    func canSetSessionPreset(_ p: Preset) -> Bool { true }; func canAddInput(_ i: AVCaptureDeviceInput) -> Bool { true }; func addInput(_ i: AVCaptureDeviceInput) {}; func canAddOutput(_ o: AVCaptureVideoDataOutput) -> Bool { true }; func addOutput(_ o: AVCaptureVideoDataOutput) {}
    func beginConfiguration() {}; func commitConfiguration() {}; func startRunning() {}; func stopRunning() {} }
