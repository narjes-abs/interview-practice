# Streamlit for the UI

The first draft ruled out Streamlit and leaned towards a production-style Python framework (NiceGUI or Reflex). We chose Streamlit anyway: it is the fastest way to a working, testable Python UI at this scope. Keep the UI layer thin and the interview, report and model logic in plain Python modules, so the UI could be swapped later without a rewrite.

## Considered Options

- NiceGUI: FastAPI-based and easy to fit with dependency injection, but more setup for the same result.
- Reflex: compiles to Next.js, but slower to build for little gain at this size.
- FastAPI + HTMX, Next.js: too much UI work for the scope, and Next.js breaks the Python-only rule.
