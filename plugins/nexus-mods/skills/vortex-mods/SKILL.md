---
name: vortex-mods
description: >-
  Installs, updates, enables, disables, and removes mods with Vortex on Windows.
  Checks downloads, staging, and deployment. Use when the user asks to manage
  or check Nexus Mods files in Vortex.
compatibility: Needs Windows, Vortex, PowerShell, and browser access. Vortex controls need desktop access.
metadata:
  version: 1.0.0
---

# Vortex mods

## Choose the procedure

- Read [Install or update a mod](references/install-or-update.md) when the
  user asks to add a mod or change its version.
- Read [Change a mod's state](references/change-mod-state.md) when the user
  asks to enable, disable, or remove an installed mod.
- To check if a mod is enabled or disabled, read its status in Vortex
  **Mods** for the named profile. Use the active profile if the user does
  not name one. Do not switch profiles during a read-only check. If Vortex
  cannot show the named profile's status without a switch, report that status
  as unknown. Explain that a switch can deploy files. Before any switch, the
  game must be closed and the user must approve.
  Report [deployment](#check-the-result) separately. Do not deploy during a
  read-only check.
- For other read-only requests, go to [Check the result](#check-the-result).
- If the requested change is unclear, ask which state or version the user wants.

## Before a change

- Make only the change the user requests. Ask before you change Vortex
  settings, profiles, or collections.
- Do not select **Install dependencies** or **Resume** for a collection
  unless the user asks. These actions can enable mods that the user disabled.
- Before a change, check the game process. If the game is running, stop and
  ask the user to close it. Vortex can deploy files when you change a profile
  or mod state.

## Use the Vortex window

- If your harness has a computer-use skill, load it. Request access to
  Vortex only. These steps do not need access to File Explorer.
- If the screenshot does not show Vortex, check the other monitor.
- If the desktop shell blocks clicks, run
  [focus-window.ps1](scripts/focus-window.ps1) with
  `-ProcessName Vortex -TitleLike '*Vortex*'`. If Windows refuses focus,
  use the harness control that opens or activates Vortex.
- Read notices in the notification bell. Report conflicts or incomplete
  collections. Do not change them without the user's approval.

## Check the result

Run [get-vortex-mod-state.ps1](scripts/get-vortex-mod-state.ps1) with the
Vortex game ID and a name pattern. Use the game folder name in the Vortex
staging path as the ID. This ID can differ from the Nexus Mods domain.
For Skyrim Special Edition, use `-Game skyrimse -Name '*<mod name>*'`.
The Nexus Mods domain for that game is `skyrimspecialedition`.

The script looks in the default Vortex downloads and staging folders.
It reports archives, staged copies, and staging-name matches in deployment
manifests in the staging folder. A text match alone does not prove deployment.
Check the actual file entries and the files in the game folder. If Vortex uses
other folders, check their paths in Vortex settings. Check manifests in the
game folder or mod type folders if the staging folder does not contain them.

| Requested state | Evidence |
|---|---|
| Installed or updated | The correct archive and staged copy exist. If enabled, the manifest and game folder contain files from that copy. If disabled, no deployed files come from that copy. |
| Enabled | The staged copy exists. The manifest and game folder contain files from that copy. |
| Disabled (including removal from one profile) | The staged copy still exists. No deployed files in the active profile come from that copy. |
| Removed from all profiles | The staged copy does not exist. No deployed files come from that copy. The archive can remain. |

For an update, also check that the old copy no longer supplies any deployed
files. If the update replaced the copy in place, check the deployed files
against the new version.

A missing manifest or a script result of **not found** does not prove removal.
If you cannot check the actual locations or files, report deployment as unknown.

For a read-only request, report the mod state, the evidence, and what remains
unknown. Only an in-game check can show that the mod works in the game.
