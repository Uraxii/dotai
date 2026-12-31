import { PLUGIN_NAME } from './plugin-name.mjs';

const PROFILES = ['minimal', 'standard', 'strict'];
const SWITCH_PREFIX = PLUGIN_NAME.toUpperCase().replaceAll('-', '_');

export function isHookOn(hookId, hookProfiles, env) {
  const disabledIds = (env[`${SWITCH_PREFIX}_DISABLED_HOOKS`] ?? '').split(',').map((id) => id.trim().toLowerCase());
  if (disabledIds.includes(hookId)) return false;

  const requested = (env[`${SWITCH_PREFIX}_HOOK_PROFILE`] ?? '').trim().toLowerCase();
  return hookProfiles.includes(PROFILES.includes(requested) ? requested : 'standard');
}
