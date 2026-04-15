import asyncio
import sys
from playwright.sync_api import sync_playwright
sys.path.append(".")
from agents.test_executors import TestExecutor

def run_test():
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        page = browser.new_page()
        url = "https://prismatic-khapse-e70954.netlify.app/"
        page.goto(url)
        page.wait_for_load_state("networkidle")
        
        executor = TestExecutor()
        result = executor._test_duplicate_submit(page, url)
        print("Final Result:", result)
        browser.close()

if __name__ == "__main__":
    run_test()
