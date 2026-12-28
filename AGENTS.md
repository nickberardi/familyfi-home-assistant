# FamilyFi for Home Assistant: agent notes

Instructions for coding agents (Codex, Claude Code) working in this repository; `CLAUDE.md` imports
this file. The [README](README.md) is for households and says what each folder is.

This repository holds the FamilyFi Home Assistant integration, FamilyFi for Home Assistant (the
Home Assistant app that runs FamilyFi) and the phone blueprints. FamilyFi itself, its API and the server side of the
app (pairing Home Assistant automatically, turning FamilyFi's own updater off) live in
[familyfi](https://github.com/nickberardi/familyfi). Read its `AGENTS.md`, `docs/api.md` and
`openapi/familyfi.v1.yaml` before changing what the integration calls.

## Operator rules

The operator owns FamilyFi. familyfi's
[agent rules](https://github.com/nickberardi/familyfi/blob/main/docs/agent-rules.md) hold how the
operator wants work done in every FamilyFi repository, with the reasons. The one that can do the most
damage here comes first; the Rules below hold the rest, including which releases the app runs.

- **You never merge, and you never turn on auto-merge.** The operator reviews and merges every pull
  request. Bring yours to ready (required checks green, nothing blocking from the reviewer, every
  review thread answered and resolved, no conflicts), then tell the operator. Never push to `main`;
  `scripts/agent-guard.py` blocks all three for Claude and Codex. The `App` workflow's version
  pull request waits for the operator too; Home Assistant offers a promoted release once it merges.
- **You never change a rule to get past it.** When a rule, a check or a refusal blocks you, stop and
  tell the operator. Their answer covers that one time: it never becomes an edit to a rule, skill,
  script or check, or an option for next time. A rule or check is loosened only when the operator
  asks for that change itself, in a pull request that does nothing else. CI's `locked-files` check
  fails a pull request that touches these files until the operator adds the `rules_approved` label;
  you never add it (familyfi's [agent
  rules](https://github.com/nickberardi/familyfi/blob/main/docs/agent-rules.md#changing-the-rules)).
- **Mocks before building anything a family sees** (entity names, translations, blueprints, the
  app's text). Build after the operator says yes. [docs/design.md](docs/design.md) says what a parent
  meets in Home Assistant and the rules its names and words follow.

## Rules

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
  by the `App` workflow's PR (or by hand as below while it can't open one); never raise it past FamilyFi's `latest`. Only even minors are full releases (2.2, 2.4); odd
  minors (2.3.x) are pre-releases on `:next` and never reach the app, which `app.yml` refuses. FamilyFi 2.2.0 is
  the first release it runs. `repository.yaml`, which lists the app in Home Assistant, is written by
  that workflow: never add or edit it by hand.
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
node --test tests/locked-files.test.mjs # the locked-files check
```

CI also runs hassfest, the Marketplace's checks and the app linter. Behaviour changes come with
tests.

## Before a pull request

Run the checks the [validate-change skill](.agents/skills/validate-change/SKILL.md) selects. Then
spawn the `reviewer` subagent (`.claude/agents/reviewer.md` for Claude, `.codex/agents/reviewer.toml`
for Codex; `tests/test_agents.py` keeps the two identical) with the plan or issue the change was
built from. Check each blocking finding against the code: fix the ones that hold, answer a wrong one
with the evidence, then have a fresh reviewer check the fixes, given the findings and the commit the first
one reviewed. After two rounds, bring what is left to the operator. The agent that wrote a change never reviews it.

## Code Review Rules

Codex's GitHub review reads these; the `reviewer` subagent checks the same. Ruff and hassfest are
CI's job.

- A FamilyFi route or field added for Home Assistant here, or a read of anything but FamilyFi's
  public API.
- A badge, status line or Blocked rule computed here instead of read from the group card status.
- Polling faster than every 30 seconds, or the installer read outside the times the Rules allow.
- `config.yaml`'s version raised by hand outside the hand-opened version PR the Rules allow while
  `RELEASE_PR_TOKEN` is missing, or `repository.yaml` added or edited by hand.
- A behaviour change with no test, or a test skipped or weakened to pass.
- A rule, skill, check or release script loosened, or given an option that lets a later agent skip
  it, without the operator having asked for that change itself, or in a pull request that does
  anything else.

## Boundaries

- Publishing a release and live Home Assistant or gateway changes need the operator's request.
- Never commit secrets, pairing codes, refresh tokens or unsanitized household data.
