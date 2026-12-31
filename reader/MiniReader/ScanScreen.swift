import AVFoundation
import PhotosUI
import SwiftUI
import VisionKit

/// Holds the pause outside SwiftUI’s state, so noting each sighting of a code doesn’t redraw the screen.
final class ScanPauseBox {
    var value = ScanPause()
}

/// The camera, looking for codes, opened from the home screen. It reports the first nano app it reads and
/// explains anything else it sees.
struct ScanScreen: View {
    /// What the camera saw that wasn’t a nano app.
    enum Notice: Equatable {
        case link(URL), damaged, other, noCodeInPhoto
        /// A colour code that hasn't given all three layers yet. These are the inks of the missing ones.
        case colorMissed([String])
        /// The nano app that was just closed is still in view, so it stays shut until asked for.
        case justClosed(Found)
        /// A picture the person asked for held no colour code, and no dense code that read.
        /// The picture is there to share when it was kept.
        case denseMissed(Dense.Miss, picture: URL?)
        /// A still picture is being taken and read.
        case working
        /// A file came by moving code, but what arrived doesn't match its own fingerprint.
        case fileDamaged
        /// A Lux code that didn't read, and the short code that says how far it got.
        case luxMissed(String)
        /// A Lux code that was read, but holds something other than a nano app.
        case luxOther
    }

    /// False while something else is in front, so the camera rests.
    let isActive: Bool
    let pause: ScanPauseBox
    let onFound: (Found) -> Void
    /// Text from the paste button, which may or may not hold a nano app.
    let onPaste: (String) -> Void
    /// Back to the home screen.
    let onClose: () -> Void

    @State private var cameraStatus = AVCaptureDevice.authorizationStatus(for: .video)
    @State private var photo: PhotosPickerItem?
    @State private var notice: Notice?
    @State private var colorRetry = 0
    @State private var colorFresh = 0
    /// The just-closed nano app whose card the person dismissed, so the card doesn't come straight back.
    @State private var hushed: String?
    /// Gathers a moving code, a few packets from each video frame, away from the main thread (see `Beam`).
    @State private var gatherer = BeamGatherer()
    /// A file that has just arrived by moving code, shown until the person is done with it.
    @State private var received: BeamFile?
    /// True while the camera that reads moving codes is the one running.
    @State private var isReceiving = false
    @State private var lastPacket = Date.distantPast
    /// How many frames the moving-code camera has read since it last started.
    @State private var beamReads = 0
    /// True once the moving-code camera has run and read nothing. The ordinary camera then gathers
    /// the code by itself, a third as fast, because it sees one of each frame's three codes.
    @State private var plainOnly = false
    /// The last moving code that was gathered whole, so seeing it again opens it at once.
    @State private var beamed: (stream: UInt16, found: Found)?
    /// A moving code the person turned down, left alone until it has been out of view for a while.
    @State private var refused: (stream: UInt16, seen: Date)?
    /// The last dense code that was read, unpacked. The camera reports a code in view many times a
    /// second, and the same bytes need not be unpacked each time.
    @State private var densed: (data: Data, found: Found)?
    /// Which still picture of a dense code is being read: 1 or 2. It is 0 when the picture being read
    /// is not one of those.
    @State private var densePicture = 0
    /// How the last dense code read: a short code from `ScannerView`, such as `S1-117-8-219-31-15-34 T1-0.6-0.2`.
    @State private var lastDense = ""
    /// True while the camera that reads Lux codes is the one running (see `LuxView`).
    @State private var isReadingLux = false
    /// What that camera has seen so far, and when it last saw a Lux code.
    @State private var lux: LuxProgress?
    @State private var luxSeen = Date.distantPast
    /// The small QR code beside the Lux code being read, when the camera noticed it by that.
    @State private var luxMark: String?
    @State private var luxZoom = LuxView.firstZoom
    /// The last Lux code that was read, by its small QR code, so seeing it again opens it at once.
    @State private var luxRead: (mark: String, data: Data)?
    /// When a Lux code that was turned down or didn't read was last in view. It is left alone until it has been
    /// out of view for a while. `mark` is nil when it isn't known which one it was, and then it means any.
    @State private var luxRefused: (mark: String?, seen: Date)?
    @Environment(\.openURL) private var openURL
    @Environment(\.scenePhase) private var scenePhase

    /// How the last dense code read, to report with a test. Only a test build shows it.
    private var denseNote: String {
        #if DEBUG
        return lastDense
        #else
        return ""
        #endif
    }

    var body: some View {
        camera
            .frame(maxWidth: .infinity, maxHeight: .infinity)
            .background(.black)
            .ignoresSafeArea()
            .overlay(alignment: .top) { topBar }
            .overlay(alignment: .bottom) {
                VStack(alignment: .trailing, spacing: 12) {
                    if !denseNote.isEmpty && !isReceiving && !isReadingLux {
                        Text(denseNote)
                            .font(.footnote.monospaced())
                            .textSelection(.enabled)
                            .padding(.horizontal, 14)
                            .padding(.vertical, 8)
                            .background(.regularMaterial, in: .capsule)
                            .frame(maxWidth: .infinity)
                    }
                    if isReadingLux {
                        readingLux.transition(.move(edge: .bottom).combined(with: .opacity))
                    } else if isReceiving, let progress = gatherer.progress {
                        receiving(progress).transition(.move(edge: .bottom).combined(with: .opacity))
                    } else if let notice {
                        // The picture button stays at the bottom right, above a card when one shows.
                        pictureButton
                        card(notice).transition(.move(edge: .bottom).combined(with: .opacity))
                    } else if cameraStatus == .authorized && DataScannerViewController.isSupported {
                        ZStack(alignment: .trailing) {
                            Text("Point at a Bitzy code")
                                .font(.subheadline.weight(.medium))
                                .padding(.horizontal, 16)
                                .padding(.vertical, 10)
                                .background(.regularMaterial, in: .capsule)
                                .frame(maxWidth: .infinity)
                            pictureButton
                        }
                    }
                }
                .padding()
            }
            .animation(.snappy, value: notice)
            .animation(.snappy, value: isReceiving)
            .animation(.snappy, value: isReadingLux)
            // Back to the ordinary camera once the moving code has been out of view for a while.
            // What was gathered is kept, so pointing at the code again carries on from there.
            .task(id: isReceiving) {
                beamReads = 0
                while isReceiving, !Task.isCancelled {
                    try? await Task.sleep(for: .seconds(1))
                    if Date.now.timeIntervalSince(lastPacket) > 6 {
                        if !plainOnly && beamReads == 0 { plainOnly = true }
                        isReceiving = false
                    }
                }
            }
            // Back to the ordinary camera when no Lux code has been in view for a while.
            .task(id: isReadingLux) {
                while isReadingLux, !Task.isCancelled {
                    try? await Task.sleep(for: .seconds(1))
                    if isReadingLux, Date.now.timeIntervalSince(luxSeen) > 15 { missedLux(lux?.code ?? "L0") }
                }
            }
            // Asked the first time the camera is opened, so the question has some context.
            .task(id: isActive) {
                guard isActive else { return }
                _ = await AVCaptureDevice.requestAccess(for: .video)
                cameraStatus = AVCaptureDevice.authorizationStatus(for: .video)
            }
            .onChange(of: isActive) { _, active in
                if active { pause.value.resume() } else { isReceiving = false; plainOnly = false; isReadingLux = false }
            }
            // A moving code that has all arrived: a nano app to open, or a file to show.
            .onChange(of: gatherer.arrivals) { _, _ in
                if let arrival = gatherer.arrival { arrived(arrival) }
            }
            // A long read shouldn't end with the screen going dark.
            .onChange(of: isReceiving || isReadingLux) { _, busy in UIApplication.shared.isIdleTimerDisabled = busy }
            .onDisappear { UIApplication.shared.isIdleTimerDisabled = false }
            .fullScreenCover(item: $received) { file in
                FileFoundView(file: file) {
                    received = nil
                    // The code is likely still playing in front of the camera. It stays quiet until it has
                    // been out of view for a while.
                    if let turnedDown = refused { refused = (turnedDown.stream, .now) }
                }
            }
            // Coming back from Settings, where the camera may just have been allowed.
            .onChange(of: scenePhase) { _, phase in
                if phase == .active { cameraStatus = AVCaptureDevice.authorizationStatus(for: .video) }
            }
            .onChange(of: photo) { _, item in
                guard let item else { return }
                photo = nil
                // There is one Lux reader, and the photo needs it now.
                isReadingLux = false
                Task {
                    guard let data = try? await item.loadTransferable(type: Data.self) else { notice = .noCodeInPhoto; return }
                    // A colour code takes many looks at a full-size photo, so it is read off the main thread.
                    // The small QR code in the middle of a dense code doesn't count: it holds no nano app.
                    // Neither does the one beside a Lux code, but it says that there is one to look for first.
                    let all = await Task.detached { qrTexts(inImage: data) }.value
                    let texts = all.filter { !Dense.isMarker($0) && !LuxCode.isMarker($0) }
                    if texts.isEmpty || all.contains(where: { LuxCode.isMarker($0) }) {
                        notice = .working
                        switch await LuxCode.read(data) {
                        case .packed(let packed): open(.success(packed)); return
                        case .otherFile: notice = .luxOther; return
                        case .unreadable: notice = .luxMissed("L1"); return
                        case .nothing: break
                        }
                    }
                    if !texts.isEmpty {
                        read(texts, fromCamera: false)
                    } else {
                        // No QR code with something in it, and no Lux code: it may be a dense code.
                        densePicture = 0
                        let dense = await Task.detached { denseCode(inImage: data) }.value
                        if case .failure(let miss) = dense, miss.stage == .noCode { notice = .noCodeInPhoto } else { open(dense) }
                    }
                }
            }
    }

    @ViewBuilder private var camera: some View {
        if !DataScannerViewController.isSupported {
            ContentUnavailableView("No camera here", systemImage: "camera",
                                   description: Text("Use the photo button to scan a saved picture."))
                .environment(\.colorScheme, .dark)
        } else if cameraStatus == .denied || cameraStatus == .restricted {
            ContentUnavailableView {
                Label("Camera is off", systemImage: "camera")
            } description: {
                Text("Allow the camera in Settings to scan codes.")
            } actions: {
                Button("Open Settings") { openURL(URL(string: UIApplication.openSettingsURLString)!) }
                    .buttonStyle(.ink(fill: .white, text: Brand.ink))
            }
            .environment(\.colorScheme, .dark)
        } else if cameraStatus == .authorized && isReadingLux {
            // The whole width of what this camera sees, as a square: the Lux code may fill all of it.
            LuxView(zoom: luxZoom, onProgress: { luxProgressed($0) }, onRead: { luxArrived($0) }, onFailure: { missedLux("LC") })
                .aspectRatio(1, contentMode: .fit)
                .overlay { RoundedRectangle(cornerRadius: 20).strokeBorder(.white.opacity(0.7), lineWidth: 2).padding(6) }
                // Under the buttons at the top, so that the card at the bottom leaves it free.
                .padding(.top, 110)
                .frame(maxHeight: .infinity, alignment: .top)
        } else if cameraStatus == .authorized && isReceiving && !plainOnly {
            BeamView(onTexts: { beamReads += 1; read($0, fromCamera: true) })
        } else if cameraStatus == .authorized {
            ScannerView(isActive: isActive && scenePhase == .active && received == nil, colorRetry: colorRetry, colorFresh: colorFresh,
                        onScan: { read($0, fromCamera: !$1) },
                        onColorMiss: { if isActive { notice = .colorMissed($0) } },
                        onDense: { if isActive { open($0, picture: $1, asked: $2) } },
                        onDenseSeen: { picture in
                            if isActive {
                                densePicture = picture
                                notice = .working
                            }
                        },
                        onDenseRead: { note in
                            if isActive { lastDense = note }
                        },
                        onLuxSeen: { sawLux($0) })
        } else {
            Color.black   // not asked yet
        }
    }

    /// Takes a picture and reads a colour code, a dense code or a Lux code from it. The camera can miss the first
    /// and never notices the second by itself. It sits at the bottom right, where a thumb reaches.
    @ViewBuilder private var pictureButton: some View {
        if cameraStatus == .authorized && DataScannerViewController.isSupported {
            Button {
                densePicture = 0
                notice = .working
                colorFresh += 1
            } label: {
                Label("Read a colour, dense or Lux code", systemImage: "camera.filters")
                    .labelStyle(.iconOnly)
                    .font(.title3.weight(.semibold))
                    .foregroundStyle(.white)
                    .frame(width: 56, height: 56)
                    .background(Brand.ink, in: .circle)
                    .overlay(Circle().strokeBorder(.white.opacity(0.6), lineWidth: 1.5))
            }
            .disabled(notice == .working)
        }
    }

    private var topBar: some View {
        HStack(spacing: 10) {
            Button("Close Camera", systemImage: "xmark", action: onClose)
                .labelStyle(.iconOnly)
                .font(.body.weight(.bold))
                .foregroundStyle(.white)
                .frame(width: 44, height: 44)
                .background(Brand.ink, in: .circle)
                .contentShape(.circle)
            Spacer()
            // The system paste button reads the clipboard without a permission prompt.
            PasteButton(payloadType: String.self) { texts in
                Task { @MainActor in onPaste(texts.first ?? "") }
            }
            .labelStyle(.iconOnly)
            .buttonBorderShape(.capsule)
            .tint(Brand.ink)
            PhotosPicker(selection: $photo, matching: .images) {
                Label("Choose a photo", systemImage: "photo")
                    .labelStyle(.iconOnly)
                    .font(.body.weight(.semibold))
                    .foregroundStyle(.white)
                    .frame(width: 44, height: 44)
                    .background(Brand.ink, in: .circle)
            }
        }
        .padding(.horizontal)
        .padding(.top, 4)
    }

    /// A solid card over the camera. A link’s address shows before the button, so people can see where it goes.
    private func card(_ notice: Notice) -> some View {
        VStack(spacing: 8) {
            switch notice {
            case .link(let url):
                Text("No app inside this one").font(.headline)
                Text("It’s a web link to").font(.subheadline).foregroundStyle(.secondary)
                Text(url.host() ?? "").font(.title3.bold()).lineLimit(2)
                Text(url.absoluteString).font(.footnote).foregroundStyle(.secondary).lineLimit(2).truncationMode(.middle)
                Button { openURL(url) } label: {
                    Label("Open in Safari", systemImage: "safari").frame(maxWidth: .infinity)
                }
                .buttonStyle(.ink)
                .padding(.top, 6)
            case .damaged:
                Text("This code is damaged").font(.headline)
                Text("Part of the nano app is missing. Try again closer, or in better light.")
                    .font(.subheadline).foregroundStyle(.secondary)
                code("A1")
            case .other:
                Text("No app inside this one").font(.headline)
                Text("It isn’t a web link either. Try it in your iPhone’s Camera app.")
                    .font(.subheadline).foregroundStyle(.secondary)
                code("Q1")
            case .noCodeInPhoto:
                Text("No QR code in that photo").font(.headline)
                code("P1")
            case .colorMissed(let missing):
                Text("Couldn’t read this colour code").font(.headline)
                Text("Bitzy has \(3 - missing.count) of its 3 layers. Missing: \(missing.formatted(.list(type: .and))). Fill the screen with the code, hold still and try again. It keeps the layers it has.")
                    .font(.subheadline).foregroundStyle(.secondary)
                // The inks still missing, by their first letters.
                code("C\(3 - missing.count)-" + missing.map { $0.prefix(1).uppercased() }.joined())
                Button {
                    self.notice = nil
                    colorRetry += 1
                } label: {
                    Label("Try again", systemImage: "camera").frame(maxWidth: .infinity)
                }
                .buttonStyle(.ink)
                .padding(.top, 6)
            case .fileDamaged:
                Text("The file didn’t arrive whole").font(.headline)
                Text("What arrived doesn’t match its fingerprint, so Bitzy has thrown it away. Keep the code in view and it will be read again.")
                    .font(.subheadline).foregroundStyle(.secondary)
                code("F1")
            case .luxMissed(let what):
                Text("Couldn’t read this Lux code").font(.headline)
                Text("Turn the other screen’s brightness up and its night mode off, fit all four corners in the square, and hold still.")
                    .font(.subheadline).foregroundStyle(.secondary)
                code(what)
                Button { startLux(mark: nil) } label: {
                    Label("Try again", systemImage: "camera").frame(maxWidth: .infinity)
                }
                .buttonStyle(.ink)
                .padding(.top, 6)
            case .luxOther:
                Text("No app inside this one").font(.headline)
                Text("It’s a Lux code that holds another kind of file.")
                    .font(.subheadline).foregroundStyle(.secondary)
                code("L2")
            case .working:
                Text("Reading the picture").font(.headline)
                ProgressView().padding(.vertical, 4)
                if densePicture > 0 {
                    Text("Picture \(densePicture) of \(ScannerView.pictures). Hold still.")
                        .font(.subheadline).foregroundStyle(.secondary)
                } else {
                    Text("Hold still. A dense code can take two pictures.")
                        .font(.subheadline).foregroundStyle(.secondary)
                }
                // Which picture it is on, to say where a read that never ends got to.
                code("W\(densePicture)")
            case .denseMissed(let miss, let picture):
                switch miss.stage {
                case .noPicture:
                    Text("The camera gave no picture").font(.headline)
                    Text("Bitzy asked the camera for a still picture and didn’t get one. Try again.")
                        .font(.subheadline).foregroundStyle(.secondary)
                case .noCode:
                    Text("No code in that picture").font(.headline)
                    Text("Bitzy found no colour code and no dense code. Fill most of the screen with the code and try again.")
                        .font(.subheadline).foregroundStyle(.secondary)
                case .noHeader:
                    Text("Couldn’t read this dense code").font(.headline)
                    Text("Bitzy found a frame but couldn’t tell what kind of code is inside. Keep the whole code in view, flat and sharp, and try again.")
                        .font(.subheadline).foregroundStyle(.secondary)
                case .unreadable:
                    Text("Couldn’t read this dense code").font(.headline)
                    Text("Bitzy found the code but not all of what is inside. Fill the screen with it, keep it flat and sharp, and try again.")
                        .font(.subheadline).foregroundStyle(.secondary)
                }
                code(miss.code)
                Button {
                    densePicture = 0
                    self.notice = .working
                    colorFresh += 1
                } label: {
                    Label("Try again", systemImage: "camera").frame(maxWidth: .infinity)
                }
                .buttonStyle(.ink)
                .padding(.top, 6)
                // The picture that didn't read, to send to whoever is looking into why.
                if let picture {
                    ShareLink(item: picture) {
                        Label("Share the picture", systemImage: "square.and.arrow.up")
                    }
                    .font(.subheadline.weight(.semibold))
                    .frame(minHeight: 44)
                }
            case .justClosed(let found):
                Text("You just closed \(found.app.title)").font(.headline)
                Text("Its code is still in view.").font(.subheadline).foregroundStyle(.secondary)
                code("J1")
                Button {
                    self.notice = nil
                    onFound(found)
                } label: {
                    Label("Open it again", systemImage: "arrow.counterclockwise").frame(maxWidth: .infinity)
                }
                .buttonStyle(.ink)
                .padding(.top, 6)
            }
            Button("Dismiss") {
                if case .justClosed(let found) = notice { hushed = found.id }
                self.notice = nil
            }
                .font(.subheadline.weight(.semibold))
                .frame(minHeight: 44)
        }
        .multilineTextAlignment(.center)
        .padding(.horizontal, 20)
        .padding(.top, 20)
        .padding(.bottom, 8)
        .frame(maxWidth: .infinity)
        .background(Color(.systemBackground), in: .rect(cornerRadius: 24))
    }

    /// A short code under a card that says exactly what went wrong, to read out when reporting it.
    /// `reader/TESTING.md` lists what each one means.
    private func code(_ text: String) -> some View {
        Text("Code \(text)")
            .font(.footnote.monospaced())
            .foregroundStyle(.secondary)
            .textSelection(.enabled)
    }

    /// What shows while a moving code is being gathered.
    private func receiving(_ beam: BeamProgress) -> some View {
        VStack(spacing: 8) {
            Text(beam.isFile ? "Receiving a file" : "Reading a moving code").font(.headline)
            ProgressView(value: beam.fraction)
            // The percent sign comes from the formatter: typed into this text it would be read as a placeholder.
            Text("\(beam.fraction.formatted(.percent.precision(.fractionLength(0)))) of \(beam.sizeText). Keep the whole code in view.")
                .font(.subheadline).foregroundStyle(.secondary).monospacedDigit()
            // How fast it is going and how long is left, once a few seconds have shown that.
            if let speed = beam.speedText {
                Text(speed).font(.footnote.monospaced()).foregroundStyle(.secondary)
            }
            Button("Cancel") {
                refused = (beam.stream, Date.now)
                gatherer.drop()
                isReceiving = false
            }
            .font(.subheadline.weight(.semibold))
            .frame(minHeight: 44)
        }
        .multilineTextAlignment(.center)
        .padding(.horizontal, 20)
        .padding(.top, 20)
        .padding(.bottom, 8)
        .frame(maxWidth: .infinity)
        .background(Color(.systemBackground), in: .rect(cornerRadius: 24))
    }

    /// What shows while the Lux camera is running.
    private var readingLux: some View {
        VStack(spacing: 8) {
            HStack {
                Text("Reading a Lux code").font(.headline)
                Spacer()
                // Closer without zoom, or further away with it: which one is sharper depends on the iPhone.
                Picker("Zoom", selection: $luxZoom) {
                    ForEach(LuxView.zoomSteps, id: \.self) { Text("\(Int($0))×").tag($0) }
                }
                .pickerStyle(.segmented)
                .frame(width: 110)
            }
            ProgressView(value: lux?.signal ?? 0)
            Text(lux?.tip ?? LuxProgress.firstTip)
                .font(.subheadline).foregroundStyle(.secondary)
                .frame(minHeight: 40)
            if let lux { code(lux.code) }
            Button("Cancel") {
                luxRefused = (luxMark, .now)
                isReadingLux = false
            }
            .font(.subheadline.weight(.semibold))
            .frame(minHeight: 44)
        }
        .multilineTextAlignment(.center)
        .padding(.horizontal, 20)
        .padding(.top, 20)
        .padding(.bottom, 8)
        .frame(maxWidth: .infinity)
        .background(Color(.systemBackground), in: .rect(cornerRadius: 24))
    }

    /// The ordinary camera noticed a Lux code, by the small QR code beside it or in a picture that was asked for.
    private func sawLux(_ mark: String?) {
        guard isActive, received == nil, !isReadingLux else { return }
        if let mark {
            // One read before opens from memory, unless it was only just closed.
            if let last = luxRead, last.mark == mark {
                open(.success(last.data), asked: false)
                return
            }
            // One that was just turned down stays quiet while it is still in view.
            if let turnedDown = luxRefused, turnedDown.mark == nil || turnedDown.mark == mark, Date.now.timeIntervalSince(turnedDown.seen) < 3 {
                luxRefused?.seen = .now
                return
            }
        }
        startLux(mark: mark)
    }

    private func startLux(mark: String?) {
        luxRefused = nil
        luxMark = mark
        lux = nil
        luxSeen = .now
        notice = nil
        isReceiving = false
        isReadingLux = true
    }

    private func luxProgressed(_ progress: LuxProgress) {
        guard isReadingLux else { return }
        if progress.isInView { luxSeen = .now }
        // Many a second arrive while nothing is in view, and most say the same.
        if progress != lux { lux = progress }
    }

    /// The Lux camera has read a code to its end.
    private func luxArrived(_ content: LuxCode.Content) {
        guard isReadingLux else { return }
        isReadingLux = false
        guard isActive else { return }
        switch content {
        case .packed(let data):
            luxRead = (LuxCode.marker(for: data), data)
            open(.success(data))
        default:
            luxRefused = (luxMark, .now)
            notice = .luxOther
        }
    }

    private func missedLux(_ what: String) {
        guard isReadingLux else { return }
        luxRefused = (luxMark, .now)
        isReadingLux = false
        notice = .luxMissed(what)
    }

    /// Takes in packets of a moving code from either camera. The gatherer does the sums and says when
    /// the whole of it has arrived.
    private func receive(_ packets: [BeamPacket]) {
        var wanted: [BeamPacket] = []
        for packet in packets {
            // One that was just turned down, or a file that was just received, stays quiet while it is
            // still in view.
            if let turnedDown = refused, turnedDown.stream == packet.stream {
                if Date.now.timeIntervalSince(turnedDown.seen) < 3 {
                    refused?.seen = .now
                    continue
                }
                refused = nil
            }
            // A nano app already gathered opens from memory, unless it was only just closed.
            if let done = beamed, done.stream == packet.stream, !packet.isFile {
                if pause.value.shouldSkip(done.found.id) {
                    if hushed != done.found.id { notice = .justClosed(done.found) }
                } else {
                    hushed = nil
                    notice = nil
                    isReceiving = false
                    onFound(done.found)
                }
                return
            }
            // Too big, or empty: left alone, as it was before files.
            if BeamCollector.takes(packet) { wanted.append(packet) }
        }
        guard !wanted.isEmpty else { return }
        lastPacket = .now
        notice = nil
        isReceiving = true
        gatherer.take(wanted)
    }

    /// A moving code has all arrived.
    private func arrived(_ arrival: BeamArrival) {
        isReceiving = false
        // If the camera is no longer in front, what arrived is let go.
        guard isActive else { return }
        switch arrival {
        case .app(let stream, let packed):
            guard let app = try? MiniApp(packed: packed) else {
                notice = .damaged
                return
            }
            let found = Found(app: app, size: packed.count)
            beamed = (stream, found)
            hushed = nil
            onFound(found)
        case .file(let stream, let file):
            // Its code stays quiet while the file is on show, and after, until it has been out of view.
            refused = (stream, .now)
            notice = nil
            received = file
        case .damaged(let isFile):
            notice = isFile ? .fileDamaged : .damaged
        }
    }

    /// Opens the nano app a dense code or a Lux code held, or says that the code didn't read.
    /// `asked` is false when the live camera saw the code by itself, and then a code that was just
    /// closed stays shut, as any other does.
    private func open(_ dense: Result<Data, Dense.Miss>, picture: URL? = nil, asked: Bool = true) {
        let data: Data
        switch dense {
        case .success(let bytes): data = bytes
        case .failure(let miss):
            lastDense = ""
            notice = .denseMissed(miss, picture: picture)
            return
        }
        let found: Found
        if let last = densed, last.data == data {
            found = last.found
        } else {
            guard let app = try? MiniApp(packed: data) else {
                notice = .damaged
                return
            }
            found = Found(app: app, size: data.count)
            densed = (data, found)
        }
        if !asked && pause.value.shouldSkip(found.id) {
            if hushed != found.id {
                notice = .justClosed(found)
            } else if notice == .working {
                // Its card was dismissed, so it stays shut, but the picture is not still being read.
                notice = nil
            }
            return
        }
        hushed = nil
        notice = nil
        onFound(found)
    }

    private func read(_ texts: [String], fromCamera: Bool) {
        // Nothing is read while a file that just arrived is on show.
        guard isActive, received == nil else { return }
        // Whatever was read answers a picture that was asked for.
        if notice == .working { notice = nil }
        var texts = texts
        // Packets of a moving code are gathered, not opened one by one.
        if fromCamera {
            let packets = texts.compactMap { BeamPacket(text: $0) }
            if !packets.isEmpty { receive(packets) }
            texts.removeAll { Beam.isPacket($0) }
        }
        guard !texts.isEmpty else { return }
        switch ScanResult(texts) {
        case .app(let app):
            // A code that was just closed stays quiet while it is still in view.
            if fromCamera && pause.value.shouldSkip(app.id) {
                // Say why nothing opens, with a way to open it anyway.
                if hushed != app.id, let found = Found(in: texts) { notice = .justClosed(found) }
                return
            }
            hushed = nil
            notice = nil
            if let found = Found(in: texts) { onFound(found) }
        case .link(let url): notice = .link(url)
        case .damaged: notice = .damaged
        case .other: notice = .other
        }
    }
}
