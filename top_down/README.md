# Legacy Top-down AI – Tamriel Lore Assistant

This directory contains the original rule-based Elder Scrolls lore assistant retained for repository history and regression testing. It is not used by the Patient Health Assistant.

The current project entry point is:

```bash
python -m patient_health
```

The patient-health implementation is documented in [../docs/PATIENT_HEALTH_ASSISTANT.md](../docs/PATIENT_HEALTH_ASSISTANT.md). Do not import lore records or the legacy SQLite database into the patient-health application.
