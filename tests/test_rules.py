from types import SimpleNamespace

from rules import evaluate_alerts


def make_frame(timestamp, location, description):
    return SimpleNamespace(timestamp=timestamp, location=location, description=description)


def make_analysis(objects):
    return SimpleNamespace(objects=objects)


def test_after_hours_person_at_gate_triggers_alert():
    frame = make_frame("2026-12-31T00:02:00", "main gate", "A person stands near the gate")
    alerts = evaluate_alerts(frame, make_analysis(["person"]), [])
    assert any(a["rule_name"] == "after_hours_gate_presence" for a in alerts)


def test_repeated_person_at_gate_triggers_loitering_alert():
    frame = make_frame("2026-12-31T00:02:00", "main gate", "A person remains near the gate")
    prior = [{
        "timestamp": "2026-12-30T23:58:00", "location": "main gate",
        "description": "A person walks near the gate", "objects": ["person"],
    }]
    alerts = evaluate_alerts(frame, make_analysis(["person"]), prior)
    assert any(a["rule_name"] == "possible_loitering" for a in alerts)


def test_daytime_worker_does_not_trigger_after_hours_alert():
    frame = make_frame("2026-12-30T11:42:10", "loading dock", "Two workers are walking")
    alerts = evaluate_alerts(frame, make_analysis(["workers"]), [])
    assert not any(a["rule_name"] == "after_hours_gate_presence" for a in alerts)
