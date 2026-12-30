"""Synthetic frame and telemetry data; no physical drone or camera is required."""
from models import SimulatedFrame


DEMO_FRAMES = [
    SimulatedFrame(1, "2026-12-30T08:15:00", "main gate", 42.0, 3.2,
                   "A blue Ford F150 pickup truck enters through the main gate."),
    SimulatedFrame(2, "2026-12-30T08:16:20", "garage", 41.5, 1.0,
                   "The same blue Ford F150 is parked near the garage entrance."),
    SimulatedFrame(3, "2026-12-30T11:42:10", "loading dock", 38.0, 0.4,
                   "Two workers wearing safety vests walk beside the loading dock."),
    SimulatedFrame(4, "2026-12-30T14:05:00", "parking lot", 40.0, 0.0,
                   "A white delivery van is stationary in the visitor parking lot."),
    SimulatedFrame(5, "2026-12-30T18:25:30", "main gate", 43.0, 2.8,
                   "A white delivery van exits through the main gate."),
    SimulatedFrame(6, "2026-12-30T23:58:00", "main gate", 45.0, 0.7,
                   "A person in a dark jacket is walking slowly near the main gate."),
    SimulatedFrame(7, "2026-12-31T00:02:00", "main gate", 44.5, 0.1,
                   "The same person remains near the main gate and appears to be loitering."),
    SimulatedFrame(8, "2026-12-31T00:08:00", "perimeter fence", 46.0, 1.4,
                   "The person walks away from the gate along the perimeter fence."),
]


def get_demo_frames() -> list[SimulatedFrame]:
    """Return a fresh copy of the synthetic dataset."""
    return [SimulatedFrame(**frame.__dict__) for frame in DEMO_FRAMES]
