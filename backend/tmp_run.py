import sys
import os
import json

sys.path.insert(0, os.path.dirname(__file__))
from agents.master_agent import WebSpectorAgent

if __name__ == "__main__":
    url = "https://aquamarine-crostata-01ee57.netlify.app/"
    print(f"Running agentic_complete on {url} ...")
    agent = WebSpectorAgent()
    report = agent.test_website(url=url, mode="agentic_complete")
    
    with open("final_agentic_report.json", "w", encoding="utf-8") as f:
        json.dump(report, f, indent=2, ensure_ascii=False)
        
    print("Report saved to final_agentic_report.json")
