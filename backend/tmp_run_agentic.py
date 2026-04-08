import sys
import os
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from agents.agentic_orchestrator import AgenticOrchestrator

orchestrator = AgenticOrchestrator()
url = "https://aquamarine-crostata-01ee57.netlify.app/"
print(f"Running full agentic test on {url}...")
try:
    report = orchestrator.test_agentic(url)
    print("Test completed successfully.")
except Exception as e:
    print(f"Error occurred: {e}")
