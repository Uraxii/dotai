---
shape: playbook
---

# Install or update a mod

Use for "install this mod" or "update this mod." To change its state without
changing the file version, see [Change a mod's state](change-mod-state.md).

The result is the approved file installed in Vortex in the intended state.
A download alone does not count.

1. **Check the game version.** Find the game folder in Vortex game settings.
   For Steam games, you can also find the Steam library in `libraryfolders.vdf`.
   Read the game executable's file version. Expect one installed version.
2. **Select the file.** Open the Nexus Mods page in a browser. Check the
   compatibility tags, file descriptions, and virus-scan notices. Check which
   game versions, DLC, or other mods each variant needs. Use
   [Check the result](../SKILL.md#check-the-result) to check for a required mod.
   If the page omits the installed game version, search its **Posts** tab
   and Nexus Mods for an update or port. If the user did not specify a file,
   prefer the newest main file of the compatible variant. If the named file
   has a newer release under a different name, tell the user. Expect a file
   name, version, size, and a list of any unresolved compatibility questions.
3. **Get approval.** Give the user the mod, file name, version, and size.
   Ask before you install unless the user already approved that exact file.
   Ask again if the file differs from the request or lacks a tag for the
   installed game version. Ask again if Nexus Mods shows a warning such as
   **Some suspicious files**. Stop if you do not have the necessary approval.
4. **Set the expected state.** Start Vortex. If a different game is active,
   check that neither game is running before you switch. Check that Vortex
   shows the requested game as active before you check the profile.
   If the user names a profile,
   open **Profiles**. Before you switch, run the
   [checks before a change](../SKILL.md#before-a-change). Switch if necessary.
   Check that the named profile is active before you continue.
   Before an update, check the mod's state in Vortex. Keep that state unless
   the user asks to change it. For a new install, expect the mod to be enabled
   unless the user asks to leave it disabled.
5. **Install the file.** Run the [checks before a change](../SKILL.md#before-a-change).
   Use the first method that applies:

   - **The mod must stay disabled.** Download the archive and use **Install
     From File**. Do not use a method that enables it automatically. If
     Vortex prompts you to enable the mod, decline.
   - **Premium with automatic downloads.** Find the file ID on the **Files**
     tab. Use the browser's JavaScript tool to read `data-id` and `data-name`
     on the file blocks. If you cannot get the ID, use **Mod Manager Download**.
     For an `nxm://` link, use the Nexus Mods domain:

     ```powershell
     Start-Process "nxm://<gameDomain>/mods/<modId>/files/<fileId>"
     ```

   - **Otherwise.** Use **Mod Manager Download** on the **Files** tab.
     Follow the Nexus Mods and Vortex prompts.

   Expect the approved file in **Mods**. If Vortex does not enable or deploy
   a mod that must be enabled, use the Vortex controls. If Vortex reports an
   error, stop and report the current state.
6. **Check the result.** Use [Check the result](../SKILL.md#check-the-result)
   to check the archive, the staging folder, and deployment.

Done when the evidence matches the installed or updated state in the table.

**Reply:** mod, file name, version, selection reason, evidence, and any unknowns.
