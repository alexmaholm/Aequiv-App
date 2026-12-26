import Foundation

/// The workout as the phone last sent it. The contract is shared with src/lib/watchEvents.ts, and both
/// sides are tested against Fixtures/snapshot.json.
struct Snapshot: Codable, Equatable {
    struct Rest: Codable, Equatable {
        var exercise: Int
        /// Milliseconds since 1970, like in the web app.
        var endsAt: Double
    }
    struct Row: Codable, Equatable {
        var label: String
        var reps: Double?
        var timeSec: Double?
        var kg: Double?
        var done: Bool
    }
    struct Exercise: Codable, Equatable {
        var name: String
        var restSec: Double
        var timed: Bool
        var showKg: Bool
        var perHand: Bool
        var rows: [Row]
    }
    var rev: Int64
    var ack: Int64
    /// Changes each time the user presses start on the phone.
    var startId: Int64
    var workoutId: String
    var title: String
    var kind: String
    var status: String
    var pro: Bool
    var rest: Rest?
    var exercises: [Exercise]

    var isFinished: Bool { status == "klart" }
}

/// One change made on the watch: what a set is now, never "toggle".
struct Change: Codable, Equatable {
    var seq: Int64
    var workoutId: String
    var type: String
    var exercise: Int?
    var name: String?
    var set: Int?
    var reps: Double?
    var timeSec: Double?
    var kg: Double?
    var done: Bool?
    var endsAt: Double?
    var minutes: Int?
    var startId: Int64?
}

struct Place: Codable, Equatable, Hashable {
    var exercise: Int
    var set: Int
}

/// Everything the watch needs to run a workout without an answer from the phone. Saved after each change.
struct WorkoutModel: Codable, Equatable {
    private struct Draft: Codable, Equatable {
        var place: Place
        var name: String
        var row: Snapshot.Row
    }

    private(set) var workout: Snapshot?
    private(set) var startedAt: Date?
    /// Changes the phone has not confirmed that it saved.
    private(set) var unconfirmed: [Change] = []
    /// Highest number handed to the system for delivery.
    var handedOver: Int64 = 0
    private var lastSeq: Int64 = 0
    /// Newest copy seen. The system hands over the last one again at each launch.
    private var lastRev: Int64 = 0
    private var stoppedStart: Int64?
    private var drafts: [Draft] = []
    private var selected = 0

    var isRunning: Bool { workout.map { !$0.isFinished } ?? false }

    /// The set to do now: the first one left in the chosen exercise, otherwise the next one left.
    var current: Place? {
        guard let exercises = workout?.exercises, !exercises.isEmpty else { return nil }
        for offset in 0..<exercises.count {
            let e = (selected + offset) % exercises.count
            if let s = exercises[e].rows.firstIndex(where: { !$0.done }) { return Place(exercise: e, set: s) }
        }
        return nil
    }

    func row(_ p: Place) -> Snapshot.Row? {
        guard let e = workout?.exercises, e.indices.contains(p.exercise),
              e[p.exercise].rows.indices.contains(p.set) else { return nil }
        return e[p.exercise].rows[p.set]
    }

    // MARK: From the phone

    /// Shows the phone's copy with the watch's own unconfirmed changes on top. Returns false if it is old
    /// or belongs to a start that was stopped on the watch.
    @discardableResult
    mutating func receive(_ snapshot: Snapshot, now: Date = Date()) -> Bool {
        guard snapshot.startId != stoppedStart, snapshot.rev > lastRev else { return false }
        lastRev = snapshot.rev
        unconfirmed.removeAll { $0.seq <= snapshot.ack }
        if snapshot.workoutId != workout?.workoutId {
            // A finished workout the watch never ran has nothing to show.
            if snapshot.isFinished { return false }
            startedAt = now
            selected = 0
            drafts = []
        }
        workout = snapshot
        for change in unconfirmed where change.workoutId == snapshot.workoutId { apply(change) }
        for draft in drafts where row(draft.place)?.done == false
            && workout?.exercises[draft.place.exercise].name == draft.name {
            let label = row(draft.place)!.label
            workout!.exercises[draft.place.exercise].rows[draft.place.set] = draft.row
            workout!.exercises[draft.place.exercise].rows[draft.place.set].label = label
        }
        return true
    }

    // MARK: From the user

    mutating func select(exercise: Int) { selected = exercise }

    /// Values are kept on the watch until the set is ticked, and sent together with it.
    mutating func edit(_ p: Place, reps: Double? = nil, timeSec: Double? = nil, kg: Double? = nil) {
        guard var row = row(p) else { return }
        row.reps = reps ?? row.reps
        row.timeSec = timeSec ?? row.timeSec
        row.kg = kg ?? row.kg
        workout!.exercises[p.exercise].rows[p.set] = row
        drafts.removeAll { $0.place == p }
        drafts.append(Draft(place: p, name: workout!.exercises[p.exercise].name, row: row))
    }

    mutating func complete(_ p: Place, now: Date = Date()) {
        guard row(p) != nil else { return }
        selected = p.exercise
        setDone(p, true, now)
        let seconds = workout!.exercises[p.exercise].restSec
        if seconds > 0 && current != nil {
            setRest(exercise: p.exercise, endsAt: now.addingTimeInterval(seconds), now: now)
        }
    }

    mutating func undo(_ p: Place, now: Date = Date()) {
        guard row(p) != nil else { return }
        selected = p.exercise
        setDone(p, false, now)
        if workout?.rest?.exercise == p.exercise { setRest(exercise: p.exercise, endsAt: nil, now: now) }
    }

    mutating func setRest(exercise: Int, endsAt: Date?, now: Date = Date()) {
        var change = Change(seq: 0, workoutId: "", type: "rest", exercise: exercise)
        change.endsAt = endsAt.map { ($0.timeIntervalSince1970 * 1000).rounded() }
        record(change, now)
    }

    /// The rest ran out. The phone knows the time, so nothing needs to be sent.
    mutating func clearRest() { workout?.rest = nil }

    mutating func finish(minutes: Int, now: Date = Date()) {
        record(Change(seq: 0, workoutId: "", type: "finish", minutes: min(600, max(1, minutes))), now)
    }

    /// Leaves the workout as it is on the phone and stops showing it here.
    mutating func stop(now: Date = Date()) {
        record(Change(seq: 0, workoutId: "", type: "stop", startId: workout?.startId), now)
        stoppedStart = workout?.startId
        close()
    }

    mutating func close() {
        workout = nil
        startedAt = nil
        drafts = []
    }

    // MARK: Changes

    private mutating func setDone(_ p: Place, _ done: Bool, _ now: Date) {
        let exercise = workout!.exercises[p.exercise]
        let row = exercise.rows[p.set]
        drafts.removeAll { $0.place == p }
        record(
            Change(
                seq: 0, workoutId: "", type: "set", exercise: p.exercise, name: exercise.name, set: p.set,
                reps: row.reps, timeSec: row.timeSec, kg: row.kg, done: done), now)
    }

    private mutating func record(_ change: Change, _ now: Date) {
        guard let id = workout?.workoutId else { return }
        // Time based, so numbers keep rising after the app has been reinstalled.
        lastSeq = max(Int64(now.timeIntervalSince1970 * 1000), lastSeq + 1)
        var numbered = change
        numbered.seq = lastSeq
        numbered.workoutId = id
        unconfirmed.append(numbered)
        apply(numbered)
    }

    private mutating func apply(_ c: Change) {
        guard let exercises = workout?.exercises else { return }
        switch c.type {
        case "set":
            let same = c.exercise.flatMap { exercises.indices.contains($0) && exercises[$0].name == c.name ? $0 : nil }
            guard let e = same ?? exercises.firstIndex(where: { $0.name == c.name }), let s = c.set,
                  exercises[e].rows.indices.contains(s) else { return }
            var row = exercises[e].rows[s]
            row.reps = c.reps ?? row.reps
            row.timeSec = c.timeSec ?? row.timeSec
            row.kg = c.kg ?? row.kg
            row.done = c.done ?? row.done
            workout!.exercises[e].rows[s] = row
        case "rest":
            workout!.rest = c.endsAt.map { Snapshot.Rest(exercise: c.exercise ?? 0, endsAt: $0) }
        case "finish":
            workout!.status = "klart"
            workout!.rest = nil
        default: break
        }
    }
}
