import asyncio
from backend.agents.agentic_orchestrator import AgenticOrchestrator
import json

def test_run():
    print("Testing Stage 4 modifications...")
    orchestrator = AgenticOrchestrator()
    url = "https://aquamarine-crostata-01ee57.netlify.app/"
    print(f"Running agentic_complete on {url}")
    
    report = orchestrator.test_agentic(url)
    
    print("\n" + "="*50)
    print("TEST REPORT VERIFICATION:")
    
    bugs_array = report.get("bugs_found", [])
    
    print(f"Total bugs count: {len(bugs_array)}")
    
    dup_submit_bug = any(
        "duplicate" in b.get("title", "").lower() or b.get("test_that_found_it", "") == "dup_submit"
        for b in bugs_array
    )
    print(f"Duplicate submission bug present: {dup_submit_bug}")
    
    for b in bugs_array:
        print(f" - {b.get('bug_id')}: {b.get('title')}")

    with open("test_report_output.json", "w", encoding="utf-8") as f:
        json.dump(report, f, indent=2)

if __name__ == "__main__":
    test_run()
