import Foundation
import HealthKit

/// The workout session. It keeps the app running with the wrist down, which the rest signal needs, and
/// saves the workout to Health. Heart rate and calories are only read and shown with PRO.
@MainActor
final class HealthSession: NSObject, ObservableObject {
    struct Summary: Codable, Equatable {
        var averageHeartRate: Double?
        var maxHeartRate: Double?
        var kilocalories: Double?
    }

    @Published private(set) var heartRate: Double?
    @Published private(set) var kilocalories: Double?

    private let store = HKHealthStore()
    private var session: HKWorkoutSession?
    private var builder: HKLiveWorkoutBuilder?
    private var isStarting = false

    private static let heartRateType = HKQuantityType(.heartRate)
    private static let energyType = HKQuantityType(.activeEnergyBurned)
    private static let beatsPerMinute = HKUnit.count().unitDivided(by: .minute())

    static func configuration(kind: String) -> HKWorkoutConfiguration {
        let configuration = HKWorkoutConfiguration()
        switch kind {
        case "kondition": configuration.activityType = .mixedCardio
        case "rörlighet": configuration.activityType = .flexibility
        default: configuration.activityType = .traditionalStrengthTraining
        }
        configuration.locationType = .indoor
        return configuration
    }

    /// Picks up a session that survived a crash, otherwise starts a new one. The workout can be logged
    /// without it, so a refusal is not an error for the user.
    func start(_ configuration: HKWorkoutConfiguration, pro: Bool) async {
        guard session == nil, !isStarting, HKHealthStore.isHealthDataAvailable() else { return }
        isStarting = true
        defer { isStarting = false }
        do {
            if let running = try await store.recoverActiveWorkoutSession() {
                attach(running)
                return
            }
            try await store.requestAuthorization(
                toShare: [.workoutType(), Self.energyType],
                read: pro ? [Self.heartRateType, Self.energyType] : [])
            let new = try HKWorkoutSession(healthStore: store, configuration: configuration)
            let builder = attach(new)
            builder.dataSource = HKLiveWorkoutDataSource(healthStore: store, workoutConfiguration: configuration)
            let now = Date()
            new.startActivity(with: now)
            try await builder.beginCollection(at: now)
        } catch {
            NSLog("[watch] Träningsmätningen startade inte: %@", error.localizedDescription)
            session?.end()
            clear()
        }
    }

    @discardableResult
    private func attach(_ session: HKWorkoutSession) -> HKLiveWorkoutBuilder {
        let builder = session.associatedWorkoutBuilder()
        session.delegate = self
        builder.delegate = self
        self.session = session
        self.builder = builder
        return builder
    }

    func end(save: Bool) async -> Summary {
        guard let session, let builder else { return Summary() }
        let heart = builder.statistics(for: Self.heartRateType)
        let summary = Summary(
            averageHeartRate: heart?.averageQuantity()?.doubleValue(for: Self.beatsPerMinute),
            maxHeartRate: heart?.maximumQuantity()?.doubleValue(for: Self.beatsPerMinute),
            kilocalories: builder.statistics(for: Self.energyType)?.sumQuantity()?.doubleValue(for: .kilocalorie()))
        clear()
        session.end()
        guard save else {
            builder.discardWorkout()
            return summary
        }
        do {
            try await builder.endCollection(at: Date())
            _ = try await builder.finishWorkout()
        } catch {
            NSLog("[watch] Passet sparades inte i Hälsa: %@", error.localizedDescription)
        }
        return summary
    }

    private func clear() {
        session = nil
        builder = nil
        heartRate = nil
        kilocalories = nil
    }
}

extension HealthSession: HKLiveWorkoutBuilderDelegate, HKWorkoutSessionDelegate {
    nonisolated func workoutBuilder(
        _ builder: HKLiveWorkoutBuilder, didCollectDataOf types: Set<HKSampleType>
    ) {
        Task { @MainActor in
            guard builder === self.builder else { return }
            heartRate = builder.statistics(for: Self.heartRateType)?.mostRecentQuantity()?
                .doubleValue(for: Self.beatsPerMinute)
            kilocalories = builder.statistics(for: Self.energyType)?.sumQuantity()?.doubleValue(for: .kilocalorie())
        }
    }
    nonisolated func workoutBuilderDidCollectEvent(_ builder: HKLiveWorkoutBuilder) {}
    nonisolated func workoutSession(
        _ session: HKWorkoutSession, didChangeTo to: HKWorkoutSessionState,
        from: HKWorkoutSessionState, date: Date
    ) {}
    nonisolated func workoutSession(_ session: HKWorkoutSession, didFailWithError error: Error) {
        NSLog("[watch] Träningsmätningen avbröts: %@", error.localizedDescription)
        Task { @MainActor in if session === self.session { clear() } }
    }
}
