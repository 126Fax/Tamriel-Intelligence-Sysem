import json
import tempfile
import unittest
from pathlib import Path

from patient_health.assistant import analyse_symptoms, get_history, save_report


class PatientHealthAssistantTests(unittest.TestCase):
    def test_common_cold_is_possible_match(self):
        result = analyse_symptoms("I have a runny nose and sore throat")
        self.assertEqual(result["level"], "information")
        self.assertIn("Common cold", [item["name"] for item in result["matches"]])

    def test_hay_fever_match(self):
        result = analyse_symptoms("My eyes are itchy and I keep sneezing")
        self.assertIn("Seasonal allergies (hay fever)", [item["name"] for item in result["matches"]])

    def test_emergency_overrides_minor_matches(self):
        result = analyse_symptoms("I have a runny nose and severe difficulty breathing")
        self.assertEqual(result["level"], "emergency")
        self.assertEqual(result["matches"], [])
        self.assertIn("999", result["message"])

    def test_unknown_symptoms_do_not_force_a_diagnosis(self):
        result = analyse_symptoms("My fingers feel unusual")
        self.assertEqual(result["level"], "uncertain")
        self.assertEqual(result["matches"], [])

    def test_empty_input_rejected(self):
        with self.assertRaises(ValueError):
            analyse_symptoms("  ")

    def test_history_is_saved_locally(self):
        with tempfile.TemporaryDirectory() as folder:
            db = Path(folder) / "test.sqlite3"
            result = analyse_symptoms("I have a runny nose")
            report_id = save_report("I have a runny nose", result, db)
            history = get_history(db)
            self.assertEqual(history[0]["report_id"], report_id)
            self.assertEqual(history[0]["symptom_text"], "I have a runny nose")


if __name__ == "__main__":
    unittest.main()
