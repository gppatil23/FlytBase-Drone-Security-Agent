"""Gemini-assisted semantic frame interpretation with a safe local fallback."""
from __future__ import annotations
from langchain_google_genai import ChatGoogleGenerativeAI
import json
import os
import re
from typing import Iterable
from dotenv import load_dotenv
load_dotenv()

from models import FrameAnalysis, SimulatedFrame


def _clean_json(text: str) -> str:
    text = text.strip()
    text = re.sub(r"^```(?:json)?\s*", "", text, flags=re.IGNORECASE)
    text = re.sub(r"\s*```$", "", text)
    return text.strip()


def rule_based_analysis(frame: SimulatedFrame) -> FrameAnalysis:
    """Transparent fallback for environments without a Gemini API key."""
    description = frame.description.lower()
    objects: list[str] = []
    known_terms = [
        "blue ford f150", "white delivery van", "person", "worker", "workers",
        "pickup truck", "truck", "van",
    ]
    for term in known_terms:
        if term in description and term not in objects:
            objects.append(term)
    if "loiter" in description:
        activity = "possible loitering"
    elif "enter" in description:
        activity = "vehicle entering property"
    elif "exit" in description:
        activity = "vehicle exiting property"
    elif "parked" in description or "stationary" in description:
        activity = "stationary vehicle"
    elif "walk" in description:
        activity = "walking activity"
    else:
        activity = "general activity"
    return FrameAnalysis(
        objects=objects,
        activity=activity,
        summary=frame.description,
        confidence=0.65,
        source="rules-fallback",
    )


def analyze_frames(frames: Iterable[SimulatedFrame], api_key: str | None = None) -> tuple[list[FrameAnalysis], str]:
    """Analyze a batch in one Gemini request; fall back cleanly on any API error.

    The input is text-described simulated footage, so the model performs semantic
    interpretation, not pixel-level computer vision.
    """
    frame_list = list(frames)
    key = api_key or os.getenv("GEMINI_API_KEY")
    model = ChatGoogleGenerativeAI(model="gemini-3.5-flash-lite")

    if not key:
        return [rule_based_analysis(frame) for frame in frame_list], "Rules fallback (no GEMINI_API_KEY configured)"

    try:
        from google import genai

        client = genai.Client(api_key=key)
        payload = [
            {
                "frame_no": frame.frame_no,
                "timestamp": frame.timestamp,
                "location": frame.location,
                "altitude_m": frame.altitude_m,
                "speed_mps": frame.speed_mps,
                "description": frame.description,
            }
            for frame in frame_list
        ]
        prompt = f"""You are the perception component of a property security analyst prototype.
Interpret these text-described simulated drone frames. Do not invent visual facts.
For each input frame return exactly one result, preserving frame_no and order.
Return ONLY a valid JSON array. Each item must have:
frame_no (integer), objects (array of concise object labels), activity (short phrase),
summary (one factual sentence), confidence (number 0 to 1).
If identity across frames is uncertain, do not claim it is the same person or vehicle.
Input frames:
{json.dumps(payload, ensure_ascii=False)}"""
        interaction = client.interactions.create(model=model, input=prompt)
        raw = _clean_json(interaction.output_text or "")
        parsed = json.loads(raw)
        if not isinstance(parsed, list) or len(parsed) != len(frame_list):
            raise ValueError("Gemini returned an unexpected number of frame analyses")

        by_frame = {int(item["frame_no"]): item for item in parsed if isinstance(item, dict) and "frame_no" in item}
        analyses: list[FrameAnalysis] = []
        for frame in frame_list:
            item = by_frame.get(frame.frame_no)
            if item is None:
                raise ValueError(f"Gemini response missing frame {frame.frame_no}")
            analyses.append(FrameAnalysis.from_dict(item, source="gemini"))
        return analyses, f"Gemini AI ({model})"
    except Exception as exc:
        fallback = [rule_based_analysis(frame) for frame in frame_list]
        return fallback, f"Rules fallback (Gemini unavailable: {type(exc).__name__})"
