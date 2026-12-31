import SwiftUI
import UIKit

/// Edit mode on the home screen: what’s selected, what’s being dragged and where it would land.
/// Positions are in the `home` coordinate space.
@Observable
final class HomeEditor {
    struct Drag: Equatable {
        let id: UUID
        let start: CGPoint
        let grab: CGSize        // from the icon’s center to the finger
        var finger: CGPoint
        var hasMoved = false
        var center: CGPoint { CGPoint(x: finger.x - grab.width, y: finger.y - grab.height) }
    }

    private enum Target: Equatable {
        case beside(UUID, after: Bool), into(UUID), outOfFolder
    }

    nonisolated static var space: NamedCoordinateSpace { .named("home") }
    let library: Library
    init(library: Library) { self.library = library }

    private(set) var isEditing = false
    private(set) var drag: Drag?
    private(set) var folderTarget: UUID?
    var selection: Set<UUID> = []
    var openFolder: UUID?
    var isNaming = false
    var addingToHomeScreen: MiniApp?
    /// Apps waiting for a yes before they’re deleted.
    var deleting: Set<UUID> = []

    @ObservationIgnored var homeFrames: [UUID: CGRect] = [:]
    @ObservationIgnored var folderFrames: [UUID: CGRect] = [:]
    @ObservationIgnored var folderPanel = CGRect.zero
    @ObservationIgnored var size = CGSize.zero
    @ObservationIgnored private var pending: (target: Target, task: Task<Void, Never>)?
    @ObservationIgnored private var scrolling: Task<Void, Never>?

    private var frames: [UUID: CGRect] { openFolder == nil ? homeFrames : folderFrames }
    private var visible: [UUID] {
        if let openFolder { library.item(openFolder)?.apps ?? [] } else { library.home.map(\.id) }
    }

    func edit() { withAnimation(.snappy) { isEditing = true } }

    func done() {
        cancelDrag()
        withAnimation(.snappy) {
            isEditing = false
            isNaming = false
            selection = []
        }
    }

    func closeFolder() {
        withAnimation(.snappy) {
            openFolder = nil
            isNaming = false
        }
    }

    /// Opens a folder ready for a new name.
    func name(_ folder: UUID) {
        withAnimation(.snappy) {
            isEditing = true
            openFolder = folder
            isNaming = true
        }
    }

    // MARK: Organizing

    /// Sorts everything into a folder for each category, as the library has them.
    func organizeByCategory() {
        Task {
            // The library's file is well over a megabyte, so it is read off the main thread.
            let categories = await Task.detached { ExploreApp.categories() }.value
            closeFolder()
            withAnimation(.snappy) { library.organizeByCategory(categories) }
        }
    }

    func organizeByUse() {
        closeFolder()
        withAnimation(.snappy) { library.organizeByUse() }
    }

    func undoOrganizing() {
        closeFolder()
        withAnimation(.snappy) { library.undoOrganizing() }
    }

    // MARK: Tapping

    func item(at point: CGPoint) -> UUID? {
        visible.first { frames[$0]?.contains(point) == true }
    }

    func tap(_ id: UUID) {
        if library.item(id)?.isFolder == true {
            withAnimation(.snappy) { openFolder = id }
        } else if selection.remove(id) == nil {
            selection.insert(id)
        }
    }

    /// Taps the minus button or the icon, whichever is at `point`.
    func tap(at point: CGPoint) {
        guard let id = item(at: point), let frame = frames[id] else { return }
        let onBadge = point.x < frame.midX - 12 && point.y < frame.minY + 24
        if onBadge, library.app(id) != nil, !selection.contains(id) { deleting = [id] } else { tap(id) }
    }

    func deleteConfirmed() {
        let gone = deleting.compactMap(library.app)
        withAnimation(.snappy) {
            library.remove(deleting)
            selection.subtract(deleting)
            deleting = []
            if let folder = openFolder, library.item(folder) == nil { openFolder = nil }
        }
        if library.apps.isEmpty { done() }
        Task { for app in gone { await app.eraseStorage() } }
    }

    /// The selected apps in the order they appear on screen.
    var selectedInOrder: [UUID] { library.home.flatMap(\.apps).filter(selection.contains) }

    func moveSelection(to folder: UUID) {
        withAnimation(.snappy) {
            library.put(selectedInOrder, into: folder)
            finishMovingSelection()
        }
    }

    func moveSelectionToNewFolder() {
        guard let folder = library.newFolder(with: selectedInOrder) else { return }
        finishMovingSelection()
        name(folder)
    }

    func moveSelectionToHome() {
        withAnimation(.snappy) {
            library.moveToHome(selectedInOrder.reversed())
            finishMovingSelection()
        }
    }

    private func finishMovingSelection() {
        selection = []
        openFolder = nil
    }

    // MARK: Dragging

    func beginDrag(at point: CGPoint) {
        guard isEditing, let id = item(at: point), let frame = frames[id] else { return }
        let center = CGPoint(x: frame.midX, y: frame.minY + HomeTile.iconSize / 2)
        isNaming = false
        withAnimation(.snappy(duration: 0.2)) {
            drag = Drag(id: id, start: point, grab: CGSize(width: point.x - center.x, height: point.y - center.y), finger: point)
        }
    }

    /// `scroll` nudges the list under the finger and says whether it moved.
    func moveDrag(to point: CGPoint, scroll: @escaping (CGFloat) -> Bool = { _ in false }) {
        guard var moving = drag else { return }
        moving.finger = point
        if hypot(point.x - moving.start.x, point.y - moving.start.y) > 6 { moving.hasMoved = true }
        drag = moving
        guard moving.hasMoved else { return }
        aim()
        scrollIfNearEdge(scroll)
    }

    func endDrag() {
        guard let drag else { return }
        stopTimers()
        guard drag.hasMoved else {
            self.drag = nil
            return tap(at: drag.start)
        }
        let target = target(for: drag)
        if case .into(let other) = target, folderTarget == other || library.item(other)?.isFolder == true {
            let isNew = library.item(other)?.isFolder != true
            withAnimation(.snappy) {
                let folder = library.put([drag.id], into: other)
                folderTarget = nil
                self.drag = nil
                selection.remove(drag.id)
                if isNew, let folder { name(folder) }
            }
            return
        }
        if case .beside = target, let target { land(target) }
        folderTarget = nil
        settle()
    }

    func cancelDrag() {
        stopTimers()
        drag = nil
        folderTarget = nil
    }

    /// Glides the icon into its spot.
    private func settle() {
        guard var moving = drag else { return }
        let id = moving.id
        if let frame = frames[id] {
            moving.finger = CGPoint(x: frame.midX + moving.grab.width, y: frame.minY + HomeTile.iconSize / 2 + moving.grab.height)
        }
        withAnimation(.snappy(duration: 0.25)) { drag = moving } completion: { [self] in
            if drag == moving { drag = nil }
        }
    }

    private func target(for drag: Drag) -> Target? {
        if openFolder != nil, !folderPanel.contains(drag.finger) { return .outOfFolder }
        let point = drag.center
        let others = visible.filter { $0 != drag.id }
        let canJoin = openFolder == nil && library.item(drag.id)?.isFolder != true
        for id in others {
            guard let frame = frames[id], frame.insetBy(dx: -6, dy: -10).contains(point) else { continue }
            // Over the middle of an icon means “into”; over its sides means “next to”.
            if canJoin, abs(point.x - frame.midX) < 20, abs(point.y - frame.minY - HomeTile.iconSize / 2) < 32 { return .into(id) }
            return .beside(id, after: point.x > frame.midX)
        }
        if let last = others.last, let frame = frames[last],
           point.y > frame.maxY || (point.y > frame.minY && point.x > frame.maxX) {
            return .beside(last, after: true)
        }
        return nil
    }

    /// Waits a moment before icons make room, so passing over them doesn’t shuffle everything.
    private func aim() {
        guard let drag else { return }
        let target = target(for: drag)
        guard target != pending?.target else { return }
        pending?.task.cancel()
        pending = nil
        if folderTarget != nil { withAnimation(.snappy(duration: 0.2)) { folderTarget = nil } }
        guard let target else { return }
        pending = (target, Task { [weak self] in
            try? await Task.sleep(for: .milliseconds(300))
            guard !Task.isCancelled else { return }
            self?.land(target)
        })
    }

    private func land(_ target: Target) {
        guard let drag else { return }
        withAnimation(.snappy) {
            switch target {
            case .into(let id):
                folderTarget = id
            case .beside(let id, let after):
                library.move(drag.id, beside: id, after: after)
            case .outOfFolder:
                library.moveToHome([drag.id])
                openFolder = nil
            }
        }
    }

    private func scrollIfNearEdge(_ scroll: @escaping (CGFloat) -> Bool) {
        guard speed != 0 else {
            scrolling?.cancel()
            scrolling = nil
            return
        }
        guard scrolling == nil else { return }
        scrolling = Task { [weak self] in
            while !Task.isCancelled, let self, speed != 0, scroll(speed) {
                aim()
                try? await Task.sleep(for: .milliseconds(16))
            }
            if !Task.isCancelled { self?.scrolling = nil }
        }
    }

    /// Points per frame, faster closer to the edge.
    private var speed: CGFloat {
        guard let y = drag?.finger.y else { return 0 }
        let edge: CGFloat = 50
        if y < edge { return -min(edge - y, edge) / 5 }
        if y > size.height - edge { return min(y - size.height + edge, edge) / 5 }
        return 0
    }

    private func stopTimers() {
        pending?.task.cancel()
        pending = nil
        scrolling?.cancel()
        scrolling = nil
    }
}

/// Handles every touch on an icon in edit mode: tap to select, press briefly and drag to move.
///
/// This uses UIKit directly. SwiftUI lets a button or scroll view inside win over a gesture around it,
/// which stopped drags from starting. The recognizers sit on the whole screen, so a drag also carries
/// on while its icon moves in or out of a folder. Outside edit mode, holding an empty spot starts editing.
struct HomeTouches: UIViewRepresentable {
    let editor: HomeEditor
    let isEditing: Bool

    func makeCoordinator() -> Coordinator { Coordinator(editor: editor) }
    func makeUIView(context: Context) -> Probe { Probe(coordinator: context.coordinator) }

    func updateUIView(_ view: Probe, context: Context) {
        context.coordinator.press.minimumPressDuration = isEditing ? 0.1 : 0.5
    }

    static func dismantleUIView(_ view: Probe, coordinator: Coordinator) { coordinator.detach() }

    /// An empty view exactly as big as the `home` space. It finds the screen to listen on.
    final class Probe: UIView {
        private let coordinator: Coordinator
        init(coordinator: Coordinator) {
            self.coordinator = coordinator
            super.init(frame: .zero)
            coordinator.probe = self
            isUserInteractionEnabled = false
        }
        required init?(coder: NSCoder) { fatalError("not used") }

        override func didMoveToWindow() {
            super.didMoveToWindow()
            coordinator.detach()
            guard window != nil else { return }
            var responder: UIResponder? = self
            while let current = responder, !(current is UIViewController) { responder = current.next }
            if let screen = (responder as? UIViewController)?.view { coordinator.attach(to: screen) }
        }
    }

    final class Coordinator: NSObject, UIGestureRecognizerDelegate {
        let editor: HomeEditor
        let press = UILongPressGestureRecognizer()
        let tap = UITapGestureRecognizer()
        weak var probe: UIView?

        init(editor: HomeEditor) {
            self.editor = editor
            super.init()
            press.addTarget(self, action: #selector(pressed))
            tap.addTarget(self, action: #selector(tapped))
            for recognizer in [press, tap] { recognizer.delegate = self }
        }

        func attach(to view: UIView) { for recognizer in [press, tap] { view.addGestureRecognizer(recognizer) } }
        func detach() { for recognizer in [press, tap] { recognizer.view?.removeGestureRecognizer(recognizer) } }

        func gestureRecognizer(_ recognizer: UIGestureRecognizer, shouldReceive touch: UITouch) -> Bool {
            guard let probe, probe.bounds.contains(touch.location(in: probe)) else { return false }
            let onItem = editor.item(at: touch.location(in: probe)) != nil
            if editor.isEditing { return onItem }
            return recognizer === press && !onItem && editor.openFolder == nil && !editor.library.apps.isEmpty
        }

        /// Only scrolling competes with a drag: whichever starts first wins.
        func gestureRecognizer(_ recognizer: UIGestureRecognizer, shouldRecognizeSimultaneouslyWith other: UIGestureRecognizer) -> Bool {
            other !== press && other !== tap && !(other is UIPanGestureRecognizer)
        }

        @objc private func tapped() { editor.tap(at: tap.location(in: probe)) }

        @objc private func pressed() {
            let point = press.location(in: probe)
            switch press.state {
            case .began: editor.isEditing ? editor.beginDrag(at: point) : editor.edit()
            case .changed: editor.moveDrag(to: point) { [weak press] in press?.scrollList(by: $0) ?? false }
            case .ended: editor.endDrag()
            default: editor.cancelDrag()
            }
        }
    }
}

private extension UIGestureRecognizer {
    /// Scrolls whatever list is under the finger. Returns false at the end of it.
    func scrollList(by distance: CGFloat) -> Bool {
        var view = view?.hitTest(location(in: view), with: nil)
        while let current = view, !(current is UIScrollView) { view = current.superview }
        guard let list = view as? UIScrollView else { return false }
        let top = -list.adjustedContentInset.top
        let bottom = max(top, list.contentSize.height - list.bounds.height + list.adjustedContentInset.bottom)
        let y = min(max(list.contentOffset.y + distance, top), bottom)
        guard y != list.contentOffset.y else { return false }
        list.contentOffset.y = y
        return true
    }
}
