# Design

How FamilyFi is experienced inside Home Assistant, and how to design for it. FamilyFi's own [design.md](https://github.com/nickberardi/familyfi/blob/main/docs/design.md) is its design system; its [voice guide](https://github.com/nickberardi/familyfi/blob/main/docs/voice.md) holds the words. Nothing here draws a screen: Home Assistant draws every card, dialog and notification. What this repository designs is what Home Assistant is given to draw: the devices, the entities and their names, the actions, the setup steps and the words.

## Who uses it, and when

A parent who is an administrator and uses Home Assistant. Here FamilyFi is a switch on a dashboard, an action in an automation, a notification on their phone and a problem in Repairs. They come here in one of two ways, and both end at the same integration:

| Starting point | What they do | What they see when it worked |
| --- | --- | --- |
| FamilyFi already runs at home | Download the integration, add it, and paste a code from **Connect Home Assistant** on FamilyFi's Pair Device | The FamilyFi server and one device for each group |
| Home Assistant OS is the computer that stays on | Install FamilyFi for Home Assistant, set FamilyFi up in its web UI, download the integration, then choose **Add** on **FamilyFi discovered** | The same, with no code to copy |

## What Home Assistant is given

| In Home Assistant | What it is | Built in |
| --- | --- | --- |
| A device for the FamilyFi server | Its version, a link to its web app, a switch for each rule but Quarantine, Checkup notes, **Run Checkup**, and FamilyFi's update when FamilyFi runs on its own computer | `entity.py`, `switch.py`, `sensor.py`, `button.py`, `update.py` |
| A device for each group, modelled **Person** or **Things** | The **Blocked** switch, **Status**, **Ask waiting**, **Internet blocked**, one **_Rule_ blocked** for each category, app or website rule that covers it, and the **Ask** event | `switch.py`, `sensor.py`, `binary_sensor.py`, `event.py` |
| Actions | Pause, More time, Resume, Unblock, Allow a rule, Say yes to an ask, Say not now | `actions.py`, `services.yaml` |
| Repairs | Each open problem Checkup finds, which goes away on its own once FamilyFi no longer finds it, **Update FamilyFi** when the server is too old, and **Update the FamilyFi integration** when the server is newer than the integration knows | `coordinator.py`, `translations/en.json` |
| Phone notifications | Blueprints for an ask (30 minutes, 1 hour, Not now; Unblock and Not now when it is about one device, since a yes ends that device's block), a new Checkup problem and a new release | `blueprints/automation/familyfi` |
| The app | FamilyFi itself, run and updated by Home Assistant | `familyfi/` |

## Design rules

- **Home Assistant shows what FamilyFi shows.** A group's badge, its status line and whether its Blocked switch is on come from the server's group card status, never from a rule worked out here (`display.py`). Blocked means what the card's badge means: the group is in the state its Block button puts it in.
- **A switch does what the card's button does.** Turning Blocked off unblocks the group as Unblock does, and turning it on blocks it again the way the server says to.
- **Home Assistant draws it.** Everything is an entity, a device, an action, a Repair, an update or a config flow step, as Home Assistant provides them. There is no custom card or panel.
- **Names follow FamilyFi's screens.** An entity or action carries the word the parent already knows from FamilyFi (Blocked, More time, Resume, Unblock, Checkup), a rule goes by the name the parent gave it or FamilyFi's own name for a built-in rule, and a group's device by the group's name.
- **A setup step says where to go.** A step that asks for a code names the page and button in FamilyFi that makes it, and an error about the code says what was wrong with it.
- **Copy is plain, warm and written for parents.** Say your child or a name where a line is about children, and family member or your family where it could be an adult ([AGENTS.md](../AGENTS.md#rules)).
- **Polling stays light.** The integration reads every 30 seconds and right after an action ([AGENTS.md](../AGENTS.md#rules)).

## Checking a design

- Anything a family sees (entity names, translations, blueprints, the app's text) is shown to the operator as mocks before it is built ([AGENTS.md](../AGENTS.md#operator-rules)).
- A new entity, action or step follows the word list in FamilyFi's voice guide.
- A state or label FamilyFi does not send yet is a familyfi change first, never a rule computed here.
