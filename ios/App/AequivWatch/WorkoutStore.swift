import Foundation
import HealthKit
import WatchConnectivity
import WatchKit

/// Connects the model to the phone, the disk, Health and the wrist.
@MainActor
final class WorkoutStore: NSObject, ObservableObject {
    static let shared = WorkoutStore()
    private static let signalWindow = 2.0

    @Published private(set) var model: WorkoutModel
    @Published private(set) var summary: HealthSession.Summary?
    let health = HealthSession()

    private let file = FileManager.default.urls(for: .applicationSupportDirectory, in: .userDomainMask)[0]
        .appendingPathComponent("workout.json")
    private var restTask: Task<Void, Never>?
    /// The phone opened the app, but the workout has not arrived yet. It may then start with the wrist down.
    private var startRequested = false

    override private init() {
        model = (try? Data(contentsOf: file))
            .flatMap { try? JSONDecoder().decode(WorkoutModel.self, from: $0) } ?? WorkoutModel()
        super.init()
    }

    func activate() {
        WCSession.default.delegate = self
        WCSession.default.activate()
        scheduleRestSignal()
    }

    /// The app is on screen, or was opened from the phone.
    func resume() {
        guard let workout = model.workout, model.isRunning else {
            // Ends a session left running if the app crashed just as the workout ended.
            endHealth(save: model.workout?.isFinished == true)
            return
        }
        startRequested = false
        health.start(HealthSession.configuration(kind: workout.kind), pro: workout.pro)
    }

    /// The phone asked for the workout to start here.
    func startFromPhone() {
        startRequested = true
        receive(WCSession.default.receivedApplicationContext)
        resume()
    }

    // MARK: User actions

    func select(exercise: Int) { change { $0.select(exercise: exercise) } }
    func edit(_ p: Place, reps: Double? = nil, timeSec: Double? = nil, kg: Double? = nil) {
        change { $0.edit(p, reps: reps, timeSec: timeSec, kg: kg) }
    }
    func complete(_ p: Place) {
        change { $0.complete(p) }
        WKInterfaceDevice.current().play(.success)
    }
    func undo(_ p: Place) { change { $0.undo(p) } }
    func skipRest() {
        guard let rest = model.workout?.rest else { return }
        change { $0.setRest(exercise: rest.exercise, endsAt: nil) }
    }
    func adjustRest(by seconds: Double) {
        guard let rest = model.workout?.rest else { return }
        let end = Date(timeIntervalSince1970: rest.endsAt / 1000 + seconds)
        change { $0.setRest(exercise: rest.exercise, endsAt: max(end, Date().addingTimeInterval(1))) }
    }
    func finish() {
        let minutes = model.startedAt.map { Int((Date().timeIntervalSince($0) / 60).rounded()) } ?? 1
        change { $0.finish(minutes: minutes) }
    }
    func stop() {
        change { $0.stop() }
        health.end(save: false)
    }
    func close() {
        summary = nil
        change { $0.close() }
    }

    // MARK: Changes

    private func change(_ edit: (inout WorkoutModel) -> Void) {
        let before = model
        var next = model
        edit(&next)
        guard next != before else { return }
        model = next
        save()
        if next.unconfirmed != before.unconfirmed { deliver() }
        if next.workout?.rest != before.workout?.rest { scheduleRestSignal() }
        let replaced = before.isRunning && next.workout != nil && next.workout?.workoutId != before.workout?.workoutId
        if replaced {
            // The phone started another workout: the measurement so far belongs to the first one.
            health.end(save: true)
            resume()
        } else if before.isRunning, next.workout?.isFinished == true {
            // Finished here or on the phone.
            endHealth(save: true)
        }
    }

    private func endHealth(save: Bool) {
        health.end(save: save) { [weak self] summary in
            if let summary, self?.model.workout?.isFinished == true { self?.summary = summary }
        }
    }

    private func save() {
        do {
            try FileManager.default.createDirectory(
                at: file.deletingLastPathComponent(), withIntermediateDirectories: true)
            try JSONEncoder().encode(model).write(to: file, options: .atomic)
        } catch {
            NSLog("[watch] Kunde inte spara passet: %@", error.localizedDescription)
        }
    }

    /// Each change is queued by the system, which delivers it in order even if the phone is away. When
    /// the phone answers now, it also gets everything unconfirmed at once. It drops what it has seen.
    private func deliver() {
        let session = WCSession.default
        guard session.activationState == .activated, !model.unconfirmed.isEmpty else { return }
        let encoder = JSONEncoder()
        let changes = model.unconfirmed.compactMap { change in
            (try? encoder.encode(change)).map { (change.seq, String(decoding: $0, as: UTF8.self)) }
        }
        for (seq, json) in changes where seq > model.handedOver {
            session.transferUserInfo(["events": [json]])
            model.handedOver = seq
        }
        save()
        if session.isReachable {
            session.sendMessage(["events": changes.map(\.1)], replyHandler: nil, errorHandler: nil)
        }
    }

    private func receive(_ payload: [String: Any]) {
        guard let json = payload["snapshot"] as? String else { return }
        do {
            let snapshot = try JSONDecoder().decode(Snapshot.self, from: Data(json.utf8))
            let wasRunning = model.isRunning
            change { $0.receive(snapshot) }
            let mayStart = startRequested || WKApplication.shared().applicationState == .active
            if !wasRunning, model.isRunning, mayStart { resume() }
        } catch {
            NSLog("[watch] Kunde inte läsa passet: %@", String(describing: error))
        }
    }

    private func scheduleRestSignal() {
        restTask?.cancel()
        guard let rest = model.workout?.rest else { return }
        let seconds = rest.endsAt / 1000 - Date().timeIntervalSince1970
        restTask = Task {
            if seconds > 0 { try? await Task.sleep(for: .seconds(seconds)) }
            guard !Task.isCancelled else { return }
            // Without a workout session the app may have slept past the end. A late signal would mislead.
            let late = Date().timeIntervalSince1970 - rest.endsAt / 1000
            if seconds > 0 && late < Self.signalWindow { WKInterfaceDevice.current().play(.notification) }
            change { $0.clearRest() }
        }
    }
}

extension WorkoutStore: WCSessionDelegate {
    nonisolated func session(
        _ session: WCSession, activationDidCompleteWith state: WCSessionActivationState, error: Error?
    ) {
        let context = session.receivedApplicationContext
        Task { @MainActor in
            receive(context)
            deliver()
        }
    }
    nonisolated func session(_ session: WCSession, didReceiveApplicationContext context: [String: Any]) {
        Task { @MainActor in receive(context) }
    }
    nonisolated func session(_ session: WCSession, didReceiveMessage message: [String: Any]) {
        Task { @MainActor in receive(message) }
    }
    nonisolated func sessionReachabilityDidChange(_ session: WCSession) {
        Task { @MainActor in deliver() }
    }
}
