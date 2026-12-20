import SwiftUI
import WebKit

struct PlayerView: View {
    let app: MiniApp
    let library: Library
    @Environment(\.dismiss) private var dismiss
    @State private var failed = false

    var body: some View {
        ZStack(alignment: .topTrailing) {
            SandboxedWebView(app: app, library: library, failed: $failed)
                .ignoresSafeArea()
            if failed {
                ContentUnavailableView("Couldn’t start this nano app", systemImage: "exclamationmark.triangle")
            }
            Button("Close", systemImage: "xmark") { dismiss() }
                .labelStyle(.iconOnly)
                .font(.title2.bold())
                .frame(width: 60, height: 60)
                .background(.thinMaterial, in: .circle)
                .contentShape(.circle)
                .padding(.horizontal)
        }
        .background(.black)
        .statusBarHidden()
        .persistentSystemOverlays(.hidden)
    }
}

/// Runs a page from memory with no network and only its own storage. QR codes come from
/// anywhere, so a scanned page must not be able to reach out.
struct SandboxedWebView: UIViewRepresentable {
    let app: MiniApp
    let library: Library
    @Binding var failed: Bool

    /// One rule per scheme: WebKit rejects the whole list if a filter uses `|`.
    static let blockNetwork = """
    [{"trigger":{"url-filter":"^https?://"},"action":{"type":"block"}},
     {"trigger":{"url-filter":"^wss?://"},"action":{"type":"block"}},
     {"trigger":{"url-filter":"^ftp://"},"action":{"type":"block"}}]
    """

    /// Gives pages `mini(name, value)`. Location goes through it too: every nano app shares one web
    /// address, so WebKit's own location prompt could carry one app's answer over to the next.
    static let bridge = """
    Object.defineProperty(Navigator.prototype, 'geolocation', { value: undefined });
    if (window === top) window.mini = (name, value = null) => webkit.messageHandlers.mini.postMessage({ name, value });
    """

    func makeCoordinator() -> Coordinator { Coordinator(app: app, library: library) }

    func makeUIView(context: Context) -> WKWebView {
        let configuration = WKWebViewConfiguration()
        configuration.websiteDataStore = app.dataStore
        configuration.allowsInlineMediaPlayback = true
        configuration.userContentController.addScriptMessageHandler(context.coordinator, contentWorld: .page, name: "mini")
        configuration.userContentController.addUserScript(WKUserScript(source: Self.bridge, injectionTime: .atDocumentStart, forMainFrameOnly: false))
        let view = WKWebView(frame: .zero, configuration: configuration)
        view.navigationDelegate = context.coordinator
        view.uiDelegate = context.coordinator
        view.scrollView.contentInsetAdjustmentBehavior = .never
        view.isOpaque = false
        view.backgroundColor = .black

        Task {
            do {
                let rules = try await WKContentRuleListStore.default()
                    .compileContentRuleList(forIdentifier: "offline", encodedContentRuleList: Self.blockNetwork)
                guard let rules else { failed = true; return }
                view.configuration.userContentController.add(rules)
                view.loadHTMLString(app.html, baseURL: MiniApp.pageURL)
            } catch {
                failed = true   // never run a page without the block in place
            }
        }
        return view
    }

    func updateUIView(_ view: WKWebView, context: Context) {}

    static func dismantleUIView(_ view: WKWebView, coordinator: Coordinator) {
        coordinator.hardware.stop()
        view.configuration.userContentController.removeAllScriptMessageHandlers()
    }

    final class Coordinator: NSObject, WKNavigationDelegate, WKUIDelegate, WKScriptMessageHandlerWithReply {
        private let app: MiniApp
        private let library: Library
        init(app: MiniApp, library: Library) {
            self.app = app
            self.library = library
        }

        /// Asks once per sensor. “Allow” is remembered; “Don’t Allow” lasts until the nano app is closed.
        private var answers: [Hardware.Sensor: Task<Bool, Never>] = [:]
        private func allow(_ sensor: Hardware.Sensor, in webView: WKWebView?) async -> Bool {
            if library.isAllowed(sensor, for: app) { return true }
            let answer = answers[sensor] ?? Task { await ask(sensor, in: webView) }
            answers[sensor] = answer
            let allowed = await answer.value
            if allowed { library.allow(sensor, for: app) }
            return allowed
        }

        private func ask(_ sensor: Hardware.Sensor, in webView: WKWebView?) async -> Bool {
            var presenter = webView?.window?.rootViewController
            // Wait for an earlier question to close before showing the next one.
            while presenter?.topmost is UIAlertController { try? await Task.sleep(for: .milliseconds(200)) }
            presenter = presenter?.topmost
            guard let presenter else { return false }
            return await withCheckedContinuation { reply in
                let alert = UIAlertController(title: "Let “\(app.title)” \(sensor.question)?", message: sensor.detail, preferredStyle: .alert)
                alert.addAction(UIAlertAction(title: "Don’t Allow", style: .cancel) { _ in reply.resume(returning: false) })
                alert.addAction(UIAlertAction(title: "Allow", style: .default) { _ in reply.resume(returning: true) })
                presenter.present(alert, animated: true)
            }
        }

        /// Without these three, WebKit skips `alert()`, `confirm()` and `prompt()` without showing anything.
        private func present(_ alert: UIAlertController, in webView: WKWebView) async -> Bool {
            var presenter = webView.window?.rootViewController
            while presenter?.topmost is UIAlertController { try? await Task.sleep(for: .milliseconds(200)) }
            presenter = presenter?.topmost
            guard let presenter else { return false }
            presenter.present(alert, animated: true)
            return true
        }

        func webView(_ webView: WKWebView, runJavaScriptAlertPanelWithMessage message: String, initiatedByFrame frame: WKFrameInfo) async {
            await withCheckedContinuation { (reply: CheckedContinuation<Void, Never>) in
                let alert = UIAlertController(title: app.title, message: message, preferredStyle: .alert)
                alert.addAction(UIAlertAction(title: "OK", style: .default) { _ in reply.resume() })
                Task { if await !present(alert, in: webView) { reply.resume() } }
            }
        }

        func webView(_ webView: WKWebView, runJavaScriptConfirmPanelWithMessage message: String, initiatedByFrame frame: WKFrameInfo) async -> Bool {
            await withCheckedContinuation { reply in
                let alert = UIAlertController(title: app.title, message: message, preferredStyle: .alert)
                alert.addAction(UIAlertAction(title: "Cancel", style: .cancel) { _ in reply.resume(returning: false) })
                alert.addAction(UIAlertAction(title: "OK", style: .default) { _ in reply.resume(returning: true) })
                Task { if await !present(alert, in: webView) { reply.resume(returning: false) } }
            }
        }

        func webView(_ webView: WKWebView, runJavaScriptTextInputPanelWithPrompt prompt: String, defaultText: String?,
                     initiatedByFrame frame: WKFrameInfo) async -> String? {
            await withCheckedContinuation { reply in
                let alert = UIAlertController(title: app.title, message: prompt, preferredStyle: .alert)
                alert.addTextField { $0.text = defaultText }
                alert.addAction(UIAlertAction(title: "Cancel", style: .cancel) { _ in reply.resume(returning: nil) })
                alert.addAction(UIAlertAction(title: "OK", style: .default) { [weak alert] _ in
                    reply.resume(returning: alert?.textFields?.first?.text ?? "")
                })
                Task { if await !present(alert, in: webView) { reply.resume(returning: nil) } }
            }
        }

        /// Without this, WebKit turns down every request for the motion sensors and never asks.
        func webView(_ webView: WKWebView, requestDeviceOrientationAndMotionPermissionFor origin: WKSecurityOrigin,
                     initiatedByFrame frame: WKFrameInfo, decisionHandler: @escaping @MainActor (WKPermissionDecision) -> Void) {
            Task { decisionHandler(await allow(.motion, in: webView) ? .grant : .deny) }
        }

        func webView(_ webView: WKWebView, requestMediaCapturePermissionFor origin: WKSecurityOrigin, initiatedByFrame frame: WKFrameInfo,
                     type: WKMediaCaptureType, decisionHandler: @escaping @MainActor (WKPermissionDecision) -> Void) {
            Task {
                var allowed = true
                if type != .microphone { allowed = await allow(.camera, in: webView) }
                if allowed, type != .camera { allowed = await allow(.microphone, in: webView) }
                decisionHandler(allowed ? .grant : .deny)
            }
        }

        /// Answers `mini(name, value)` calls from the page.
        let hardware = Hardware()
        func userContentController(_ controller: WKUserContentController, didReceive message: WKScriptMessage,
                                   replyHandler: @escaping @MainActor @Sendable (Any?, String?) -> Void) {
            guard message.frameInfo.isMainFrame, let body = message.body as? [String: Any], let name = body["name"] as? String else {
                return replyHandler(nil, "Not allowed.")
            }
            hardware.consent = { [weak self, weak view = message.webView] in await self?.allow($0, in: view) ?? false }
            Task {
                do { replyHandler(try await hardware.call(name, body["value"]), nil) }
                catch { replyHandler(nil, error.localizedDescription) }
            }
        }

        /// Pages stay in memory: allow only the page itself, about:, data: and blob:.
        func webView(_ webView: WKWebView, decidePolicyFor action: WKNavigationAction) async -> WKNavigationActionPolicy {
            let url = action.request.url
            return url == MiniApp.pageURL || ["about", "data", "blob"].contains(url?.scheme ?? "about") ? .allow : .cancel
        }
    }
}

private extension UIViewController {
    var topmost: UIViewController { presentedViewController?.topmost ?? self }
}
