from backend.agents.agentic_orchestrator import AgenticOrchestrator
print("Initializing orchestrator...")
orchestrator = AgenticOrchestrator()

dummy_page_understanding = {
    "page_pattern": "Contact Form",
    "user_goal": "Submit an inquiry",
    "critical_elements": [
        {"element_description": "Submit Button", "why_critical": "Actions the form"}
    ],
    "dom_structure": {
        "fields": [
            {"name": "email", "type": "text", "label": "Email", "required": True},
            {"name": "message", "type": "textarea", "label": "Message", "required": True}
        ],
        "semantic_mapping": {
            "email": "email",
            "message": "message"
        }
    },
    "semantic_issues": [
        {
            "field_name": "email",
            "actual_type": "text",
            "expected_type": "email",
            "issue_description": "Email field lacks validation"
        }
    ]
}

print("Running _stage2_generate_plan...")
try:
    plan = orchestrator._stage2_generate_plan(dummy_page_understanding)
    print("Stage 2 completed successfully. Check stage2_prompt_debug.txt")
except Exception as e:
    print(f"Error during stage 2: {e}")
