import json
from backend.agents.test_executors import TestExecutor

test_plan = [
    {
        "test_id": "s1_mock",
        "test_name": "XSS via fullName",
        "category": "security",
        "test_type": "xss",
        "injection_type": "xss",
        "target_field": "testTarget",
        "test_payload": "<script>console.log('XSS')</script>"
    }
]

def main():
    print("Testing execute_security_tests with a local mock page...")
    executor = TestExecutor()
    
    # We will patch the executor to navigate to a local data URL that logs our payload
    original_execute = executor.execute_security_tests
    
    html = """
    <html><body>
    <input name='testTarget' id='testTarget'/>
    <button type='submit'>Submit</button>
    <script>
      document.querySelector('button').addEventListener('click', () => {
         const val = document.querySelector('input').value;
         console.log("Logged input: " + val);
      });
    </script>
    </body></html>
    """
    data_url = "data:text/html;charset=utf-8," + html.replace('\n', '%0A').replace('"', '%22')

    results = executor.execute_security_tests(data_url, test_plan)
    
    print("\n\n--- RESULTS ---")
    print(json.dumps(results, indent=2))
    
    for r in results:
        if r.get("vulnerability_found"):
            print("SUCCESS! Vulnerability was detected by the test executor.")
        else:
            print("FAILURE! Vulnerability was missed.")

if __name__ == "__main__":
    main()
