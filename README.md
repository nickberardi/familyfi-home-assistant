<p align="center">
  <img src="https://raw.githubusercontent.com/nickberardi/familyfi-home-assistant/main/custom_components/familyfi/brand/icon@2x.png" alt="" width="88">
</p>

<h1 align="center">FamilyFi for Home Assistant</h1>

<p align="center">
  <strong>Block, pause and answer asks for more time from Home Assistant.</strong>
</p>

<p align="center">
  <a href="https://getfamilyfi.com">getfamilyfi.com</a> ·
  <a href="https://demo.getfamilyfi.com">Try the FamilyFi demo</a> ·
  <a href="#get-started">Get started</a> ·
  <a href="https://github.com/nickberardi/familyfi">FamilyFi on GitHub</a>
</p>

[FamilyFi](https://getfamilyfi.com) lets you block and pause the internet on the UniFi network you already have. This brings it into [Home Assistant](https://www.home-assistant.io), so you can pause everyone at dinner with the same scene that dims the lights. If Home Assistant is the computer that's always on in your home, you can run FamilyFi inside it.

## What you can do

- **Block and unblock from anywhere in Home Assistant.** Each family member and each group of things gets a **Blocked** switch, which is on whenever FamilyFi shows them as Blocked. Turn it off to unblock them, as Unblock does in FamilyFi. Turn it on to block them again, as Block does. If their Block button rule, such as Streaming TV, was lifted, that rule goes back on. Otherwise their internet pauses.
- **Use FamilyFi in your automations.** FamilyFi's actions work in any automation, script or dashboard, so you can unblock the TV when the chores list is done.
- **Answer asks from your phone.** When your child asks for more time in FamilyFi Me, your phone shows the ask with **30 minutes**, **1 hour** and **Not now**, or **Unblock** and **Not now** when only one of their devices is blocked. Answer it anywhere and the notification clears itself.
- **See what's on and off.** Each group's status reads the way its card does in FamilyFi: Blocked, Unblocked or Online. Every rule, such as Bedtime or Homework, has its own switch. Each group also shows which of its rules block it right now, by name, apart from whether its internet is off.
- **See Checkup's problems in Repairs.** Anything Checkup finds shows up in Home Assistant's Repairs, and goes away once it's fixed.
- **Get FamilyFi updates in Home Assistant.** New FamilyFi releases appear in Home Assistant's Updates. With FamilyFi for Home Assistant, or once FamilyFi's updater is set up, you can install them from there.

## Two ways to use it

**Already running FamilyFi?** Add the integration, and Home Assistant connects to the FamilyFi you have. It works with FamilyFi 2.2.0 or later, on your home network.

**Starting fresh, with Home Assistant OS?** Install FamilyFi for Home Assistant and FamilyFi runs inside Home Assistant, with its own database. Home Assistant backs it up, keeps it updated, and connects the integration without a code to copy.

## Get started

### Add the integration

[![Open FamilyFi in the Home Assistant Marketplace](https://my.home-assistant.io/badges/marketplace_repository.svg)](https://my.home-assistant.io/redirect/marketplace_repository/?owner=nickberardi&repository=familyfi-home-assistant&category=integration)
[![Add the FamilyFi integration to Home Assistant](https://my.home-assistant.io/badges/config_flow_start.svg)](https://my.home-assistant.io/redirect/config_flow_start/?domain=familyfi)

1. **Download FamilyFi** from Home Assistant's Marketplace with the first button. On Home Assistant 2026.10, before the Marketplace was built in, install it from HACS.
2. **Restart Home Assistant.**
3. **Add the integration** with the second button, or under **Settings → Devices & services → Add integration → FamilyFi**.
4. **Paste a code.** In FamilyFi, sign in as yourself on your home network, open **Pair Device**, and choose **Connect Home Assistant** from the menu beside **Pair a device**. Copy the code it shows into Home Assistant.

You'll also find these steps in FamilyFi itself: on Pair Device, choose **Get it for Home Assistant**.

With FamilyFi for Home Assistant, skip step 4. Home Assistant shows **FamilyFi discovered** under **Settings → Devices & services**; choose **Add** and it connects as you.

### Run FamilyFi in Home Assistant

[![Add the FamilyFi for Home Assistant repository to Home Assistant](https://my.home-assistant.io/badges/supervisor_add_addon_repository.svg)](https://my.home-assistant.io/redirect/supervisor_add_addon_repository/?repository_url=https%3A%2F%2Fgithub.com%2Fnickberardi%2Ffamilyfi-home-assistant)

1. **Add this repository** with the button, or under **Settings → Apps → Install app → ⋮ → Repositories**.
2. **Install FamilyFi** and start it.
3. **Open its web UI.** Create your administrator and connect your UniFi gateway, as in FamilyFi's [setup](https://github.com/nickberardi/familyfi/blob/main/docs/setup.md).
4. **Add the integration** (above), and Home Assistant finds FamilyFi on its own within a few minutes.

FamilyFi for Home Assistant needs a UniFi gateway running UniFi Network, and Home Assistant OS on amd64 or aarch64. FamilyFi's website is on port 7001 and its remote access port is 7002. The FamilyFi app and FamilyFi Me reach it on home Wi-Fi on port 7003, at the address set under In-home access, as with any FamilyFi install. Keep 7003 at 7003 in Home Assistant's network settings: phones are given that port number.

## On your phone

Import a blueprint to send FamilyFi to your phone through the Home Assistant app:

| Blueprint | What it does |
| --- | --- |
| [FamilyFi asks on your phone](https://my.home-assistant.io/redirect/blueprint_import/?blueprint_url=https%3A%2F%2Fgithub.com%2Fnickberardi%2Ffamilyfi-home-assistant%2Fblob%2Fmain%2Fblueprints%2Fautomation%2Ffamilyfi%2Fask.yaml) | A request for more time, with **30 minutes**, **1 hour** and **Not now**, or **Unblock** and **Not now** for one device. It clears from your phone once the ask is answered anywhere. |
| [FamilyFi Checkup problems on your phone](https://my.home-assistant.io/redirect/blueprint_import/?blueprint_url=https%3A%2F%2Fgithub.com%2Fnickberardi%2Ffamilyfi-home-assistant%2Fblob%2Fmain%2Fblueprints%2Fautomation%2Ffamilyfi%2Fcheckup.yaml) | A new Checkup problem, opening Repairs. |
| [FamilyFi update on your phone](https://my.home-assistant.io/redirect/blueprint_import/?blueprint_url=https%3A%2F%2Fgithub.com%2Fnickberardi%2Ffamilyfi-home-assistant%2Fblob%2Fmain%2Fblueprints%2Fautomation%2Ffamilyfi%2Fupdate.yaml) | A new FamilyFi release, opening Updates. |

## How it works with FamilyFi

- Home Assistant talks to FamilyFi only on your home network, never through remote access. The phone blueprints send their notifications through your Home Assistant app.
- Home Assistant connects as the administrator who made its code, and shows up on FamilyFi's Pair Device page. It can block, unblock, answer asks and install updates. It can't change accounts, gateway settings, remote access or paired devices.
- Removing the integration disconnects it from FamilyFi. Revoking Home Assistant on Pair Device does the same, and Home Assistant asks for a new code.
- With FamilyFi for Home Assistant, Home Assistant's backups include FamilyFi. Home Assistant stops FamilyFi for the few seconds a backup takes, and your gateway keeps every rule in force meanwhile. A pause or allowance that ends during the backup ends when FamilyFi is back. If a restored backup ends Home Assistant's sign-in, FamilyFi offers a new code. Under **Settings → Devices & services**, open FamilyFi and choose **Submit** to connect it again.
- With FamilyFi for Home Assistant, Home Assistant installs each new FamilyFi release from **Settings → Updates**, and FamilyFi's own updater is off.

## What it adds

Each family member and group of things is a device in Home Assistant, under your FamilyFi:

| Entity | What it does |
| --- | --- |
| **Blocked** switch | On while the group's card in FamilyFi says Blocked, including while its Block button rule (say Streaming TV) blocks it. On blocks it as Block does in FamilyFi: it puts that rule back if it was lifted, or else pauses all internet. Off unblocks it, as Unblock does. |
| **Status** | Blocked, Unblocked or Online, as the group's card says. |
| **Internet blocked** | On while all of the group's internet is off: paused, or an internet rule such as Bedtime is on now. |
| **_Rule_ blocked**, one for each rule | On while that rule blocks the group now, named after the rule: **Streaming TV blocked**, **Social blocked**. One for each category, app or website rule the group has, with when it ends. |
| **Ask waiting** | On while your child's ask for more time waits for an answer, with who asked, for what and for how long, and the device when they asked about one. |
| **Ask** event | Fires once for each new ask, for automations. |

Your FamilyFi itself has a switch for each rule, **Run Checkup**, Checkup's notes, and FamilyFi's update when FamilyFi runs on its own computer.

**Actions** work on a group's Blocked switch:

| Action | |
| --- | --- |
| `familyfi.pause` | Pause the group's internet, for a time or until someone resumes it. |
| `familyfi.extend`, `familyfi.resume` | Make a pause longer, or end it now. |
| `familyfi.unblock` | Lift whatever blocks the group now, as its Unblock does, for a time or until someone changes it. |
| `familyfi.allow_rule` | Lift one rule for the group for a while. |
| `familyfi.answer_ask`, `familyfi.decline_ask` | Answer an ask as you would in FamilyFi. A yes does what the group's **Unblock** does now; when your child asked about one device, it unblocks that device alone. Give `ask_id` to answer only that ask, so an old notification never answers a newer one. |

## For contributors

[docs/architecture.md](docs/architecture.md) says how the integration and the app are built, what each keeps and what is easy to break.

| Path | |
| --- | --- |
| `custom_components/familyfi` | The integration. The Marketplace installs this folder; `hacs.json` names the repository. |
| `familyfi` | FamilyFi for Home Assistant, the Home Assistant app: `config.yaml`, and a `Dockerfile` that adds PostgreSQL 18 to a FamilyFi release image. |
| `repository.yaml` | Makes this repository an app repository. The `App` workflow adds it with the first image it builds. |
| `blueprints` | The phone blueprints. |
| `tests` | The integration's tests, with Home Assistant's own test harness. |

The integration uses only FamilyFi's public API, as a paired device of its own type, `home-assistant` with the scope `home-assistant:full`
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
the app's version, which the operator merges. Home Assistant offers the update then. It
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
