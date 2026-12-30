"""Typed data structures for the Drone Security Analyst prototype."""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any


@dataclass
class SimulatedFrame:
    frame_no: int
    timestamp: str
    location: str
    altitude_m: float
    speed_mps: float
    description: str


@dataclass
class FrameAnalysis:
    objects: list[str] = field(default_factory=list)
    activity: str = "unclassified activity"
    summary: str = ""
    confidence: float = 0.5
    source: str = "rules"

    @classmethod
    def from_dict(cls, data: dict[str, Any], source: str = "gemini") -> "FrameAnalysis":
        objects = data.get("objects", [])
        if not isinstance(objects, list):
            objects = []
        safe_objects = [str(item).strip() for item in objects if str(item).strip()]
        activity = str(data.get("activity", "unclassified activity")).strip()
        summary = str(data.get("summary", "")).strip()
        try:
            confidence = float(data.get("confidence", 0.7))
        except (TypeError, ValueError):
            confidence = 0.7
        confidence = max(0.0, min(1.0, confidence))
        return cls(
            objects=safe_objects,
            activity=activity or "unclassified activity",
            summary=summary,
            confidence=confidence,
            source=source,
        )
