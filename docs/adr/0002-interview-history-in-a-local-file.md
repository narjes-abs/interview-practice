# Interview History in a local file

The app is used for presenting and demoing, so past Interviews and their reports should survive a browser refresh and a server restart. We save every ended Interview to one git-ignored JSON file next to the feature (`backend/features/interview_history/cache/history.json`). The CV is never written, which keeps the privacy promise on the setup page ("deleted once the report is ready").

The file has no owner: everyone using one running copy sees the same history. That is acceptable for a single-user demo. Before hosting the app for several people, add user accounts or move the history into each browser.

## Considered Options

- Browser session only: simplest and matched the original scope, but a refresh or restart wipes it.
- Browser localStorage: per-user and safe for hosting, but needs an extra Streamlit component; more work than a demo needs.
