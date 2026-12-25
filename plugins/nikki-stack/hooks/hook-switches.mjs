const PROFILES = ['minimal', 'standard', 'strict', 'test'];

export function isHookOn(hookId, hookProfiles, env) {
  const disabledIds = (env.NIKKI_STACK_DISABLED_HOOKS ?? '').split(',').map((id) => id.trim().toLowerCase());
  if (disabledIds.includes(hookId)) return false;

  const requested = (env.NIKKI_STACK_HOOK_PROFILE ?? '').trim().toLowerCase();
  return hookProfiles.includes(PROFILES.includes(requested) ? requested : 'standard');
}
