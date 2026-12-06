# Patient Health Assistant

A Python educational prototype for symptom support and local symptom-history tracking. A user describes symptoms in ordinary language; the application compares them with a small knowledge base of common, generally minor conditions, displays cautious possible matches and general self-care information, and records each report locally in SQLite.

**This is not a diagnostic tool or a replacement for professional medical advice.** Emergency warning phrases take priority over minor-condition suggestions. If a possible emergency is present, the assistant advises calling 999.

## Quick start

```bash
python -m patient_health
```

No third-party Python packages are required for the patient-health prototype; it uses the Python standard library.

## Example

```text
You: I have a runny nose and keep sneezing
Assistant: These are possible explanations based on a small keyword knowledge base, not diagnoses. Several conditions can cause similar symptoms.
```

Try `history` to view previous symptom reports or `exit` to close the assistant.

## Tests

```bash
python -m unittest tests.test_patient_health_assistant -v
```

## Project structure

- `patient_health/assistant.py` — symptom matching, safety-first warning checks and SQLite history.
- `patient_health/conditions.json` — editable symptom and self-care knowledge base.
- `patient_health/__main__.py` — interactive command-line interface.
- `tests/test_patient_health_assistant.py` — automated tests.
- `docs/PATIENT_HEALTH_ASSISTANT.md` — design, limitations, privacy and test documentation.

## Safety and privacy

The condition list focuses on common minor complaints: common cold, seasonal allergies, tension-type headache, mild dehydration, indigestion/reflux, mild gastroenteritis, muscle strain and flu-like symptoms. It is incomplete and cannot rule out serious illness. Seek professional advice if symptoms persist, worsen or cause concern. In the UK, call 999 for emergencies or NHS 111 for urgent non-emergency advice.

Symptom reports are stored in a local, unencrypted SQLite database at `patient_health/patient_history.sqlite3`. Use fictional data only; do not enter identifying details or real patient information.

## Previous repository material

The original Tamriel/UESP extraction experiments and Rust pipeline remain in the repository as legacy development material. They are not used by the Patient Health Assistant. The new application has its own package, data file, tests and history database so the old lore database cannot contaminate patient symptom records.

See [Patient Health Assistant documentation](docs/PATIENT_HEALTH_ASSISTANT.md) for implementation details and limitations.
