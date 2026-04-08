import asyncio
from backend.agents.agentic_orchestrator import AgenticOrchestrator

async def run_tests():
    agent = AgenticOrchestrator()
    print("\n--- Test 1: Slow Website ---")
    url1 = "https://the-internet.herokuapp.com/login"
    try:
        report1 = agent.run(url=url1)
        print("Test 1 Finished.")
    except Exception as e:
        print(f"Error on Test 1: {e}")

    print("\n--- Test 2: Complex Form ---")
    url2 = "https://demoqa.com/automation-practice-form"
    try:
        report2 = agent.run(url=url2)
        print("Test 2 Finished.")
        bugs = report2.get("bugs_found", [])
        print(f"Bugs found: {len(bugs)}")
    except Exception as e:
        print(f"Error on Test 2: {e}")

if __name__ == "__main__":
    asyncio.run(run_tests())
