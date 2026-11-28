---
name: playwright-ui-verification
description: Verify layout and user-facing behavior with Playwright MCP after implementing changes that affect the web interface or browser-facing functionality.
---

# Playwright UI verification

After implementing a change that affects the interface or browser-facing functionality, verify it in a running application using Playwright MCP before reporting the task complete. Follow the repository's instructions for starting the application and use a safe local or otherwise authorized environment.

1. Identify the affected pages, expected behavior, and relevant viewport sizes from the task and existing interface. Start the required services if they are not already available.
2. Use Playwright MCP to inspect the affected pages at desktop and mobile widths when applicable. Check layout, readability, clipping, overflow, and alignment against the requirements or supplied reference.
3. Exercise the changed user flows, including relevant success, validation, and error states where practical. Confirm the visible results and check browser console errors related to the change.
4. Fix issues found within the task scope and repeat the affected checks. Report what was checked and the outcome. If the browser, application, data, or a required integration is unavailable, report the blocker and precisely what remains unverified; do not claim the verification passed.

Use test data and avoid irreversible actions or changes to real user data. Browser verification supplements the project's required automated checks.
