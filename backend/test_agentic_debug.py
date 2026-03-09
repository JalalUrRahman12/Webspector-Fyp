"""
Debug script to test agentic pipeline manually
"""

import sys
sys.path.append('.')

from agents.agentic_orchestrator import AgenticOrchestrator

# Test
orchestrator = AgenticOrchestrator()

url = "https://aquamarine-crostata-01ee57.netlify.app/"

print("Testing agentic pipeline...")
print("="*70)

try:
    # Test Stage 1
    print("\n[DEBUG] Testing Stage 1...")
    understanding = orchestrator._stage1_understand(url)
    print(f"✓ Stage 1 OK: {understanding.get('page_pattern')}")
    
    # Test Stage 2
    print("\n[DEBUG] Testing Stage 2...")
    test_plan = orchestrator._stage2_generate_plan(understanding)
    print(f"✓ Stage 2 OK: {test_plan}")
    
    if not test_plan or not test_plan.get('functional_tests'):
        print("❌ STAGE 2 FAILED - No test plan generated!")
    else:
        print(f"✓ Tests generated: {len(test_plan.get('functional_tests', []))}")
    
except Exception as e:
    print(f"❌ ERROR: {e}")
    import traceback
    traceback.print_exc()