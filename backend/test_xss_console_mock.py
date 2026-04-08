import json
from backend.agents.test_executors import TestExecutor

test_plan = [
    {
        "test_id": "s1_mock",
        "test_name": "XSS via fullName",
        "test_type": "xss",
        "injection_type": "xss",
        "target_field": "fullName",
        "test_payload": "<script>console.log('XSS')</script>",
        "test_data": {"fullName": "<script>console.log('XSS')</script>"}
    }
]

def main():
    print("Testing execute_security_tests...")
    executor = TestExecutor()
    results = executor.execute_security_tests("https://aquamarine-crostata-01ee57.netlify.app/", test_plan)
    
    print("\n\n--- RESULTS ---")
    print(json.dumps(results, indent=2))
    
    for r in results:
        if r.get("vulnerability_found"):
            print("SUCCESS! Vulnerability was detected by the test executor.")
        else:
            print("FAILURE! Vulnerability was missed.")

if __name__ == "__main__":
    main()
