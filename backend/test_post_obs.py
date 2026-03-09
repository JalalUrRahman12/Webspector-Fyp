import json
import sys
import os

# Ensure the backend directory is in the path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from agents.agentic_orchestrator import AgenticOrchestrator

def main():
    print("Testing post-submission observations...")
    url = "https://aquamarine-crostata-01ee57.netlify.app/"
    orchestrator = AgenticOrchestrator()
    print("Running stages manually to intercept test results...")
    obs = {
        "page_pattern": "contact_form",
        "dom_structure": {
            "semantic_mapping": {
                "fullName": "user_full_name",
                "email": "user_email",
                "phone": "user_phone",
                "subject": "user_subject",
                "message": "user_message",
                "newsletter": "form_checkbox"
            }
        }
    }
    
    plan = {
        "functional_tests": [
            {
                "test_id": "f4",
                "test_type": "valid_input",
                "test_name": "Submit with all valid data",
                "target_element": "form",
                "test_data": {
                    "fullName": "Test User",
                    "email": "test@example.com",
                    "phone": "1234567890",
                    "subject": "General Inquiry",
                    "message": "This is a valid test message with sufficient length.",
                    "newsletter": "on"
                },
                "expected_behavior": "Should submit successfully",
                "why_critical": "Core user flow must work"
            }
        ]
    }
    
    results = orchestrator._stage3_execute(url, plan, obs)
    with open("results.json", "w", encoding="utf-8") as f:
        json.dump(results, f, indent=2)
    print("Stage 3 results saved to results.json")
    report = orchestrator._stage4_analyze(url, obs, plan, results)
    print("\n--- FINAL REPORT ---")
    with open("report.json", "w", encoding="utf-8") as f:
        json.dump(report, f, indent=2)
    print("Report saved to report.json")

if __name__ == "__main__":
    main()
