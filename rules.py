"""Deterministic security rules layered on top of AI-assisted descriptions."""
from __future__ import annotations

from datetime import datetime
from typing import Any


def _is_person(objects: list[str], description: str) -> bool:
    text = " ".join(objects).lower() + " " + description.lower()
    return "person" in text or "people" in text or "worker" in text


def _is_vehicle(objects: list[str], description: str) -> bool:
    text = " ".join(objects).lower() + " " + description.lower()
    return any(term in text for term in ("truck", "van", "car", "vehicle", "ford f150"))


def evaluate_alerts(frame: Any, analysis: Any, prior_frames: list[dict[str, Any]]) -> list[dict[str, str]]:
    alerts: list[dict[str, str]] = []
    timestamp = datetime.fromisoformat(frame.timestamp)
    hour = timestamp.hour
    location = frame.location.lower()
    description = frame.description.lower()
    objects = analysis.objects

    # After-hours gate presence is a transparent prototype rule, not a legal/security determination.
    if _is_person(objects, description) and "gate" in location and (hour >= 22 or hour < 5):
        alerts.append({
            "severity": "High",
            "rule_name": "after_hours_gate_presence",
            "message": f"Person detected near the main gate during restricted hours ({timestamp:%H:%M}). Review the indexed frames.",
        })

    # Loitering requires at least two person sightings at the gate within ten minutes.
    if _is_person(objects, description) and "gate" in location:
        prior_matches = 0
        for prior in prior_frames:
            prior_time = datetime.fromisoformat(prior["timestamp"])
            minutes = abs((timestamp - prior_time).total_seconds()) / 60
            prior_text = " ".join(prior.get("objects", [])).lower() + " " + prior["description"].lower()
            if minutes <= 10 and "gate" in prior["location"].lower() and ("person" in prior_text or "worker" in prior_text):
                prior_matches += 1
        if prior_matches >= 1:
            alerts.append({
                "severity": "High",
                "rule_name": "possible_loitering",
                "message": f"Possible loitering: repeated person detections near the main gate within 10 minutes ({timestamp:%H:%M}).",
            })

    # Contextual repeat tracking is stored in the frame index; this alert is informational only.
    if _is_vehicle(objects, description):
        alerts.append({
            "severity": "Info",
            "rule_name": "vehicle_activity_logged",
            "message": f"Vehicle activity recorded at {frame.location} ({timestamp:%H:%M}).",
        })
    return alerts
