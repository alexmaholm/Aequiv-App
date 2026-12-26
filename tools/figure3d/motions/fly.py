"""Dumbbell flyes on a flat or an inclined bench."""
from motions.bench import fly


def build(entry, ctx):
    if entry["key"] == "fly.base.dumbbell":
        return fly(ctx)
    if entry["key"] == "fly.base.dumbbell-incline":
        return fly(ctx, angle=30)
    raise NotImplementedError(f"{entry['key']}: not made yet")
