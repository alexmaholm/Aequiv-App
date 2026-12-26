#!/usr/bin/env bash
# Tests the Apple Watch logic on the Mac, without a simulator.
set -euo pipefail
cd "$(dirname "$0")/../ios/App"
out="$(mktemp -d)"
trap 'rm -rf "$out"' EXIT
xcrun swiftc App/EventQueue.swift AequivWatch/WorkoutModel.swift WatchTests/main.swift -o "$out/tests"
"$out/tests" AequivWatch/Fixtures/snapshot.json
