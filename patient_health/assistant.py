"""Conservative symptom support with local, minimal symptom-history tracking.

This is an educational prototype, not a diagnostic or emergency-care service.
"""
from __future__ import annotations

import json
import re
import sqlite3
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent
CONDITIONS_PATH = ROOT / "conditions.json"
DEFAULT_DB = ROOT / "patient_history.sqlite3"

# Symptoms that require urgent assessment take priority over minor-condition matches.
EMERGENCY_TERMS = (
    "severe difficulty breathing", "cannot breathe", "can't breathe",
    "chest pain", "pressure in chest", "signs of a stroke",
    "face drooping", "arm weakness", "slurred speech",
    "unconscious", "not responding", "severe allergic reaction",
    "swelling of tongue", "swelling of throat", "severe bleeding",
    "blue lips", "sudden confusion",
)
URGENT_TERMS = (
    "blood in vomit", "blood in stool", "severe pain",
    "persistent vomiting", "dehydration and fainting",
)


def load_conditions(path: Path = CONDITIONS_PATH) -> list[dict]:
    with Path(path).open("r", encoding="utf-8") as handle:
        conditions = json.load(handle)
    if not isinstance(conditions, list):
        raise ValueError("The conditions file must contain a JSON list.")
    for item in conditions:
        if not all(key in item for key in ("name", "description", "symptoms", "self_care", "when_to_seek_help")):
            raise ValueError("A condition record is missing required fields.")
    return conditions


def _normalise(text: str) -> str:
    return re.sub(r"[^a-z0-9 ]+", " ", text.casefold()).strip()


def _contains_phrase(text: str, phrase: str) -> bool:
    text_norm, phrase_norm = _normalise(text), _normalise(phrase)
    return bool(phrase_norm) and f" {phrase_norm} " in f" {text_norm} "


def analyse_symptoms(symptoms: str, conditions: list[dict] | None = None) -> dict:
    """Return a safety-first triage message and possible low-risk matches."""
    if not isinstance(symptoms, str) or not symptoms.strip():
        raise ValueError("Please enter at least one symptom.")

    text = symptoms.strip()
    lowered = _normalise(text)
    emergency = [term for term in EMERGENCY_TERMS if _contains_phrase(lowered, term)]
    urgent = [term for term in URGENT_TERMS if _contains_phrase(lowered, term)]

    if emergency:
        return {
            "level": "emergency",
            "message": "Your description includes a possible emergency warning sign. Call 999 now or go to A&E. Do not rely on this tool to assess these symptoms.",
            "matches": [],
            "matched_symptoms": emergency,
        }
    if urgent:
        return {
            "level": "urgent",
            "message": "Your description includes a warning sign that needs prompt medical advice. Contact NHS 111 now (or 999 if you become seriously unwell).",
            "matches": [],
            "matched_symptoms": urgent,
        }

    possible = []
    for condition in conditions if conditions is not None else load_conditions():
        matched = [term for term in condition["symptoms"] if _contains_phrase(lowered, term)]
        if matched:
            possible.append({
                "name": condition["name"],
                "description": condition["description"],
                "matched_symptoms": matched,
                "self_care": condition["self_care"],
                "when_to_seek_help": condition["when_to_seek_help"],
                "match_count": len(matched),
            })
    possible.sort(key=lambda item: item["match_count"], reverse=True)

    if not possible:
        return {
            "level": "uncertain",
            "message": "I could not find a suitable match in the limited list of common minor conditions. This does not mean nothing is wrong. Contact a pharmacist, GP or NHS 111 for advice, especially if symptoms persist or worsen.",
            "matches": [],
            "matched_symptoms": [],
        }
    return {
        "level": "information",
        "message": "These are possible explanations based on a small keyword knowledge base, not diagnoses. Several conditions can cause similar symptoms.",
        "matches": possible[:3],
        "matched_symptoms": sorted({s for item in possible for s in item["matched_symptoms"]}),
    }


def initialise_history(db_path: Path = DEFAULT_DB) -> None:
    with sqlite3.connect(db_path) as connection:
        connection.execute("""
            CREATE TABLE IF NOT EXISTS symptom_reports (
                report_id INTEGER PRIMARY KEY AUTOINCREMENT,
                recorded_at TEXT NOT NULL,
                symptom_text TEXT NOT NULL,
                triage_level TEXT NOT NULL,
                possible_matches TEXT NOT NULL
            )
        """)


def save_report(symptoms: str, result: dict, db_path: Path = DEFAULT_DB) -> int:
    initialise_history(db_path)
    with sqlite3.connect(db_path) as connection:
        cursor = connection.execute(
            """INSERT INTO symptom_reports
               (recorded_at, symptom_text, triage_level, possible_matches)
               VALUES (?, ?, ?, ?)""",
            (
                datetime.now(timezone.utc).isoformat(timespec="seconds"),
                symptoms.strip(),
                result["level"],
                json.dumps([item["name"] for item in result["matches"]]),
            ),
        )
        return int(cursor.lastrowid)


def get_history(db_path: Path = DEFAULT_DB, limit: int = 10) -> list[dict]:
    initialise_history(db_path)
    with sqlite3.connect(db_path) as connection:
        connection.row_factory = sqlite3.Row
        rows = connection.execute(
            """SELECT report_id, recorded_at, symptom_text, triage_level, possible_matches
               FROM symptom_reports ORDER BY report_id DESC LIMIT ?""",
            (limit,),
        ).fetchall()
    return [dict(row) for row in rows]
