# Patient Health Assistant

## Purpose
This application is a small educational prototype that lets a person describe symptoms in ordinary language, compares symptom phrases with a curated list of common, generally minor conditions, and stores a local history of symptom reports.

It is not a medical device, diagnostic system, or replacement for a GP, pharmacist, NHS 111 or emergency services. A keyword match is not a probability and must not be presented as a confirmed condition.

## Run
From the repository root:

```bash
python -m patient_health
```

Run tests:

```bash
python -m unittest tests.test_patient_health_assistant -v
```

## How it works
1. The user enters a symptom description.
2. The system checks urgent warning phrases first. Emergency phrases suppress all minor-condition suggestions and display 999 advice.
3. Otherwise, it compares the description with symptom phrases in `patient_health/conditions.json`.
4. It displays up to three possible matches, matched phrases and general self-care information.
5. It stores the entered symptom text, timestamp, triage level and possible matches in a local SQLite file at `patient_health/patient_history.sqlite3`.
6. The `history` command displays previous reports on that computer.

## Scope and safety
The knowledge base deliberately focuses on common conditions such as colds, hay fever, tension-type headache, mild dehydration, indigestion/reflux, mild gastroenteritis, muscle strain and flu-like symptoms. The list is incomplete. The assistant does not rule out serious conditions and cannot safely assess every combination of symptoms.

The prototype checks a short list of emergency and urgent warning phrases. This list is not exhaustive. If a person feels seriously unwell or is worried, they should seek professional help regardless of the assistant's output. In the UK, call 999 for a possible emergency and contact NHS 111 for urgent advice that is not an emergency.

## Privacy
The database is stored locally and is not encrypted. Do not enter names, addresses, NHS numbers or other identifying information. Do not use real patient data for coursework testing. A production system would require appropriate clinical safety review, access controls, encryption, retention rules, consent, audit logging and UK data-protection compliance.

## Limitations
- Matching is based on phrase overlap, not clinical reasoning or a trained medical model.
- It does not ask adaptive follow-up questions or collect vital signs.
- Similar symptoms can have many causes.
- The emergency phrase list cannot identify every emergency.
- The local SQLite history is a prototype and is not suitable for real clinical records.

## Coursework testing
Use fictional examples only. Test a minor symptom match, an unknown symptom, an empty input, a report-history save, and an emergency warning phrase. The expected behaviour is documented in `tests/test_patient_health_assistant.py`.
