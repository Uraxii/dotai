import { gitCall, shellCommands } from '../shell-commands.mjs';

export const profiles = ['minimal', 'standard', 'strict'];

const COMMANDS_WITH_HOOKS = ['commit', 'push', 'merge', 'cherry-pick', 'rebase', 'am'];
// The letters before `n` are the options of `git commit` that take no value, as in `-an`.
const SHORT_NO_VERIFY = /^-[aeiopqsvz]*n/;

function skipsHooks(words) {
  const git = gitCall(words);
  if (!git || !COMMANDS_WITH_HOOKS.includes(git.subcommand)) return false;
  return git.args.includes('--no-verify')
    || (git.subcommand === 'commit' && git.args.some((arg) => SHORT_NO_VERIFY.test(arg)))
    || git.globalOptions.some((option) => /^core\.hookspath=/i.test(option));
}

export function run({ tool }) {
  const command = shellCommands(tool.command).find(skipsHooks);
  if (!command) return null;
  return { deny: `Blocked: "git ${gitCall(command).subcommand}" must run the Git hooks. Remove the option that skips them, and correct the problem that a hook reports.` };
}
