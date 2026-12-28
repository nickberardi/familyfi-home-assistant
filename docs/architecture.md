# Architecture

How this repository is built: its parts, what each keeps, and what is easy to break. [AGENTS.md](../AGENTS.md) holds the rules, the [README](../README.md) is for households, and familyfi's [architecture](https://github.com/nickberardi/familyfi/blob/main/docs/architecture.md) covers the server.

## What it is

Three things for Home Assistant, released apart:

| Part | Folder | What it is | Its version |
| --- | --- | --- | --- |
| The integration | `custom_components/familyfi` | Python that shows a FamilyFi household in Home Assistant and sends its actions. It is one more client of FamilyFi's public API. | Its own, in `manifest.json`; raising it on `main` publishes a release (`release.yml`) |
| The app | `familyfi` | A container that runs FamilyFi itself inside Home Assistant: a FamilyFi release image with PostgreSQL added. It holds no FamilyFi code. | The FamilyFi release it runs, set by the `App` workflow's pull request |
| The blueprints | `blueprints/automation/familyfi` | Three automations for a phone: an ask, a Checkup problem, an update | None |

The integration pairs with a FamilyFi server from 2.2.0 on (`MIN_API_VERSION` in `const.py`), reached on the home network: FamilyFi refuses to pair Home Assistant through remote access. The app is one way to run that server.

```mermaid
flowchart LR
  subgraph HA[Home Assistant]
    Flow[config_flow.py] -->|"claims a pairing code"| Client[api.py FamilyFiClient]
    Coordinator[coordinator.py] -->|"reads every 30 seconds"| Client
    Entities[Entities] -->|read| Coordinator
    Actions[actions.py] -->|"a write, then a refresh"| Client
    Coordinator --> Repairs[Repairs]
  end
  Client -->|"/api/v1, bearer and refresh token"| Server[(FamilyFi server)]
  App[The app: FamilyFi and PostgreSQL in one container] -.->|"announces itself with a pairing code, through the Supervisor"| Flow
  App -.->|is a| Server
```

## Repository structure

| Path | Contents |
| --- | --- |
| `custom_components/familyfi/__init__.py` | Sets an entry up: the client, the coordinator, the server's device, then each platform. Removing the entry unpairs from FamilyFi. |
| `…/config_flow.py` | Pairing: a pasted code, the app's discovery, sign-in again, and a changed address |
| `…/api.py` | The HTTP client: the token pair, renewal, and `If-None-Match` reads |
| `…/coordinator.py` | One read of the household (`FamilyFiData`), and Checkup's problems as Repairs |
| `…/display.py` | Reads a group's card status as FamilyFi sent it: badge, line, the Blocked switch, what Block and Unblock send |
| `…/entity.py` | The two base entities: one on the server's device, one on a group's device |
| `…/switch.py`, `binary_sensor.py`, `sensor.py`, `event.py`, `button.py`, `update.py` | The entities |
| `…/actions.py` | The actions registered on a group's Blocked switch, and `write`, which every entity's and action's write goes through |
| `…/diagnostics.py`, `translations/`, `icons.json`, `services.yaml` | Diagnostics, words and icons |
| `familyfi/config.yaml` | The app as Home Assistant reads it: version, ports, backup mode |
| `familyfi/Dockerfile`, `familyfi/run.sh` | The image, and its start: PostgreSQL, then FamilyFi's own entrypoint, then PostgreSQL stopped after FamilyFi |
| `repository.yaml` | Lists the app in Home Assistant. Written by the `App` workflow. |
| `.github/workflows` | `ci.yml` (Check), `app.yml` (the app's image and version pull request), `release.yml` (the integration's release), `locked-files.yml` (holds changes to the agent rules and checks for the operator), `dependabot-auto-merge.yml` |
| `tests` | pytest with Home Assistant's test harness |

## Data model

The integration defines no schema. It reads FamilyFi's and maps it onto Home Assistant's.

One read (`FamilyFiData` in `coordinator.py`) holds: `groups` (each with its card `status`), `rules`, `household`, `checkup`, `health` and, while an update is offered, `installer`.

| In FamilyFi | In Home Assistant |
| --- | --- |
| The server | One device (`server_device`), with a Check now button, a Checkup notes sensor and, unless the entry was set up from the app, an update entity (the app has Home Assistant's own update) |
| A rule | A switch on the server's device (`RuleSwitch`) |
| A group | One device, reached through the server's device |
| A group's card | On the group's device: the Blocked switch, a status sensor, an ask-waiting sensor and an ask event; where FamilyFi sends them, an internet-blocked sensor and one sensor per category, app or website rule covering the group |
| An open Checkup problem | A repair |

Every unique id starts with the household's `instanceId`, so two households never share an entity, and a group's entities carry its group id. A group deleted in FamilyFi takes its device with it.

## State

| What | Where | Rule |
| --- | --- | --- |
| The household as last read | The coordinator, in memory | Read every 30 seconds (`SCAN_INTERVAL`) and right after each write. Entities never read FamilyFi themselves. |
| The bearer and refresh token | A private Home Assistant `Store` named by the household's `instanceId` (`FamilyFiClient`) | Not in the config entry. A renewal is saved before the new bearer is used, and one renewal runs at a time. |
| The address, device id, `instanceId` and whether it was set up from the app (`from_app`) | The config entry's data | |
| Each read's last tagged answer, and the language it was asked for in | `FamilyFiClient._kept`, in memory | Sent back as `If-None-Match` while Home Assistant's language is still that one; a `304` returns the kept answer. |
| Health and the installer | The coordinator, kept between refreshes | Health is read at the first refresh, every half hour, on the first refresh after a failed one and at every refresh while an install runs. The installer is read only while an update is offered, on its own half-hour clock, and at every refresh while an install runs. |
| The app's database, settings and keys | `/data` in the app's container | Home Assistant backs it up with the app stopped (`backup: cold`). |

An entity's or an action's write goes through `write` in `actions.py`: the call, then a refresh, so every entity shows what FamilyFi now says. Nothing is optimistic. Pairing, renewal and unpairing call the client directly. A sign-in that has ended starts Home Assistant's sign-in-again flow.

## Gotchas

Things that look wrong, or look safe to change, and are not.

- **`display.py` reads; it does not decide.** Whether a group is Blocked, its badge and its line come from the server's card status, with one fallback for a FamilyFi too old to send it. A rule worked out here is a copy of FamilyFi's display logic, which [AGENTS.md](../AGENTS.md) forbids.
- **A kept answer is the same object on a `304`.** Never change a response in place: the next unchanged read would hand the change back (`FamilyFiClient._kept`).
- **The coordinator is built with `always_update=False`,** so a refresh that read nothing new leaves the entities alone. `read_at` is left out of the comparison for that reason.
- **The refresh token changes on every renewal, and FamilyFi ends the sign-in if a spent one is used again after its replacement has been used.** That is why the new pair is saved first and renewals take a lock (`_bearer`).
- **The installer read is the one read that leaves FamilyFi's database** (it may ask the updater and GitHub), so it has its own half-hour clock and is skipped while no update is offered.
- **An older FamilyFi sends no card status.** The code falls back and raises a repair below `MIN_API_VERSION`; it does not fail. Keep the fallback when adding a field.
- **FamilyFi 2.x and 3.0 take different paths, and a 2.x server ignores a `ruleId` it doesn't know,** so a rule's unblock sent to one would unblock the whole group. Every write that differs asks `async_simpler_api` first, which reads the server's version at that moment. Keep both until no supported FamilyFi is on 2.x.
- **Quarantine has no switch** (`NOT_SWITCHABLE` in `switch.py`).
- **`repository.yaml` is written by the `App` workflow, never by hand, and the app's `version` is raised by that workflow's pull request** ([AGENTS.md](../AGENTS.md) names the one case it is opened by hand). The workflow refuses an odd minor and anything before 2.2.0.
- **The app serves port 7003 on the host as 7003.** Phones are given that number, so it cannot be remapped (`familyfi/config.yaml`).
- **`run.sh` writes its ready marker only after the database is created.** A first start interrupted before then begins again from nothing; removing the marker on an existing install would erase the database.
- **The integration and the app are separate.** Changing one never requires releasing the other, and the app's image contains no code from `custom_components`.
- **The paths the integration sends are spread over eight files:** `switch.py`, `coordinator.py`, `api.py`, `display.py`, `button.py`, `update.py`, `__init__.py` and `config_flow.py`. Search all of `custom_components/familyfi` for `/api/v1` before changing a route, and check it against familyfi's `openapi/familyfi.v1.yaml` on `main`.
