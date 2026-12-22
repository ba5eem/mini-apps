import AVFoundation
import CoreLocation
import CoreMotion
import CoreNFC
import LocalAuthentication
import UIKit

/// iPhone features that web pages can't reach themselves. A nano app calls them with
/// `await mini('steps', …)`. Anything personal goes through `consent` first.
final class Hardware: NSObject {
    enum Sensor: String {
        case camera, microphone, motion, location, steps, altitude

        var question: String {
            switch self {
            case .camera: "use the camera"
            case .microphone: "use the microphone"
            case .motion: "use the motion sensors"
            case .location: "use your location"
            case .steps: "see your steps"
            case .altitude: "use the air pressure sensor"
            }
        }

        var detail: String {
            switch self {
            case .camera: "It can see what the camera sees while it’s open."
            case .microphone: "It can hear what’s around you while it’s open."
            case .motion: "It can tell which way your iPhone is facing and how it moves."
            case .location: "It can see where you are while it’s open."
            case .steps: "It can see how far you’ve walked over the last week."
            case .altitude: "It can tell when you go up or down."
            }
        }
    }

    struct Failure: LocalizedError {
        let errorDescription: String?
        init(_ text: String) { errorDescription = text }
    }

    /// Asks the person, and returns their answer.
    var consent: (Sensor) async -> Bool = { _ in false }

    /// Made the first time a nano app asks, so closing one that never did makes neither.
    private var locationManager: CLLocationManager?
    private var altimeter: CMAltimeter?
    private var lastAltitude: CMAltitudeData?
    private var nfcSession: NFCTagReaderSession?
    private var nfcReply: CheckedContinuation<String, any Error>?

    func call(_ name: String, _ value: Any?) async throws -> Any {
        switch name {
        case "torch": return try setTorch(value as? Bool ?? false)
        case "buzz": return buzz(value as? String ?? "medium")
        case "face": return try await Self.confirmOwner()
        case "nfc": return try await readSticker()
        case "location": return try await location()
        case "altitude": return try await altitude()
        case "steps": return try await steps(since: value as? Double ?? 0)
        default: throw Failure("Bitzy doesn’t know “\(name)”. Try updating it.")
        }
    }

    /// Called when the nano app closes, so nothing keeps running behind it.
    func stop() {
        _ = try? setTorch(false)
        locationManager?.stopUpdatingLocation()
        altimeter?.stopRelativeAltitudeUpdates()
        // The page that asked for a sticker gets an answer even if it closes first.
        let session = nfcSession
        finishSticker(.failure(Failure("No sticker read.")))
        session?.invalidate()
    }

    private func require(_ sensor: Sensor) async throws {
        guard await consent(sensor) else { throw Failure("You chose not to allow this. Close and reopen to change your mind.") }
    }

    // MARK: Flash and vibration

    private func setTorch(_ on: Bool) throws -> Bool {
        guard let device = AVCaptureDevice.default(for: .video), device.hasTorch else { throw Failure("This iPhone has no flash.") }
        try device.lockForConfiguration()
        device.torchMode = on ? .on : .off
        device.unlockForConfiguration()
        return on
    }

    private func buzz(_ style: String) -> Bool {
        switch style {
        case "success": UINotificationFeedbackGenerator().notificationOccurred(.success)
        case "error": UINotificationFeedbackGenerator().notificationOccurred(.error)
        case "light": UIImpactFeedbackGenerator(style: .light).impactOccurred()
        case "heavy": UIImpactFeedbackGenerator(style: .heavy).impactOccurred()
        default: UIImpactFeedbackGenerator(style: .medium).impactOccurred()
        }
        return true
    }

    // MARK: Face ID, Touch ID or passcode

    private nonisolated static func confirmOwner() async throws -> Bool {
        do { return try await LAContext().evaluatePolicy(.deviceOwnerAuthentication, localizedReason: "Unlock this nano app.") }
        catch { throw Failure("Not unlocked.") }
    }

    // MARK: Location

    private func location() async throws -> [String: Any] {
        try await require(.location)
        let locationManager = self.locationManager ?? CLLocationManager()
        self.locationManager = locationManager
        if locationManager.authorizationStatus == .notDetermined { locationManager.requestWhenInUseAuthorization() }
        locationManager.desiredAccuracy = kCLLocationAccuracyBest
        for _ in 0..<150 {
            switch locationManager.authorizationStatus {
            case .denied, .restricted: throw Failure("Location is off for Bitzy. Turn it on in Settings.")
            case .notDetermined: break
            default: locationManager.startUpdatingLocation()
            }
            if let place = locationManager.location, place.horizontalAccuracy >= 0, place.timestamp.timeIntervalSinceNow > -10 {
                return ["lat": place.coordinate.latitude, "lon": place.coordinate.longitude,
                        "accuracy": place.horizontalAccuracy, "speed": max(0, place.speed)]
            }
            try await Task.sleep(for: .milliseconds(200))
        }
        throw Failure("Couldn’t find your location. Try outside.")
    }

    // MARK: Steps and height

    private func steps(since milliseconds: Double) async throws -> [String: Any] {
        guard CMPedometer.isStepCountingAvailable() else { throw Failure("This iPhone can’t count steps.") }
        try await require(.steps)
        let (count, meters) = try await Self.walked(since: Date(timeIntervalSince1970: milliseconds / 1000))
        return ["steps": count, "meters": meters]
    }

    private nonisolated static func walked(since start: Date) async throws -> (Int, Double) {
        let pedometer = CMPedometer()
        return try await withCheckedThrowingContinuation { reply in
            pedometer.queryPedometerData(from: min(start, .now), to: .now) { data, _ in
                withExtendedLifetime(pedometer) {
                    if let data { reply.resume(returning: (data.numberOfSteps.intValue, data.distance?.doubleValue ?? 0)) }
                    else { reply.resume(throwing: Failure("Motion & Fitness is off for Bitzy. Turn it on in Settings.")) }
                }
            }
        }
    }

    private func altitude() async throws -> [String: Any] {
        guard CMAltimeter.isRelativeAltitudeAvailable() else { throw Failure("This iPhone has no air pressure sensor.") }
        try await require(.altitude)
        if [.denied, .restricted].contains(CMAltimeter.authorizationStatus()) {
            throw Failure("Motion & Fitness is off for Bitzy. Turn it on in Settings.")
        }
        let altimeter = self.altimeter ?? CMAltimeter()
        self.altimeter = altimeter
        if lastAltitude == nil {
            altimeter.startRelativeAltitudeUpdates(to: .main) { [weak self] data, _ in
                if let data { self?.lastAltitude = data }
            }
        }
        for _ in 0..<150 {
            if [.denied, .restricted].contains(CMAltimeter.authorizationStatus()) { throw Failure("Motion & Fitness is off for Bitzy. Turn it on in Settings.") }
            if let data = lastAltitude {
                return ["meters": data.relativeAltitude.doubleValue, "hPa": data.pressure.doubleValue * 10]
            }
            try await Task.sleep(for: .milliseconds(200))
        }
        throw Failure("No reading yet. Try again.")
    }

    // MARK: NFC stickers

    /// Returns the sticker's built-in serial number. iOS shows its own “Ready to Scan” sheet.
    private func readSticker() async throws -> String {
        guard NFCTagReaderSession.readingAvailable else { throw Failure("This iPhone can’t read NFC stickers.") }
        guard nfcReply == nil else { throw Failure("Already scanning.") }
        // Without a session nothing would ever answer, so make sure there is one before waiting.
        guard let session = NFCTagReaderSession(pollingOption: .iso14443, delegate: self, queue: .main) else {
            throw Failure("Couldn’t start the NFC reader. Try again.")
        }
        session.alertMessage = "Hold the top of your iPhone near the sticker."
        return try await withCheckedThrowingContinuation { reply in
            nfcReply = reply
            nfcSession = session
            session.begin()
        }
    }

    private func finishSticker(_ result: Result<String, any Error>) {
        nfcReply?.resume(with: result)
        nfcReply = nil
        nfcSession = nil
    }
}

extension Hardware: NFCTagReaderSessionDelegate {
    func tagReaderSessionDidBecomeActive(_ session: NFCTagReaderSession) {}

    func tagReaderSession(_ session: NFCTagReaderSession, didInvalidateWithError error: any Error) {
        finishSticker(.failure(Failure("No sticker read.")))
    }

    func tagReaderSession(_ session: NFCTagReaderSession, didDetect tags: [NFCTag]) {
        let id: Data? = switch tags.first {
        case .miFare(let tag): tag.identifier
        case .iso7816(let tag): tag.identifier
        default: nil
        }
        guard let id else { return session.invalidate(errorMessage: "That sticker isn’t supported.") }
        finishSticker(.success(id.map { String(format: "%02x", $0) }.joined()))
        session.invalidate()
    }
}
