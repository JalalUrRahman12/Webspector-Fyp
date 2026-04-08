import json
import logging
from backend.agents.agentic_orchestrator import AgenticOrchestrator

logging.basicConfig(level=logging.INFO)

dummy_understanding = {"dom_structure": {"fields": [], "semantic_mapping": {}}}

broken_json1 = """
{
  "visual_tests": [
    {
      "test_name": "Test 1"
    }
  ],
  "functional_tests": [
    {
      "test_name": "Test 2"
    },
  ],
}
"""

broken_json2 = """
```json
{
  "visual_tests": [
    {
      "test_name": "Test 1"
    }
  ],
  "functional_tests": [
    {
      "test_name": "Test 2"
    }
```
"""

broken_json3 = """
{
  "visual_tests": [
    {
      "test_name": "Test 1, hello\nworld"
    }
  ]
}
"""

def main():
    agent = AgenticOrchestrator()
    print("--- Test 1 (Trailing Commas) ---")
    p1 = agent._parse_test_plan(broken_json1, dummy_understanding)
    print("P1 keys:", p1.keys() if isinstance(p1, dict) else type(p1))
    
    print("\n--- Test 2 (Markdown & Truncated) ---")
    p2 = agent._parse_test_plan(broken_json2, dummy_understanding)
    print("P2 keys:", p2.keys() if isinstance(p2, dict) else type(p2))

    print("\n--- Test 3 (Unescaped Newline) ---")
    p3 = agent._parse_test_plan(broken_json3, dummy_understanding)
    print("P3 keys:", p3.keys() if isinstance(p3, dict) else type(p3))

if __name__ == '__main__':
    main()
