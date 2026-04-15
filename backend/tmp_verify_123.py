import json
import logging
import sys

# Windows console encoding fix
sys.stdout.reconfigure(encoding='utf-8')
sys.stderr.reconfigure(encoding='utf-8')

from agents.agentic_orchestrator import AgenticOrchestrator

def run_tests():
    try:
        o = AgenticOrchestrator()
        
        url1 = "https://aquamarine-crostata-01ee57.netlify.app/"
        print(f"\n\n{'='*80}\n=== RUNNING TEST 1: {url1} ===\n{'='*80}")
        res1 = o.test_agentic(url1)
        with open("report_test1.json", "w", encoding='utf-8') as f:
            json.dump(res1, f, indent=2)
            
        url2 = "https://webspectortestingpage.netlify.app/"
        print(f"\n\n{'='*80}\n=== RUNNING TEST 2: {url2} ===\n{'='*80}")
        res2 = o.test_agentic(url2)
        with open("report_test2.json", "w", encoding='utf-8') as f:
            json.dump(res2, f, indent=2)
            
        print("\n\nAll tests completed successfully. Check report_test1.json and report_test2.json.")
    except Exception as e:
        print(f"Error occurred: {e}")

if __name__ == "__main__":
    run_tests()
