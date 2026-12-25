const MARKER = 'nikki-stack-test-deny-marker';

export const profiles = ['test'];

export function run({ tool }) {
  if (tool?.kind !== 'shell' || !tool.command.includes(MARKER)) return null;
  return { deny: `nikki-stack test hook: the command contains ${MARKER}.` };
}
