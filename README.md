# FamilyFi for Home Assistant

[FamilyFi](https://getfamilyfi.com) works with [Home Assistant](https://www.home-assistant.io) in two
ways, both from this repository:

- **The FamilyFi integration** puts each person and group of things in Home Assistant, with a
  Blocked switch, their status, people's asks for more time, the rules, Checkup's problems in
  Repairs and FamilyFi's updates. It works with any FamilyFi 2.2.0 or later on the home network.
- **The FamilyFi app** runs FamilyFi itself inside Home Assistant, with its own database, for a
  household whose Home Assistant runs Home Assistant OS. Home Assistant backs it up and updates it,
  and it connects the integration with one click.

## Run FamilyFi in Home Assistant

[![Add the FamilyFi repository to Home Assistant](https://my.home-assistant.io/badges/supervisor_add_addon_repository.svg)](https://my.home-assistant.io/redirect/supervisor_add_addon_repository/?repository_url=https%3A%2F%2Fgithub.com%2Fnickberardi%2Ffamilyfi-home-assistant)

The app arrives with FamilyFi 2.2.0, the first release it runs; until then Home Assistant finds no
app in this repository.

1. Add this repository under **Settings → Apps → Install app → ⋮ → Repositories**, or with the
   button above.
2. Install **FamilyFi** and start it. Open its web UI, create your administrator and connect your
   UniFi gateway, as in FamilyFi's [setup](https://github.com/nickberardi/familyfi/blob/main/docs/setup.md).
3. Within a few minutes Home Assistant shows **FamilyFi discovered** under **Settings → Devices &
   services**. Choose **Add**: the integration connects as your administrator, with no code to copy.
   It needs the integration installed first (below).

The app publishes FamilyFi's web app on port 7001 and remote access on 7002, as the Docker install
does. Phones on the home network pair with it as they would with any FamilyFi.

**Updates.** Home Assistant offers each FamilyFi release once it is promoted to `latest`, and
installs it from **Settings → Updates**. FamilyFi's own installer (Watchtower) is not part of the
app, and Checkup leaves newer releases to Home Assistant.

If Home Assistant's sign-in ends (a restored Home Assistant backup brings back a used sign-in), the
app announces a new code within five minutes. Home Assistant asks to connect FamilyFi again under
**Settings → Devices & services**, and one click takes that code.

**Backups.** Home Assistant's backups include the app. Home Assistant stops FamilyFi for the few
seconds a backup takes, so its database is copied whole; the gateway keeps every rule in force
meanwhile. Restoring a backup brings the household back as it was then.

## Install the integration

[![Open FamilyFi in the Home Assistant Marketplace](https://my.home-assistant.io/badges/marketplace_repository.svg)](https://my.home-assistant.io/redirect/marketplace_repository/?owner=nickberardi&repository=familyfi-home-assistant&category=integration)

Install **FamilyFi** from the Marketplace (built into Home Assistant from 2026.11; HACS on 2026.10),
with the button above, and restart Home Assistant.

With the FamilyFi app, Home Assistant then finds FamilyFi on its own. For FamilyFi on its own
computer, add the integration under **Settings → Devices & services → Add integration → FamilyFi**:

1. In FamilyFi, sign in as yourself (not the recovery admin) on the home network, open **Pair
   Device**, choose **Connect an agent**, then **Home Assistant**, and **Show code**.
2. **Open Home Assistant** adds FamilyFi there; paste the pairing code into it.

Home Assistant connects as an agent acting for you. It works on the home network only: FamilyFi
refuses agents over remote access. Removing the integration disconnects it from FamilyFi, and
removing Home Assistant on Pair Device ends its sign-in, after which Home Assistant asks for a new
code.

## What it adds

Each person and group of things is a device, under the FamilyFi server's device:

| Entity | What it does |
| --- | --- |
| **Blocked** switch | On pauses all internet for the group, as the card's Block button does. Off unblocks it, as Unblock does. |
| **Status** | Blocked, Unblocked or Online, as the group's card says. |
| **Ask waiting** | On while the person's ask for more time waits for an answer, with who asked, for what and for how long. |
| **Ask** event | Fires once for each new ask, for automations. |

The server's device has a switch for each rule (on and off for every group it covers), **Run
Checkup**, Checkup's notes, and FamilyFi's update when FamilyFi runs on its own computer.

**Actions**, each on a group's Blocked switch: `familyfi.pause` and `familyfi.unblock` (for a time
or until someone changes it), `familyfi.extend` and `familyfi.resume` a pause,
`familyfi.allow_rule` lifts one rule for the group, and `familyfi.answer_ask` and
`familyfi.decline_ask` answer a person's ask as you would in the FamilyFi app: a yes sends what the
group card's **Unblock** sends now. Give them `ask_id` to answer only that ask, as the phone
blueprint does, so an old notification never answers a newer one.

The **Status** sensor and the **Blocked** switch show the card as FamilyFi draws it, which needs
FamilyFi 2.2.0 or later; with an older FamilyFi, Repairs asks you to update it.

**Repairs.** Each problem Checkup finds is a repair in **Settings → Repairs**, with a link to Checkup.
It goes away when Checkup no longer finds it; dismiss or fix it in FamilyFi.

## On your phone

These blueprints send FamilyFi to your phone through the Home Assistant app:

| Blueprint | |
| --- | --- |
| [Asks on your phone](https://my.home-assistant.io/redirect/blueprint_import/?blueprint_url=https%3A%2F%2Fgithub.com%2Fnickberardi%2Ffamilyfi-home-assistant%2Fblob%2Fmain%2Fblueprints%2Fautomation%2Ffamilyfi%2Fask.yaml) | A person's ask, with **30 minutes**, **1 hour** and **Not now**. It leaves your phone once the ask is answered anywhere. |
| [Checkup problems on your phone](https://my.home-assistant.io/redirect/blueprint_import/?blueprint_url=https%3A%2F%2Fgithub.com%2Fnickberardi%2Ffamilyfi-home-assistant%2Fblob%2Fmain%2Fblueprints%2Fautomation%2Ffamilyfi%2Fcheckup.yaml) | A new Checkup problem, opening Repairs. |
| [Update on your phone](https://my.home-assistant.io/redirect/blueprint_import/?blueprint_url=https%3A%2F%2Fgithub.com%2Fnickberardi%2Ffamilyfi-home-assistant%2Fblob%2Fmain%2Fblueprints%2Fautomation%2Ffamilyfi%2Fupdate.yaml) | A newer FamilyFi, opening Updates. |

## For contributors

| Path | |
| --- | --- |
| `custom_components/familyfi` | The integration. The Marketplace installs this folder; `hacs.json` names the repository. |
| `familyfi` | The app: `config.yaml`, and a `Dockerfile` that adds PostgreSQL 18 to a FamilyFi release image. |
| `repository.yaml` | Makes this repository an app repository. The `App` workflow adds it with the first image it builds. |
| `blueprints` | The phone blueprints. |
| `tests` | The integration's tests, with Home Assistant's own test harness. |

The integration uses only FamilyFi's public API, as an `agent:full` paired device
([API](https://github.com/nickberardi/familyfi/blob/main/docs/api.md)). It shows each group as the
server's card status says, so it carries no copy of FamilyFi's
[group states](https://github.com/nickberardi/familyfi/blob/main/docs/group-states.md). Inside the
app, FamilyFi itself announces Home Assistant's pairing code; that code lives in FamilyFi.

Run its checks with Python 3.14:

```sh
python3.14 -m venv .venv && .venv/bin/pip install -r tests/requirements.txt
.venv/bin/ruff check && .venv/bin/ruff format --check
.venv/bin/python -m pytest -c tests/pytest.ini tests
```

CI (`Check`) runs them, with Home Assistant's own checks (hassfest), the Marketplace's and the app
linter.

**Versions.** The app's version is the FamilyFi release it runs. When FamilyFi's Promote workflow
moves `latest`, it sends this repository the release's tag and image digest; the `App` workflow
builds `ghcr.io/nickberardi/familyfi-home-assistant:<version>` from that image and opens a PR raising
the app's version, which merges itself once checks pass. Home Assistant offers the update then. It
refuses a release older than FamilyFi 2.2.0, and rebuilding an older release pushes its image without
moving the app back.

That chain needs a `RELEASE_PR_TOKEN` secret in both repositories: one fine-grained token with
contents and pull requests: write on familyfi and on this repository (familyfi sends the release
with it; here it opens the version PR, whose checks a workflow's own token would not start). The
image package on GitHub must be public, or Home Assistant can't pull it.

The integration has its own version, in its `manifest.json`. Raising it on `main` publishes a
release with that tag (`Release`), which the Marketplace installs.

## License

[Business Source License 1.1](LICENSE), as FamilyFi.
