"""Grounded follow-up question answering over the local frame index."""
from __future__ import annotations

import os
from google import genai

from storage import get_alerts, get_frames


def answer_question(question: str, api_key: str | None = None) -> tuple[str, list[dict]]:
    records = get_frames(search=question)
    # If natural-language query does not match a literal word, provide the full small demo context.
    context = records if records else get_frames()
    alerts = get_alerts()
    if not context:
        return "No frames are indexed yet. Run the demo simulation first.", []

    concise_context = [
        {"timestamp": f["timestamp"], "location": f["location"], "objects": f["objects"],
         "activity": f["activity"], "summary": f["summary"]}
        for f in context[:40]
    ]
    key = api_key or os.getenv("GEMINI_API_KEY")
    if key:
        try:
            client = genai.Client(api_key=key)
            prompt = f"""Answer the user's question using ONLY the indexed evidence below.
If evidence is insufficient, say so. Do not invent identities, causes or events.
Question: {question}
Indexed frames: {concise_context}
Recorded alerts: {alerts}
Give a concise answer and mention relevant timestamps."""
            response = client.interactions.create(
                model=os.getenv("GEMINI_MODEL", "gemini-3.5-flash-lite"), input=prompt
            )
            answer = response.output_text or "The AI returned an empty response."
            return answer, context
        except Exception as exc:
            fallback_note = f"AI Q&A unavailable ({type(exc).__name__}); showing evidence-based result. "
    else:
        fallback_note = "AI Q&A is not configured; showing evidence-based result. "

    q = question.lower()
    vehicle_query = any(term in q for term in ("vehicle", "vehicles", "truck", "van", "car", "ford", "f150"))
    person_query = any(term in q for term in ("person", "people", "worker", "loiter", "suspicious"))
    gate_query = "gate" in q
    time_query = any(term in q for term in ("when", "time", "timestamp", "midnight", "morning", "night"))

    def matches(frame: dict) -> bool:
        searchable = (frame["description"] + " " + " ".join(frame["objects"]) + " " + frame["activity"]).lower()
        if vehicle_query and not any(term in searchable for term in ("truck", "van", "car", "vehicle", "ford f150")):
            return False
        if person_query and not any(term in searchable for term in ("person", "people", "worker", "loiter")):
            return False
        if gate_query and "gate" not in frame["location"].lower() and "gate" not in searchable:
            return False
        if not (vehicle_query or person_query or gate_query or time_query):
            return any(term in searchable for term in [t for t in q.split() if len(t) > 2])
        return True

    selected = [f for f in context if matches(f)]
    if not selected:
        selected = context
    lines = [f"{f['timestamp']} — {f['summary']} (location: {f['location']})" for f in selected[:8]]
    return fallback_note + "Relevant indexed evidence:\n" + "\n".join(lines), selected
