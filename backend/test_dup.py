from playwright.sync_api import sync_playwright
from backend.agents.test_executors import TestExecutor

def run_test():
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        page = browser.new_page()
        page.goto("https://aquamarine-crostata-01ee57.netlify.app/")
        page.wait_for_timeout(2000)

        # We must fill the form before double clicking submit, otherwise the form
        # will just reject the first click due to "required fields" and not even attempt a submit,
        # which means it will NOT disable the button or show a spinner!

        # Let's fill the form fields first
        page.fill('input[name="fullName"]', "Testing")
        page.fill('input[name="email"]', "test@example.com")
        page.fill('input[name="phone"]', "1234567890")
        page.select_option('select[name="subject"]', index=1)
        page.fill('textarea[name="message"]', "This is a test message to let the form pass validation.")
        
        executor = TestExecutor()
        res = executor._test_duplicate_submit(page, "https://aquamarine-crostata-01ee57.netlify.app/")
        
        print(res)

        browser.close()

if __name__ == "__main__":
    run_test()
