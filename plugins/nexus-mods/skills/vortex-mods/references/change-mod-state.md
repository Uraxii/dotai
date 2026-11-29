---
shape: playbook
---

# Change a mod's state

Use for "enable this mod," "disable this mod," or "remove this mod."
To change the file version, see [Install or update a mod](install-or-update.md).

The result is the requested mod state in Vortex and the game files.
A selection in Vortex alone does not count.

1. **Check the game and profile.** Run the
   [checks before a change](../SKILL.md#before-a-change). If Vortex manages
   a different game, check that neither game is running before you switch.
   Check that the requested game is active in Vortex.
   If the user names a profile, open **Profiles** in Vortex. Switch to that
   profile if necessary. Expect the named profile to be active.
2. **Find the mod.** Open **Mods** in Vortex. Use the filter in the **Mod Name**
   column. Expect one row for the requested mod.
3. **Change the state.** Select **Enabled** or **Disabled** as requested.
   For removal from one profile, select **Disabled** in that profile.
   **Remove** removes the staged copy for the game and affects all profiles.
   Explain this effect. Pause before you select **Remove** unless the user
   approved removal from all profiles. Expect the approved state in **Mods**.
4. **Deploy the change.** If Vortex does not deploy automatically, check
   for other pending changes first. A manual deploy applies all pending
   changes for the game. If there are other changes, tell the user which
   ones and get approval before you deploy. Expect no deployment error.
   If Vortex reports an error, stop and report the current state.
5. **Check the result.** Use [Check the result](../SKILL.md#check-the-result)
   to check the staged copy and deployment.

Done when the evidence matches the requested state in the table.

**Reply:** mod, scope of the change, evidence, and any unknowns.
