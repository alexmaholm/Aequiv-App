// Runs on the Mac with `npm run test:watch-swift`. Covers the parts that keep sets from being lost or
// counted twice: the phone's queue and the watch's copy of the workout.
import Foundation

var failures = 0
func expect(_ ok: Bool, _ what: String) {
    print(ok ? "  ok  \(what)" : "  FEL \(what)")
    if !ok { failures += 1 }
}
func event(_ seq: Int64) -> String { "{\"seq\":\(seq),\"type\":\"stop\",\"workoutId\":\"w1\"}" }

// MARK: Phone queue
let file = FileManager.default.temporaryDirectory.appendingPathComponent("\(UUID().uuidString)/queue.json")
defer { try? FileManager.default.removeItem(at: file.deletingLastPathComponent()) }
var queue = EventQueue(file: file)
queue.add([event(5), event(4)])
queue.add([event(4)])
queue.add([event(5)])
expect(queue.pending.events == [event(4), event(5)], "direktmeddelande före köad ändring: båda en gång, i ordning")
queue = EventQueue(file: file)
expect(queue.pending.events.count == 2, "kön finns kvar när appen startar om")
queue.ack(4)
expect(queue.pending.events == [event(5)] && queue.pending.last == 5, "bara bekräftade ändringar tas bort")
queue.ack(5)
queue = EventQueue(file: file)
let again = queue.add([event(4), event(5), "trasig"])
expect(again.isEmpty && queue.pending.events.isEmpty, "en bekräftad ändring tas inte emot igen, inte ens efter omstart")

// MARK: Watch model
let fixture = try! JSONDecoder().decode(
    Snapshot.self, from: Data(contentsOf: URL(fileURLWithPath: CommandLine.arguments[1])))
expect(fixture.exercises[0].rows[1].kg == 62.5 && fixture.rest?.endsAt == 1000, "telefonens format kan läsas")

let now = Date(timeIntervalSince1970: 1_800_000_000)
let bench = Place(exercise: 0, set: 1)
func newer(_ rev: Int64, ack: Int64 = 0, _ edit: (inout Snapshot) -> Void = { _ in }) -> Snapshot {
    var s = fixture
    s.rev = rev
    s.ack = ack
    s.rest = nil
    edit(&s)
    return s
}
func started() -> WorkoutModel {
    var m = WorkoutModel()
    m.receive(newer(1), now: now)
    return m
}

var m = started()
expect(m.current == bench, "första setet som är kvar visas")
m.edit(bench, reps: 9, kg: 65)
expect(m.unconfirmed.isEmpty, "ändrade värden skickas först när setet är klart")
m.receive(newer(2))
expect(m.row(bench)?.kg == 65, "ändrade värden finns kvar när telefonen skickar passet igen")
m.complete(bench, now: now)
let sent = m.unconfirmed[0]
expect(sent.type == "set" && sent.reps == 9 && sent.kg == 65 && sent.done == true && sent.name == "Bänkpress",
       "setet skickas med sina värden")
expect(m.workout?.rest?.endsAt == (1_800_000_000 + 90) * 1000, "vilan räknas från när setet markerades")
expect(m.current == Place(exercise: 1, set: 0), "nästa övning kommer när alla set är klara")

m.receive(newer(3))
expect(m.row(bench)?.done == true && m.workout?.rest != nil, "ett obekräftat set finns kvar när telefonen är efter")
expect(!m.receive(newer(2)) && m.workout?.rev == 3, "en äldre kopia från telefonen ignoreras")
m.receive(newer(4, ack: m.unconfirmed.last!.seq) { $0.exercises[0].rows[1].done = false })
expect(m.unconfirmed.isEmpty && m.row(bench)?.done == false, "efter bekräftelse gäller telefonen, även urbockat set")

m = started()
m.complete(bench, now: now)
m.undo(bench, now: now)
expect(m.row(bench)?.done == false && m.workout?.rest == nil, "ångra bockar ur setet och tar bort vilan")
let numbers = m.unconfirmed.map(\.seq)
expect(numbers == numbers.sorted() && Set(numbers).count == numbers.count, "numren stiger även inom samma millisekund")

m = started()
for p in [bench, Place(exercise: 1, set: 0), Place(exercise: 1, set: 1)] {
    m.clearRest()
    m.complete(p, now: now)
}
expect(m.current == nil && m.workout?.rest == nil, "efter sista setet finns inget kvar och ingen vila")
m.finish(minutes: 0, now: now)
expect(m.workout?.isFinished == true && m.unconfirmed.last?.minutes == 1, "passet avslutas med minst en minut")

let copy = try! JSONDecoder().decode(WorkoutModel.self, from: JSONEncoder().encode(m))
expect(copy == m, "passet och kön överlever en omstart av klockan")

m = started()
m.stop(now: now)
expect(!m.receive(newer(9)) && m.workout == nil, "ett stoppat pass kommer inte tillbaka av sig självt")
expect(m.unconfirmed.last?.startId == fixture.startId, "stoppet säger vilken start det gäller")
expect(m.receive(newer(10) { $0.startId += 1 }), "ett stoppat pass kan startas igen från telefonen")

m = started()
m.complete(bench, now: now)
m.complete(Place(exercise: 1, set: 0), now: now)
m.undo(bench, now: now)
expect(m.workout?.rest?.exercise == 1, "ångra ett set rör inte vilan för en annan övning")

m = started()
m.finish(minutes: 40, now: now)
m.close()
expect(!m.receive(newer(1)) && m.workout == nil, "ett avslutat pass öppnas inte igen av en gammal kopia")

m = started()
m.receive(newer(5) { $0.exercises.removeFirst() })
expect(m.current == Place(exercise: 0, set: 0), "en borttagen övning på telefonen kraschar inte klockan")
m.receive(newer(6) { $0.exercises = [] })
expect(m.current == nil, "ett tomt pass kraschar inte klockan")
m = WorkoutModel()
expect(!m.receive(newer(1) { $0.status = "klart" }), "ett redan klart pass visas inte")

let plain = String(data: try! JSONEncoder().encode(Change(seq: 1, workoutId: "w1", type: "rest", exercise: 0)), encoding: .utf8)!
expect(!plain.contains("endsAt"), "en överhoppad vila skickas utan tid")

print(failures == 0 ? "Alla Swift-tester gick igenom" : "\(failures) fel")
exit(failures == 0 ? 0 : 1)
