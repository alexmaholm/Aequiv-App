import SwiftUI

private func number(_ value: Double?) -> String {
    value.map { $0.formatted(.number.precision(.fractionLength(0...2)).grouping(.never)) } ?? "–"
}

private func text(_ row: Snapshot.Row, in exercise: Snapshot.Exercise) -> String {
    if exercise.timed { return "\(number(row.timeSec)) s" }
    return exercise.showKg ? "\(number(row.reps)) × \(number(row.kg)) kg" : "\(number(row.reps)) reps"
}

struct RootView: View {
    @ObservedObject var store: WorkoutStore
    @ObservedObject var health: HealthSession

    var body: some View {
        if let workout = store.model.workout {
            if workout.isFinished {
                SummaryView(workout: workout, summary: store.summary, close: store.close)
            } else {
                WorkoutView(store: store, health: health, workout: workout)
            }
        } else {
            VStack(spacing: 8) {
                Image(systemName: "iphone").font(.title2).foregroundStyle(.tint).accessibilityHidden(true)
                Text("Inget pass igång").font(.headline)
                Text("Öppna ett pass på telefonen och tryck på Starta på klockan.")
                    .font(.footnote).foregroundStyle(.secondary)
            }
            .multilineTextAlignment(.center)
        }
    }
}

private enum Page { case end, set, list }

struct WorkoutView: View {
    @ObservedObject var store: WorkoutStore
    @ObservedObject var health: HealthSession
    let workout: Snapshot
    @State private var page = Page.set

    var body: some View {
        NavigationStack {
            TabView(selection: $page) {
                EndView(store: store, health: health).tag(Page.end)
                Group {
                    if let rest = workout.rest {
                        RestView(store: store, workout: workout, rest: rest)
                    } else if let place = store.model.current {
                        SetView(store: store, exercise: workout.exercises[place.exercise], place: place)
                            .id(place)
                    } else {
                        VStack(spacing: 12) {
                            Text("Alla set är klara").font(.headline)
                            Button("Avsluta passet") { page = .end }.buttonStyle(.borderedProminent)
                        }
                    }
                }
                .tag(Page.set)
                ExerciseList(store: store, workout: workout) { page = .set }.tag(Page.list)
            }
            .tabViewStyle(.page)
            .toolbar {
                if workout.pro {
                    ToolbarItem(placement: .topBarLeading) {
                        Label(health.heartRate.map { number($0.rounded()) } ?? "–", systemImage: "heart.fill")
                            .labelStyle(.titleAndIcon)
                            .foregroundStyle(.red)
                            .monospacedDigit()
                            .accessibilityLabel("Puls \(health.heartRate.map { number($0.rounded()) } ?? "saknas")")
                    }
                }
            }
        }
    }
}

struct SetView: View {
    private enum Field { case amount, weight }
    private static let weightStep = 2.5
    private static let timeStep = 5.0
    private static let maxValue = 9999.0

    @ObservedObject var store: WorkoutStore
    let exercise: Snapshot.Exercise
    let place: Place
    @State private var field = Field.amount
    @FocusState private var crownFocused: Bool

    private var row: Snapshot.Row { exercise.rows[place.set] }
    private var step: Double { field == .weight ? Self.weightStep : exercise.timed ? Self.timeStep : 1 }

    private func value(_ f: Field) -> Double {
        (f == .weight ? row.kg : exercise.timed ? row.timeSec : row.reps) ?? 0
    }
    private func set(_ f: Field, _ new: Double) {
        let v = min(Self.maxValue, max(0, new))
        guard v != value(f) else { return }
        if f == .weight { store.edit(place, kg: v) }
        else if exercise.timed { store.edit(place, timeSec: v) }
        else { store.edit(place, reps: v) }
    }

    var body: some View {
        VStack(spacing: 4) {
            Text(exercise.name).font(.headline).lineLimit(1).minimumScaleFactor(0.7)
            Text("Set \(place.set + 1) av \(exercise.rows.count)").font(.caption2).foregroundStyle(.secondary)
            stepper(.amount, unit: exercise.timed ? "s" : "reps", by: exercise.timed ? Self.timeStep : 1)
            if exercise.showKg {
                stepper(.weight, unit: exercise.perHand ? "kg/hantel" : "kg", by: Self.weightStep)
            }
            Button("Klar") { store.complete(place) }
                .buttonStyle(.borderedProminent)
                .foregroundStyle(.black)
                .accessibilityHint("Markerar setet som klart och startar vilan")
        }
        .focusable()
        .focused($crownFocused)
        .digitalCrownRotation(
            Binding(get: { value(field) }, set: { set(field, ($0 / step).rounded() * step) }),
            from: 0, through: Self.maxValue, by: step, sensitivity: .low, isHapticFeedbackEnabled: true)
        .onAppear { crownFocused = true }
    }

    private func stepper(_ f: Field, unit: String, by step: Double) -> some View {
        HStack(spacing: 2) {
            button("minus", "Minska", unit) { set(f, value(f) - step) }
            Text("\(number(value(f))) \(unit)")
                .font(.body.monospacedDigit().weight(.semibold))
                .lineLimit(1).minimumScaleFactor(0.6)
                .frame(maxWidth: .infinity, minHeight: 36)
                .overlay(RoundedRectangle(cornerRadius: 8).stroke(field == f ? Color.accentColor : .clear))
                .contentShape(Rectangle())
                .onTapGesture { field = f }
                .accessibilityAddTraits(field == f ? [.isButton, .isSelected] : .isButton)
                .accessibilityHint("Välj för att ändra med kronan")
            button("plus", "Öka", unit) { set(f, value(f) + step) }
        }
    }
    private func button(_ icon: String, _ verb: String, _ unit: String, _ action: @escaping () -> Void) -> some View {
        Button(action: action) { Image(systemName: icon).frame(width: 40, height: 36) }
            .buttonStyle(.plain)
            .background(.quaternary, in: RoundedRectangle(cornerRadius: 8))
            .accessibilityLabel("\(verb) \(unit)")
    }
}

struct RestView: View {
    @ObservedObject var store: WorkoutStore
    let workout: Snapshot
    let rest: Snapshot.Rest

    var body: some View {
        let end = Date(timeIntervalSince1970: rest.endsAt / 1000)
        VStack(spacing: 6) {
            Text("Vila").font(.caption).foregroundStyle(.secondary)
            Text(timerInterval: min(Date(), end)...end, countsDown: true)
                .font(.system(size: 44, weight: .semibold, design: .rounded).monospacedDigit())
                .foregroundStyle(.tint)
            HStack {
                Button("−15 s") { store.adjustRest(by: -15) }.accessibilityLabel("Minska vilan 15 sekunder")
                Button("+15 s") { store.adjustRest(by: 15) }.accessibilityLabel("Öka vilan 15 sekunder")
            }
            .font(.footnote)
            if let next = store.model.current {
                let exercise = workout.exercises[next.exercise]
                Text("Sedan: \(next.exercise == rest.exercise ? "" : exercise.name + " ")\(text(exercise.rows[next.set], in: exercise))")
                    .font(.caption2).foregroundStyle(.secondary).lineLimit(1).minimumScaleFactor(0.7)
            }
            Button("Hoppa över") { store.skipRest() }
        }
        .controlSize(.small)
    }
}

struct ExerciseList: View {
    @ObservedObject var store: WorkoutStore
    let workout: Snapshot
    let done: () -> Void

    var body: some View {
        List {
            ForEach(Array(workout.exercises.enumerated()), id: \.offset) { e, exercise in
                Section(exercise.name) {
                    ForEach(Array(exercise.rows.enumerated()), id: \.offset) { s, row in
                        Button {
                            if row.done {
                                store.undo(Place(exercise: e, set: s))
                            } else {
                                store.select(exercise: e)
                                done()
                            }
                        } label: {
                            HStack {
                                Text(row.label).foregroundStyle(.secondary).frame(width: 20)
                                Text(text(row, in: exercise)).monospacedDigit()
                                Spacer()
                                if row.done { Image(systemName: "checkmark").foregroundStyle(.tint) }
                            }
                        }
                        .accessibilityLabel(
                            "Set \(s + 1), \(text(row, in: exercise)), \(row.done ? "klart" : "inte klart")")
                        .accessibilityHint(row.done ? "Ångrar setet" : "Går till övningen")
                    }
                }
            }
        }
    }
}

struct EndView: View {
    @ObservedObject var store: WorkoutStore
    @ObservedObject var health: HealthSession
    @State private var asking = false

    var body: some View {
        VStack(spacing: 10) {
            if let start = store.model.startedAt {
                Text(start, style: .timer).font(.title2.monospacedDigit()).accessibilityLabel("Passets tid")
            }
            if store.model.workout?.pro == true, let kcal = health.kilocalories {
                Text("\(number(kcal.rounded())) kcal").foregroundStyle(.secondary)
            }
            Button("Avsluta", role: .destructive) { asking = true }
        }
        .confirmationDialog("Avsluta passet?", isPresented: $asking) {
            Button("Avsluta och spara") { store.finish() }
            Button("Släng mätningen", role: .destructive) { store.stop() }
            Button("Fortsätt träna", role: .cancel) {}
        } message: {
            Text("Slänger du mätningen finns dina set kvar i telefonen.")
        }
    }
}

struct SummaryView: View {
    let workout: Snapshot
    let summary: HealthSession.Summary?
    let close: () -> Void

    var body: some View {
        let sets = workout.exercises.flatMap(\.rows).filter(\.done).count
        ScrollView {
            VStack(spacing: 8) {
                Text("Passet är klart").font(.headline)
                LabeledContent("Set", value: "\(sets)")
                if workout.pro {
                    LabeledContent("Snittpuls", value: number(summary?.averageHeartRate?.rounded()))
                    LabeledContent("Maxpuls", value: number(summary?.maxHeartRate?.rounded()))
                    LabeledContent("Kalorier", value: number(summary?.kilocalories?.rounded()))
                }
                Button("Klar", action: close).buttonStyle(.borderedProminent).foregroundStyle(.black)
            }
        }
    }
}
