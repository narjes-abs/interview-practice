# Streamlit for the UI

The original brief ruled out Streamlit and leaned towards a production-style Python framework (NiceGUI or Reflex). We chose Streamlit anyway because the Sprint 1 assignment (`docs/assignment/115.md`) names only Streamlit or Next.js, and a learning project of acceptable-product quality is better served by the stack the reviewer expects. Keep the UI layer thin and the interview, report and model logic in plain Python modules, so the UI could be swapped later without a rewrite.

## Considered Options

- NiceGUI: FastAPI-based and easy to fit with dependency injection, but not named in the assignment, so the reviewer might not accept it.
- Reflex: compiles to Next.js, but slower to build and still a less obvious fit for the assignment.
- FastAPI + HTMX, Next.js: too much UI work for the scope, and Next.js breaks the Python-only rule.
