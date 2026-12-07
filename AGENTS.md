# FamilyFi for Home Assistant: agent notes

Instructions for coding agents (Codex, Claude Code) working in this repository; `CLAUDE.md` imports
this file. The [README](README.md) is for households and says what each folder is.

This repository holds the FamilyFi Home Assistant integration, FamilyFi for Home Assistant (the
Home Assistant app that runs FamilyFi) and the phone blueprints. FamilyFi itself, its API and the server side of the
app (pairing Home Assistant automatically, turning FamilyFi's own updater off) live in
[familyfi](https://github.com/nickberardi/familyfi). Read its `AGENTS.md`, `docs/api.md` and
`openapi/familyfi.v1.yaml` before changing what the integration calls.

## Rules

- **The agent rules hold here too.** familyfi's [agent rules](https://github.com/nickberardi/familyfi/blob/main/docs/agent-rules.md) say how the operator wants
  work done in every FamilyFi repository: merging, releases, breaking changes, mocks. The ones that
  bite here: the app follows only production (even-minor) releases the operator promoted; changes
  to `app.yml` or `release.yml`, bug hunt fixes and changes to these notes wait for the operator to
  merge; everything else auto-merges (rebase) once its reviewer passes.
- **Only FamilyFi's public API**, as a `home-assistant` paired device (`home-assistant:full`). Never add a FamilyFi route for
  Home Assistant here; a route or field it needs is a familyfi change first, built on the routes
  that already act on that resource.
- **No copy of FamilyFi's display rules.** Badges, status lines, the Blocked switch and what Unblock
  does come from the server's group card status (`include=status`). Shared logic is written in
  familyfi.
- **Polling stays light.** The integration reads every 30
  seconds and right after an action; reads touch FamilyFi's database only. The one exception is
  FamilyFi's installer (`GET /api/v1/settings/update`), which also asks the Watchtower updater beside
  FamilyFi and may ask GitHub: it is read only while a release is offered, at most every half hour,
  and every 30 seconds only while an install runs (then FamilyFi skips GitHub, and settles the run
  within 30 minutes).
- **The app runs a promoted FamilyFi release, by digest.** Its `version` equals that release, set
  only by the `App` workflow's PR; never raise it by hand past FamilyFi's `latest`. Only even minors are full releases (2.2, 2.4); odd
  minors (2.3.x) are pre-releases on `:next` and never reach the app, which `app.yml` refuses. FamilyFi 2.2.0 is
  the first release it runs, and `repository.yaml`, which lists the app in Home Assistant, is added by
  that workflow with the first image it builds: never add it by hand.
  While the workflow can't open its PR (`RELEASE_PR_TOKEN` missing, a step only the operator can
  fix), the session carrying out the FamilyFi promotion opens the same change by hand (`config.yaml`
  version and the changelog, as the workflow writes them) for that promoted release only, after
  the workflow has built its image.
- **The integration has its own version** in `custom_components/familyfi/manifest.json`; raising it
  on `main` publishes a release. `const.py`'s `MIN_API_VERSION` names the oldest FamilyFi API it
  reads.
- Copy is plain and written for parents, and warm. When a line is about children (FamilyFi Me, asks
  for more time), say your child or a name; where it could be an adult (a group, a family member's
  card), say family member or your family. A bare "person" reads sterile and a bare "someone" cold.
  FamilyFi's `docs/voice.md` has the full word list.
- Public issues and comments never mention costs, prices or other private details.

## Checks

```sh
python3.14 -m venv .venv && .venv/bin/pip install -r tests/requirements.txt
.venv/bin/ruff check && .venv/bin/ruff format --check
.venv/bin/python -m pytest -c tests/pytest.ini tests
```

CI also runs hassfest, the Marketplace's checks and the app linter. Behaviour changes come with
tests.

## Before a pull request

Have a reviewer in a fresh context review the finished change against the plan or issue it was built
from, fix every blocking finding, and repeat until none are left. The agent that wrote a change never
reviews it.

## Boundaries

- Publishing a release, pushing to `main` and live Home Assistant or gateway changes need the
  operator's request.
- Never commit secrets, pairing codes, refresh tokens or unsanitized household data.
