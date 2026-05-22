# main.py
from agent.web_agent import WebSpectorAgent
import uuid
import sys
import os
import json


def generate_qa_report(results_dict, session_id):
    """Send structured field test results to an LLM and save a manager-friendly report.

    The LLM prompt is tailored to produce a clear QA validation report for
    non-technical managers and developers.
    """
    api_key = os.environ.get("OPENAI_API_KEY")
    if not api_key:
        print("[main] OPENAI_API_KEY not set; skipping LLM QA report generation.")
        return None

    base_prompt = (
        "You will receive structured test results for multiple web form fields.\n"
        "Generate a professional, easy-to-read QA validation report.\n\n"
        "For each field, write:\n\n"
        "Field: <name>\n\n"
        "✔ Summary in simple language (what this field is meant to accept)\n"
        "Valid Input Behavior:\n"
        "- Which valid inputs were accepted properly?\n"
        "- Did any valid input get rejected incorrectly?\n\n"
        "Invalid Input Behavior:\n"
        "- Which invalid inputs were blocked as expected?\n"
        "- ❗ Highlight invalid inputs that were incorrectly accepted\n\n"
        "Verdict: PASS if validation works correctly\n"
        "         FAIL if invalid input is accepted or validation missing\n\n"
        "Then provide a final section:\n\n"
        "Overall Summary:\n"
        "- Total fields tested\n"
        "- Passed\n"
        "- Failed\n\n"
        "Key Issues to Fix:\n"
        "- List validation vulnerabilities in simple bullet points\n\n"
        "Final Recommendation:\n"
        "- Suggest best validation rules for fixing detected problems\n\n"
        "Output should be formatted cleanly, readable to non-technical viewers, "
        "and highlight problems clearly in a friendly QA tone."
    )

    user_content = base_prompt + "\n\nHere are the structured test results as JSON:\n" + json.dumps(results_dict, indent=2)

    report_text = None
    # Prefer new OpenAI Python client if available
    try:
        from openai import OpenAI

        client = OpenAI()
        model = os.environ.get("OPENAI_MODEL", "gpt-3.5-turbo")
        resp = client.chat.completions.create(
            model=model,
            messages=[{"role": "user", "content": user_content}],
            temperature=0.2,
            max_tokens=2000,
        )
        report_text = resp.choices[0].message.content.strip()
    except Exception:
        try:
            import openai

            openai.api_key = api_key
            model = os.environ.get("OPENAI_MODEL", "gpt-3.5-turbo")
            resp = openai.ChatCompletion.create(
                model=model,
                messages=[{"role": "user", "content": user_content}],
                temperature=0.2,
                max_tokens=2000,
            )
            report_text = resp["choices"][0]["message"]["content"].strip()
        except Exception as e:
            print(f"[main] LLM call failed: {e}")
            return None

    report_dir = "reports"
    os.makedirs(report_dir, exist_ok=True)
    report_path = os.path.join(report_dir, f"qa_validation_report_{session_id}.md")
    try:
        with open(report_path, "w", encoding="utf-8") as f:
            f.write(report_text)
        print(f"[main] QA validation report written to {report_path}")
    except Exception as e:
        print(f"[main] Failed to write QA report: {e}")
        return None

    return report_path


def main():
    # Prompt the user for a URL when run; allow CLI arg as an optional default
    default_url = sys.argv[1] if len(sys.argv) > 1 else ''
    prompt = "Enter the website URL to test (include https:// or file:///)."
    if default_url:
        prompt += f" [default: {default_url}]"
    prompt += "\nURL: "

    url = input(prompt).strip()
    if not url and default_url:
        url = default_url
    if not url:
        print("No URL provided. Exiting.")
        sys.exit(1)

    session = str(uuid.uuid4())[:8]
    agent = WebSpectorAgent(headless=True)   # run headless for automated validation

    try:
        agent.visit(url)
    except Exception as e:
        print(f"Failed to visit {url}: {e}")
        agent.close()
        return

    try:
        # Optional: capture initial screenshots and DOM for debugging context
        screenshots = agent.screenshot(session)
        dom_path = agent.dump_dom(session)

        # Run structured per-field input matrix tests for QA
        raw_results = agent.run_field_input_matrix_tests(label=session)
        if isinstance(raw_results, dict) and 'error' not in raw_results:
            print("[main] Field matrix tests completed.")
            # Persisted JSON path is printed by the agent method.

            # Send results to LLM to generate manager/developer-friendly QA report
            report_path = generate_qa_report(raw_results, session)
            if report_path:
                print(f"[main] Final QA report: {report_path}")
        else:
            print(f"[main] Field matrix tests returned: {raw_results}")

        # Optional: still follow some internal links and save a simple report
        agent.follow_links(max_links=6)
        agent.save_report(session)
    except Exception as e:
        print(f"Error during interactive steps: {e}")
    finally:
        agent.close()
        print("Agent finished.")

if __name__ == "__main__":
    main()
