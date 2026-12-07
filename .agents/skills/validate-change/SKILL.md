---
name: validate-change
description: Validate a FamilyFi for Home Assistant change before handoff or reproduce a CI failure using the project's existing checks.
---

# Validate a change

Work from the repository root. Follow [AGENTS.md](../../../AGENTS.md).

- Identify the scope: working changes, a branch against `origin/main`, or a failing CI job. State the base ref used.
- Every change runs the checks in AGENTS.md:

  ```sh
  python3.14 -m venv .venv && .venv/bin/pip install -r tests/requirements.txt
  .venv/bin/ruff check && .venv/bin/ruff format --check
  .venv/bin/python -m pytest -c tests/pytest.ini tests
  ```

- CI also runs hassfest, the Marketplace's checks and the app linter (`.github/workflows/`). To reproduce one of those jobs, run the commands in its workflow; if it needs a tool you can't run here, report it as unverified.
- A change to what the integration calls is checked against familyfi's `openapi/familyfi.v1.yaml` on familyfi `main`, and `const.py`'s `MIN_API_VERSION` still names the oldest FamilyFi API it reads.
- Record each command's exit status. A retried pass or a weakened test is not evidence a failure is fixed. Report the commands and results, and anything unverified, in the conversation or PR.
