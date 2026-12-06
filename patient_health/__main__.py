"""Run with: python -m patient_health"""
from patient_health.assistant import analyse_symptoms, get_history, save_report


def main():
    print("Patient Health Assistant")
    print("Describe your symptoms in your own words.")
    print("Commands: history, exit")
    print("Do not enter your name, address, NHS number or other identifying details.")
    print("If this may be an emergency, call 999. This tool is not a diagnosis.\n")

    while True:
        try:
            text = input("You: ").strip()
        except (EOFError, KeyboardInterrupt):
            print("\nGoodbye.")
            break
        if text.casefold() in {"exit", "quit"}:
            print("Goodbye.")
            break
        if not text:
            continue
        if text.casefold() == "history":
            reports = get_history()
            if not reports:
                print("No symptom reports have been saved yet.")
            for report in reports:
                print(f"#{report['report_id']} | {report['recorded_at']} | {report['triage_level']} | {report['symptom_text']}")
            continue
        try:
            result = analyse_symptoms(text)
            save_report(text, result)
        except (OSError, ValueError) as error:
            print(f"Unable to process this report: {error}")
            continue
        print(f"\nAssistant: {result['message']}")
        for match in result["matches"]:
            print(f"\nPossible match: {match['name']}")
            print(match["description"])
            print("Matched symptoms: " + ", ".join(match["matched_symptoms"]))
            print("Self-care information:")
            for advice in match["self_care"]:
                print(f"- {advice}")
            print(match["when_to_seek_help"])
        print("\nRemember: seek professional advice if you are worried, or symptoms persist or worsen.\n")


if __name__ == "__main__":
    main()
