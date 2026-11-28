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

## Before a change

- Make only the change the user requests. Ask before you change Vortex
  settings, profiles, or collections.
- Do not select **Install dependencies** or **Resume** for a collection
  unless the user asks. These actions can enable mods that the user disabled.
- Before you deploy or edit files, check the game process. If the game is
  running, ask the user to close it.

## Install or update a mod

Before an update, check if the mod is enabled or disabled in Vortex. Keep
that state unless the user asks to change it.

1. **Check the game version.** Find the game folder in Vortex game settings.
   For Steam games, you can also find the Steam library in
   `libraryfolders.vdf`. Read the game executable's file version.
2. **Select the file.** Open the Nexus Mods page in a browser. Check the
   compatibility tags, file descriptions, and virus-scan notices. Check
   which game versions, DLC, or other mods each variant needs. Use
   [Check the result](#check-the-result) to check for a required mod. If the
   page does not list the installed game version, search its **Posts** tab
   and Nexus Mods for an update or port.
3. **Get the file ID.** Open the **Files** tab. Use the browser's JavaScript
   tool to read `data-id` and `data-name` on the file blocks. If the user
   did not specify a file, prefer the newest main file of the compatible variant.
   If the named file has a newer release under a different name, tell the user.
4. **Get approval.** Give the user the mod, file name, version, and size.
   Ask before you install unless the user already approved that exact file.
   Ask again if the file differs from the request or lacks a tag for the
   installed game version. Ask again if Nexus Mods shows a warning such as
   **Some suspicious files**.
5. **Send the file to Vortex.** Start Vortex. If the update must stay
   disabled, do not use a method that enables it automatically. In that case,
   download the archive and use **Install From File** in Vortex. If Vortex
   prompts you to enable the mod, decline.

   For other installs or updates, use the Nexus Mods domain in this command
   if the account has Premium and automatic downloads are enabled:

   ```powershell
   Start-Process "nxm://<gameDomain>/mods/<modId>/files/<fileId>"
   ```

   Otherwise, use **Mod Manager Download** on the **Files** tab. Follow the
   Nexus Mods and Vortex prompts. If the mod must be enabled but Vortex does
   not enable or deploy it automatically, use the controls in Vortex.
6. **Check the result.** Do not report completion until you check the
   archive, the staging folder, and the deployed files.

## Enable, disable, or remove a mod

1. If the user names a profile, open **Profiles** in Vortex. Switch to that
   profile if necessary. Check that Vortex shows it as the active profile.
2. Open **Mods** in Vortex. Use the filter in the **Mod Name** column
   to find the mod.
3. Select **Enabled** or **Disabled** to change its state. If the user asks
   to remove the mod from one profile, select **Disabled** in that profile.
   **Remove** removes the staged copy for the game and affects all profiles.
   Explain this effect to the user. Use **Remove** only if the user approves
   removal from all profiles.
4. If Vortex does not deploy automatically, deploy the approved change.
5. Check the result.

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
| Disabled (including removal from one profile) | The staged copy still exists. No files from that copy are deployed in the active profile. |
| Removed from all profiles | The staged copy does not exist. No deployed files come from that copy. The archive can remain. |

A missing manifest or a script result of **not found** does not prove removal.
If you cannot check the actual locations or files, report deployment as unknown.

## Report the result

State the mod, file name, and version. Explain why you selected that file.
State what you checked and what remains unknown. Ask the user to start the
game if they want to check that the mod works in the game.
