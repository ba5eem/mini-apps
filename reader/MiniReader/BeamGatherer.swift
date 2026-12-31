import Foundation
import Observation

/// How far a moving code has got, for the card on the scan screen.
nonisolated struct BeamProgress: Equatable, Sendable {
    let stream: UInt16
    let isFile: Bool
    /// How many bytes are being sent.
    let bytes: Int
    /// From 0 to 1.
    let fraction: Double
    /// Bytes a second over the last three seconds, or 0 before that is known.
    let rate: Double

    /// Seconds still to go at this rate, or nil before the rate is known.
    var left: Double? { rate > 0 ? (1 - fraction) * Double(bytes) / rate : nil }

    /// "2.60 MB", "24 kB" or "812 bytes".
    var sizeText: String { Self.text(bytes: Double(bytes)) }

    /// "42 kB a second, 0:35 left", or nil before the rate is known.
    var speedText: String? {
        guard let left, rate > 0 else { return nil }
        let seconds = Int(left.rounded(.up)), tens = seconds % 60 < 10 ? "0" : ""
        return "\(Self.text(bytes: rate)) a second, \(seconds / 60):\(tens)\(seconds % 60) left"
    }

    private static func text(bytes: Double) -> String {
        if bytes < 1000 { return "\(Int(bytes)) bytes" }
        if bytes < 1_000_000 { return "\(Int((bytes / 1000).rounded())) kB" }
        return (bytes / 1_000_000).formatted(.number.precision(.fractionLength(2))) + " MB"
    }
}

/// What a moving code turned out to be, once all of it was gathered.
nonisolated enum BeamArrival: Sendable {
    /// A packed nano app, still to be unpacked.
    case app(stream: UInt16, packed: Data)
    case file(stream: UInt16, BeamFile)
    /// Everything arrived, but it doesn't match its own fingerprint or header.
    case damaged(isFile: Bool)
}

/// Gathers a moving code away from the main thread, so the camera's picture stays smooth while the sums
/// are done. The scan screen hands it packets and watches `progress` and `arrivals`.
@Observable
final class BeamGatherer {
    /// The moving code being gathered now, or nil.
    private(set) var progress: BeamProgress?
    /// The last moving code that arrived whole.
    private(set) var arrival: BeamArrival?
    /// Goes up by one each time `arrival` is set, so a second arrival of the same thing still counts.
    private(set) var arrivals = 0

    @ObservationIgnored private let work = BeamWork()
    /// Goes up when what is being gathered is dropped or has arrived, so that word from the work already
    /// under way is not taken for news about the next one, and packets that were on their way when a code
    /// arrived don't start it again.
    @ObservationIgnored private var era = 0

    /// Takes packets in any order. A packet of a different moving code starts that one from nothing.
    func take(_ packets: [BeamPacket]) {
        work.take(packets, era: era) { [weak self] era, report in
            Task { @MainActor [weak self] in self?.heard(report, era: era) }
        }
    }

    /// Forgets what has been gathered so far.
    func drop() {
        era += 1
        work.drop()
        progress = nil
    }

    private func heard(_ report: BeamWork.Report, era: Int) {
        guard era == self.era else { return }
        switch report {
        case .progress(let progress):
            self.progress = progress
        case .arrival(let arrival):
            self.era += 1
            progress = nil
            self.arrival = arrival
            arrivals += 1
        }
    }
}

/// The sums themselves, on a queue of their own. Everything it changes, it changes on that queue.
nonisolated final class BeamWork: @unchecked Sendable {
    enum Report: Sendable {
        case progress(BeamProgress)
        case arrival(BeamArrival)
    }

    private let queue = DispatchQueue(label: "beam.gather", qos: .userInitiated)
    private var collector: BeamCollector?
    /// How far it had got at moments in the last three seconds, to work out the speed from.
    private var marks: [(at: TimeInterval, fraction: Double)] = []
    private var told: TimeInterval = 0
    /// The era in which something last arrived whole. The rest of that era's packets belong to it.
    private var spent = -1

    func take(_ packets: [BeamPacket], era: Int, report: @escaping @Sendable (Int, Report) -> Void) {
        queue.async { [self] in
            guard era != spent else { return }
            for packet in packets {
                if collector?.stream != packet.stream || collector?.length != packet.length || collector?.isFile != packet.isFile {
                    guard let fresh = BeamCollector(packet) else { continue }
                    collector = fresh
                    marks = []
                    told = 0
                }
                collector?.add(packet)
                if let whole = collector, whole.isComplete {
                    collector = nil
                    spent = era
                    report(era, .arrival(Self.opened(whole)))
                    return
                }
            }
            guard let collector else { return }
            // About ten times a second is as often as the screen needs to hear.
            let now = ProcessInfo.processInfo.systemUptime
            guard now - told >= 0.1 else { return }
            told = now
            marks.append((now, collector.progress))
            marks.removeAll { now - $0.at > 3 }
            var rate = 0.0
            if let first = marks.first, now - first.at >= 0.5 {
                rate = (collector.progress - first.fraction) * Double(collector.length) / (now - first.at)
            }
            report(era, .progress(BeamProgress(stream: collector.stream, isFile: collector.isFile, bytes: collector.length,
                                               fraction: collector.progress, rate: rate)))
        }
    }

    func drop() {
        queue.async { [self] in
            collector = nil
            marks = []
        }
    }

    /// Solves what was gathered, and for a file checks it against its fingerprint.
    private static func opened(_ whole: BeamCollector) -> BeamArrival {
        guard let data = whole.data() else { return .damaged(isFile: whole.isFile) }
        guard whole.isFile else { return .app(stream: whole.stream, packed: data) }
        guard let file = BeamFile(sent: data) else { return .damaged(isFile: true) }
        return .file(stream: whole.stream, file)
    }
}
