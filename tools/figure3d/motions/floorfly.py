"""Dumbbell flyes lying on the floor."""
from motions.floorpress import fly


def build(entry, ctx):
    if entry["key"] == "floorfly.base.dumbbell":
        return fly(ctx)
    raise NotImplementedError(f"{entry['key']}: not made yet")
