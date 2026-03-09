# QA Test Report: Contact Form

**Tested URL:** `https://aquamarine-crostata-01ee57.netlify.app/`
**Date:** 2026-02-26

## 1. Test Scope & Form Identification
The following fields and interactive elements were identified and tested:
- **Full Name** (`text`): Required
- **Email Address** (`email`): Required
- **Phone Number** (`tel`): Optional
- **Subject** (`select`): Required (Options: General Inquiry, Support, Feedback, Other)
- **Message** (`textarea`): Required (Min 10 characters)
- **Newsletter Subscription** (`checkbox`): Optional
- **Buttons**: Submit and Reset

## 2. Test Execution & Results

### ✅ Positive Testing (Valid Data Submission)
*   **Action**: Fill all fields with valid data and submit.
*   **Result**: _Partial Pass / Functional Bug_. The button enters a loading state, form fields clear, and data is logged to the console.
*   **Defects**: 
    - The `newsletter` checkbox state is **not captured** in the final form data object.
    - The `phone` field data is mapped incorrectly, invariably logging as an empty string.
    - There is **no visual success feedback** (toast notification or success message) for the user to know their submission worked.

### ❌ Negative Testing (Empty & Invalid Data Submission)
*   **Action**: Submit the form completely empty.
*   **Result**: _Pass_. Validation correctly blocks submission and highlights errors:
    *   *Full Name*: "Full name is required"
    *   *Email*: "Email is required"
    *   *Subject*: "Please select a subject"
    *   *Message*: "Message must be at least 10 characters"

*   **Action**: Enter invalid formats into specific fields.
*   **Result**: _Fail (Email Validation)_. 
    *   **Phone Validation**: Pass. Invalid strings (e.g., `abc-123`) mark the field as invalid.
    *   **Message Validation**: Pass. Enforces 10-char minimum and shows character counter.
    *   **Email Validation**: Fail. Accepts malformed strings like `invalid-email` and `test@`, marking them as valid formats (green border) and allowing submission.

## 3. Advanced Testing (Accessibility, Security, & Edge Cases)

### ♿ Accessibility (a11y)
*   **Result**: _Pass_
*   **Keyboard Navigation**: Full navigation via the `Tab` key is supported. All text fields, the dropdown, checkbox, and buttons are accessible without a mouse.
*   **Focus Indicators**: Clearly visible blue focus rings appear around all elements when focused via keyboard.
*   **Screen Reader Support**: All form fields share an implicit or explicit association with `<label>` elements in the DOM.

### 🛡️ Security (Cross-Site Scripting - XSS)
*   **Result**: _Fail (High Risk)_
*   **Action**: Attempted to submit a basic XSS payload (`<script>alert('XSS')</script>`) in the "Full Name" and "Message" fields.
*   **Observation**: The form accepted the payload without any frontend sanitization or escaping, logging the raw HTML tags directly to the console. If this data is rendered on a backend dashboard without server-side escaping, it will execute malicious scripts.

### ⚠️ Edge Cases (Input Limits & Stress Testing)
*   **Result**: _Mixed_
*   **Character Limits (Fail)**: There are no frontend maximum character limits enforced on the "Full Name" or "Message" fields. The form successfully processed strings exceeding 3,400 characters, which could lead to database truncation or buffer issues if not handled by the server.
*   **Duplicate Submissions (Pass)**: The form correctly prevents duplicate submissions. Rapidly double-clicking the "Submit" button triggers the loading state, temporarily disabling the button and preventing multiple network requests.

## 4. Defect Summary & Recommendations

| Severity | Issue Description | Recommendation |
| :--- | :--- | :--- |
| **High** | Email validation logic is flawed, accepting malformed addresses like `test@`. | Implement a stricter regex standard or use HTML5 built-in validation. |
| **High** | Form is vulnerable to basic XSS payloads (no frontend sanitization). | Sanitize inputs on the frontend (e.g., escaping `<` and `>`) and ensure strict server-side validation. |
| **Medium** | Form payload missing `newsletter` checkbox state and improperly handling `phone` data. | Verify the `onSubmit` handler maps all state variables appropriately to the payload object. |
| **Medium** | Missing user feedback upon successful submission. | Add a success toast, alert, or redirect after form submission completes. |
| **Low** | No maximum character limits on text fields. | Add `maxlength` attributes to `input` and `textarea` elements. |

## 5. Test Recordings & Artifacts

Below is a video recording of the automated QA execution:
![QA Form Test Recording](C:/Users/jalal/.gemini/antigravity/brain/2a9d7273-98ff-4694-8fb9-87d1342ef24f/qa_form_test_1772132010697.webp)

Screenshots of Advanced Testing and Defects:
![Tab Focus Navigation](C:/Users/jalal/.gemini/antigravity/brain/2a9d7273-98ff-4694-8fb9-87d1342ef24f/tab_focus_1_1773078035841.png)
![Email Validation Defect](C:/Users/jalal/.gemini/antigravity/brain/2a9d7273-98ff-4694-8fb9-87d1342ef24f/email_validation_test_1772132741964.png)
![XSS Payload Post-Submission](C:/Users/jalal/.gemini/antigravity/brain/2a9d7273-98ff-4694-8fb9-87d1342ef24f/post_submission_xss_1773078406566.png)
