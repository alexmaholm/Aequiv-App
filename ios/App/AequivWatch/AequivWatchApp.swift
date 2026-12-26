import HealthKit
import SwiftUI
import WatchKit

@main
struct AequivWatchApp: App {
    @WKApplicationDelegateAdaptor(AppDelegate.self) private var delegate
    @Environment(\.scenePhase) private var phase
    @StateObject private var store = WorkoutStore.shared

    var body: some Scene {
        WindowGroup {
            RootView(store: store, health: store.health)
                .onChange(of: phase, initial: true) { _, new in
                    if new == .active { store.resume() }
                }
        }
    }
}

final class AppDelegate: NSObject, WKApplicationDelegate {
    func applicationDidFinishLaunching() { WorkoutStore.shared.activate() }
    /// The phone opened the app with "Starta på klockan".
    func handle(_ workoutConfiguration: HKWorkoutConfiguration) { WorkoutStore.shared.startFromPhone() }
    /// The app crashed during a workout and was started again.
    func handleActiveWorkoutRecovery() { WorkoutStore.shared.resume() }
}
