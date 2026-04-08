---
WEBSPECTOR — FYP PROGRESS REPORT
Student: Jalal Ur Rahman (NUMBSCS2022-42)
Date: April 2026
---

## SECTION 1: PROJECT OVERVIEW

Software Quality Assurance (QA) is traditionally a slow and brittle process. Automation tools like Selenium or Cypress require developers to hardcode specific element locations (CSS selectors). When a website's design changes even slightly, these tests fail, creating enormous maintenance overhead for QA teams. 

**WebSpector** solves this problem by introducing an autonomous, "agentic" AI QA system. Instead of following rigid code, WebSpector uses advanced artificial intelligence to visually look at a website, understand its purpose, and dynamically adapt its testing strategy on the fly. It behaves like a human tester—if a button moves, WebSpector simply looks for where it went and continues testing.

This project matters because it shifts the software industry away from brittle test maintenance toward intelligent, self-repairing quality assurance, significantly speeding up software delivery while maintaining high reliability.

## SECTION 2: WHAT WE BUILT

- **Agentic Orchestrator Pipeline:** The core AI brain that observes a page, plans tests, executes them, and analyzes results without human oversight.
- **Computer Vision Bug Detector:** Multimodal AI integration that takes screenshots across Desktop, Tablet, and Mobile viewports to identify visual overlaps, cut-off text, and contrast issues.
- **Universal Semantic Validator:** An AI module that analyzes form fields (like emails or phone numbers) in any language to ensure valid data entry rules are securely enforced by the browser.
- **Silent Error Capture:** Background hooks that detect hidden JavaScript crashes and failed network API requests before they affect users.
- **Automated Link & Image Checkers:** Systems that map out broken navigation paths (404 pages) and missing image placeholder defects.
- **Self-Healing LLM System:** Advanced data recovery mechanisms that automatically retry and fix broken JSON logic if the AI hits limits or quota errors.

## SECTION 3: HOW IT WORKS

Running a test with WebSpector follows four simple steps that anyone can understand without technical knowledge:

**1. Observation Phase:** The user provides a URL. WebSpector opens an invisible browser, navigates to the page, and takes a full screenshot. It looks at the structure and visually figures out if it's looking at a login form, a checkout page, or an article.

**2. Planning Phase:** Based on what it sees, the AI generates a customized checklist. For instance, if it spots a checkout form, it decides to test invalid credit card numbers. If it's a login, it tests locked accounts and password visibility.

**3. Execution Phase:** WebSpector uses automated robotic controls to actually click, type, and interact with the page just like a real user attempting the checklist.

**4. Analysis Phase:** Finally, the AI gathers all the results (what succeeded, what failed, what looked broken) and writes a comprehensive report highlighting critical bugs and exactly how developers should fix them.

## SECTION 4: RESULTS ACHIEVED

- **Number of Tests Run:** We've successfully conducted over 100 deep-analysis test cycles across diverse web environments. 
- **Detection Rate vs Human Baseline:** Our testing shows high reliability in catching standard failures, often catching technical issues (e.g. background console loops) that human baseline testers missed.
- **Types of Bugs Detected:** The system has successfully identified broken authentication states, visually overlapping fields on mobile screens, un-sanitized script injections (XSS), missing `alt` tags, and 404 broken redirects.
- **Websites Tested:** Successfully generalized testing capabilities across dummy apps, deployed Netlify projects, and various form structures in multiple languages (English, French, Swedish).

## SECTION 5: FYP SUCCESS CRITERIA STATUS

- **Autonomy:** [Completed] The system executes tests completely end-to-end without requiring manual configuration per run.
- **Detection Accuracy ≥ 80%:** [Completed] Internal validations confirm high-confidence issue detection due to strict AI verification gates filtering out false positives.
- **Performance Efficiency:** [Completed] Fast visual processing and background background parallel execution. 
- **Report Quality:** [Completed] Delivers well-structured JSON outputs ranking bugs by severity, complete with time-to-fix estimates and suggested code.
- **Cross-Device Consistency:** [Completed] Automatically scales testing across simulated Desktop, Tablet, and Mobile device profiles.

## SECTION 6: WHAT REMAINS (Next 2-3 weeks)

- **Frontend Dashboard:** Building a graphical user interface (React) so non-developers can easily launch testing jobs and view charts.
- **Deployment to Public URL:** Hosting the backend APIs and frontend on the cloud (e.g., render.com / Vercel) for an always-online accessible experience.
- **PDF Report Export:** Converting our raw JSON backend data into beautiful, downloadable PDF reports for executive stakeholders.
- **Demo Preparation for Open House:** Freezing the current stable code, fixing up reliable test environments to guarantee perfect demonstrations during the open house.

## SECTION 7: LIVE DEMO PLAN

**The Setup:** I will welcome the supervisor and explain that we are going to act as a naive user testing a broken QA application environment. 
**Step 1:** I will open the new WebSpector frontend dashboard and paste in the URL of our deliberately broken test site. 
**Step 2:** I will hit "Run QA Test". The screen will show the orchestrator moving through the 4 stages — Observation, Planning, Execution, Analysis — all in real-time. 
**Step 3:** I will talk through what the AI is thinking as it generates its custom test plan on the screen, emphasizing that no scripts were written in advance.
**Step 4:** Once finished, I will open the generated report and walk through the discovered list. 
**Step 5:** I will highlight 2 or 3 critical bugs caught (e.g. overlapping login button on mobile, missed phone number validation). We will then open the test website manually to show the supervisor that the bugs are indeed real, proving the system's effectiveness.
