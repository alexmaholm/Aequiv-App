import Foundation
import UserNotifications
import WatchConnectivity

/// The connection to the watch app. Started from AppDelegate, so it also receives changes when iOS
/// launches the app in the background without any screen.
final class WatchLink: NSObject, WCSessionDelegate {
    static let shared = WatchLink()
    static let restNotification = "aequiv.rest"

    let queue = EventQueue(
        file: FileManager.default.urls(for: .applicationSupportDirectory, in: .userDomainMask)[0]
            .appendingPathComponent("watch-events.json"))
    /// Called on the main thread when new changes are stored.
    var onEvents: (() -> Void)?

    private var unsentSnapshot: String?
    private var session: WCSession { WCSession.default }

    func activate() {
        guard WCSession.isSupported() else { return }
        session.delegate = self
        session.activate()
    }

    var isAvailable: Bool {
        WCSession.isSupported() && session.activationState == .activated && session.isPaired
            && session.isWatchAppInstalled
    }
    var isReachable: Bool { isAvailable && session.isReachable }

    /// The context reaches the watch even if its app is closed. The message shows it at once if it is open.
    func send(snapshot: String) {
        DispatchQueue.main.async { [self] in
            guard isAvailable else {
                unsentSnapshot = snapshot
                return
            }
            unsentSnapshot = nil
            do {
                try session.updateApplicationContext(["snapshot": snapshot])
            } catch {
                NSLog("[watch] Kunde inte skicka passet: %@", error.localizedDescription)
            }
            if session.isReachable {
                session.sendMessage(["snapshot": snapshot], replyHandler: nil, errorHandler: nil)
            }
        }
    }

    private func receive(_ payload: [String: Any]) {
        guard let events = payload["events"] as? [String] else { return }
        // The web app is paused while the phone is locked, so a rest changed on the watch is handled here.
        if queue.add(events).contains(where: Self.changesRest) {
            UNUserNotificationCenter.current()
                .removePendingNotificationRequests(withIdentifiers: [Self.restNotification])
        }
        DispatchQueue.main.async { self.onEvents?() }
    }

    private static func changesRest(_ json: String) -> Bool {
        let event = (try? JSONSerialization.jsonObject(with: Data(json.utf8))) as? [String: Any]
        return ["rest", "finish", "stop"].contains(event?["type"] as? String)
    }

    private func sendUnsent() {
        DispatchQueue.main.async {
            if let snapshot = self.unsentSnapshot { self.send(snapshot: snapshot) }
        }
    }

    func session(_ session: WCSession, didReceiveUserInfo userInfo: [String: Any] = [:]) { receive(userInfo) }
    func session(_ session: WCSession, didReceiveMessage message: [String: Any]) { receive(message) }
    func session(
        _ session: WCSession, activationDidCompleteWith state: WCSessionActivationState, error: Error?
    ) { sendUnsent() }
    func sessionWatchStateDidChange(_ session: WCSession) { sendUnsent() }
    func sessionDidBecomeInactive(_ session: WCSession) {}
    /// The user switched to another watch.
    func sessionDidDeactivate(_ session: WCSession) { session.activate() }
}
