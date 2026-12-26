import Foundation

/// Changes from the watch, kept on disk until the web app has saved them. The web app is paused while
/// the phone is locked, so this is what makes a set logged from the wrist survive until it wakes.
final class EventQueue {
    private struct Event: Codable {
        let seq: Int64
        let json: String
    }
    private struct Contents: Codable {
        var acked: Int64 = 0
        var events: [Event] = []
    }
    private struct Numbered: Decodable {
        let seq: Int64
    }

    private let file: URL
    private let lock = NSLock()
    private var contents: Contents

    init(file: URL) {
        self.file = file
        contents = (try? Data(contentsOf: file))
            .flatMap { try? JSONDecoder().decode(Contents.self, from: $0) } ?? Contents()
    }

    var pending: (events: [String], last: Int64) {
        lock.lock()
        defer { lock.unlock() }
        return (contents.events.map(\.json), contents.events.last?.seq ?? 0)
    }

    /// The same change can arrive twice, as a direct message and as a queued transfer. It is stored once.
    /// Returns the ones that are new.
    @discardableResult
    func add(_ jsons: [String]) -> [String] {
        lock.lock()
        defer { lock.unlock() }
        var next = contents
        var added: [String] = []
        for json in jsons {
            guard let seq = try? JSONDecoder().decode(Numbered.self, from: Data(json.utf8)).seq,
                  seq > next.acked, !next.events.contains(where: { $0.seq == seq }) else { continue }
            next.events.append(Event(seq: seq, json: json))
            added.append(json)
        }
        guard !added.isEmpty else { return [] }
        next.events.sort { $0.seq < $1.seq }
        store(next)
        return added
    }

    func ack(_ seq: Int64) {
        lock.lock()
        defer { lock.unlock() }
        store(Contents(acked: max(seq, contents.acked), events: contents.events.filter { $0.seq > seq }))
    }

    private func store(_ next: Contents) {
        contents = next
        do {
            try FileManager.default.createDirectory(
                at: file.deletingLastPathComponent(), withIntermediateDirectories: true)
            try JSONEncoder().encode(next).write(to: file, options: .atomic)
        } catch {
            NSLog("[watch] Kunde inte spara kön: %@", error.localizedDescription)
        }
    }
}
