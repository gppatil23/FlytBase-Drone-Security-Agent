"""Coordinates analysis, event memory, indexing and alerts."""
from __future__ import annotations

from ai_layer import analyze_frames
from rules import evaluate_alerts
from storage import get_frames, insert_alert, insert_frame


def process_frames(frames, api_key: str | None = None) -> str:
    analyses, analyzer_label = analyze_frames(frames, api_key=api_key)
    # Prior records provide context across the current batch, e.g. repeated sightings.
    prior_frames = get_frames()
    for frame, analysis in zip(frames, analyses):
        frame_id = insert_frame(frame, analysis)
        alerts = evaluate_alerts(frame, analysis, prior_frames)
        for alert in alerts:
            insert_alert(
                frame_id=frame_id,
                timestamp=frame.timestamp,
                severity=alert["severity"],
                rule_name=alert["rule_name"],
                message=alert["message"],
            )
        prior_frames.append({
            "timestamp": frame.timestamp,
            "location": frame.location,
            "description": frame.description,
            "objects": analysis.objects,
        })
    return analyzer_label
