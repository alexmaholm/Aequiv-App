import Capacitor
import HealthKit
import UserNotifications

/// What the web app can ask for: see `WatchBridge` in src/lib/watch.ts.
@objc(WatchBridgePlugin)
class WatchBridgePlugin: CAPPlugin, CAPBridgedPlugin {
    let identifier = "WatchBridgePlugin"
    let jsName = "WatchBridge"
    let pluginMethods: [CAPPluginMethod] = [
        CAPPluginMethod(name: "status", returnType: CAPPluginReturnPromise),
        CAPPluginMethod(name: "start", returnType: CAPPluginReturnPromise),
        CAPPluginMethod(name: "send", returnType: CAPPluginReturnPromise),
        CAPPluginMethod(name: "pending", returnType: CAPPluginReturnPromise),
        CAPPluginMethod(name: "ack", returnType: CAPPluginReturnPromise),
        CAPPluginMethod(name: "scheduleRest", returnType: CAPPluginReturnPromise),
        CAPPluginMethod(name: "cancelRest", returnType: CAPPluginReturnPromise),
    ]

    private static let restId = "aequiv.rest"
    private let health = HKHealthStore()
    /// The rest asked for last. A permission question can be answered after the rest was skipped.
    private var restEndsAt: Double?

    override func load() {
        WatchLink.shared.onEvents = { [weak self] in self?.notifyListeners("events", data: [:]) }
    }

    @objc func status(_ call: CAPPluginCall) {
        call.resolve(["available": WatchLink.shared.isAvailable])
    }

    @objc func send(_ call: CAPPluginCall) {
        guard let json = call.getString("json") else { return call.reject("json saknas") }
        WatchLink.shared.send(snapshot: json)
        call.resolve()
    }

    @objc func pending(_ call: CAPPluginCall) {
        let pending = WatchLink.shared.queue.pending
        call.resolve(["events": pending.events, "last": pending.last])
    }

    @objc func ack(_ call: CAPPluginCall) {
        guard let seq = call.getDouble("seq") else { return call.reject("seq saknas") }
        WatchLink.shared.queue.ack(Int64(seq))
        call.resolve()
    }

    /// Asks for Health access, which covers both devices, and opens the watch app. The workout is sent
    /// first, so it is on the watch even if Health is refused and the app has to be opened by hand.
    @objc func start(_ call: CAPPluginCall) {
        guard let json = call.getString("json") else { return call.reject("json saknas") }
        WatchLink.shared.send(snapshot: json)
        guard HKHealthStore.isHealthDataAvailable() else { return call.reject("Hälsa saknas") }
        let configuration = HKWorkoutConfiguration()
        switch call.getString("kind") {
        case "kondition": configuration.activityType = .mixedCardio
        case "rörlighet": configuration.activityType = .flexibility
        default: configuration.activityType = .traditionalStrengthTraining
        }
        configuration.locationType = .indoor
        let energy = HKQuantityType.quantityType(forIdentifier: .activeEnergyBurned)!
        let heartRate = HKQuantityType.quantityType(forIdentifier: .heartRate)!
        let read: Set<HKObjectType> = call.getBool("pro") == true ? [heartRate, energy] : []
        health.requestAuthorization(toShare: [.workoutType(), energy], read: read) { [health] _, _ in
            health.startWatchApp(with: configuration) { opened, error in
                if opened { call.resolve() } else { call.reject(error?.localizedDescription ?? "Klockan svarar inte") }
            }
        }
    }

    @objc func scheduleRest(_ call: CAPPluginCall) {
        guard let endsAt = call.getDouble("endsAt") else { return call.reject("endsAt saknas") }
        let onWatch = call.getBool("onWatch") == true
        DispatchQueue.main.async { [self] in
            removeRest()
            call.resolve()
            // The watch gives the signal itself. A notification would be mirrored there and buzz twice.
            if onWatch && WatchLink.shared.isReachable { return }
            restEndsAt = endsAt
            let center = UNUserNotificationCenter.current()
            center.requestAuthorization(options: [.alert, .sound]) { granted, _ in
                DispatchQueue.main.async {
                    let seconds = endsAt / 1000 - Date().timeIntervalSince1970
                    guard granted, self.restEndsAt == endsAt, seconds > 0 else { return }
                    let content = UNMutableNotificationContent()
                    content.title = "Vilan är över"
                    content.body = "Dags för nästa set."
                    content.sound = .default
                    center.add(UNNotificationRequest(
                        identifier: Self.restId, content: content,
                        trigger: UNTimeIntervalNotificationTrigger(timeInterval: seconds, repeats: false)))
                }
            }
        }
    }

    @objc func cancelRest(_ call: CAPPluginCall) {
        DispatchQueue.main.async { [self] in
            removeRest()
            call.resolve()
        }
    }

    private func removeRest() {
        restEndsAt = nil
        UNUserNotificationCenter.current().removePendingNotificationRequests(withIdentifiers: [Self.restId])
    }
}
