import { resolve } from 'node:path';
import { fileChangesInPatch } from './patch-file-changes.mjs';

const NATIVE_EVENT_NAMES = {
  'session-start': 'SessionStart',
  prompt: 'UserPromptSubmit',
  'pre-tool': 'PreToolUse',
  'post-tool': 'PostToolUse',
  'post-tool-failure': 'PostToolUseFailure',
};

function requiredString(value, field) {
  if (typeof value !== 'string') throw new Error(`the hook input has no ${field}`);
  return value;
}

const shell = (args) => ({ kind: 'shell', command: requiredString(args.command, 'command') });
const read = (path) => ({ kind: 'read', path: requiredString(path, 'file path') });
const edit = (fileChanges) => ({ kind: 'edit', fileChanges });
const change = (action, path, newText) => ({
  action,
  path: requiredString(path, 'file path'),
  newText: typeof newText === 'string' ? newText : null,
});
const replacement = (path, newText, oldText, replaceAll) => ({
  ...change('edit', path, newText),
  oldText: typeof oldText === 'string' ? oldText : null,
  replaceAll: replaceAll === true,
});

const notebookEdit = (path, args) => edit([
  replacement(path, args.edit_mode === 'delete' ? '' : args.new_source),
]);

const claudeTools = {
  Bash: shell,
  PowerShell: shell,
  Read: (args) => read(args.file_path),
  Write: (args) => edit([change('write', args.file_path, args.content)]),
  Edit: (args) => edit([replacement(args.file_path, args.new_string, args.old_string, args.replace_all)]),
  MultiEdit: (args) => edit(args.edits.map((item) => (
    replacement(args.file_path, item.new_string, item.old_string, item.replace_all)
  ))),
  NotebookEdit: (args) => notebookEdit(args.notebook_path, args),
};

const codexTools = {
  Bash: shell,
  apply_patch: (args) => edit(fileChangesInPatch(requiredString(args.command, 'patch'))),
};

const copilotTools = {
  bash: shell,
  powershell: shell,
  view: (args) => read(args.path),
  create: (args) => edit([change('write', args.path, args.file_text)]),
  edit: (args) => edit([replacement(args.path, args.new_str, args.old_str)]),
  str_replace_editor: (args) => copilotTools[['view', 'create'].includes(args.command) ? args.command : 'edit'](args),
  apply_patch: (patch) => edit(fileChangesInPatch(requiredString(patch, 'patch'))),
};

// Devin documents its tool names but not the fields of its file tools.
const devinPath = (args) => args.file_path ?? args.path;
const devinTools = {
  exec: shell,
  shell_command: shell,
  read: (args) => read(devinPath(args)),
  write: (args) => edit([change('write', devinPath(args), args.content)]),
  edit: (args) => edit([typeof args.content === 'string'
    ? change('write', devinPath(args), args.content)
    : replacement(devinPath(args), args.new_string, args.old_string, args.replace_all)]),
  notebook_edit: (args) => notebookEdit(args.notebook_path ?? devinPath(args), args),
  apply_patch: (args) => {
    const patch = Object.values(args).find((value) => String(value).includes('*** Begin Patch'));
    return edit(fileChangesInPatch(requiredString(patch, 'patch')));
  },
};

function readTool(tools, name, args, cwd) {
  const tool = Object.hasOwn(tools, name) ? tools[name](args) : { kind: 'other' };
  if (tool.kind === 'read') tool.path = resolve(cwd, tool.path);
  if (tool.kind === 'edit') {
    for (const fileChange of tool.fileChanges) fileChange.path = resolve(cwd, fileChange.path);
  }
  return { ...tool, name };
}

/** Each string in the output or the error of a tool call. Each harness has its own shape for them. */
function textsIn(value) {
  if (typeof value === 'string') return [value];
  return value !== null && typeof value === 'object' ? Object.values(value).flatMap(textsIn) : [];
}

function normalEvent({ type, sessionId, agentId, source, cwd: inputCwd, prompt, transcriptPath, tools, toolName, toolArgs, output, result = null }) {
  if (!Object.hasOwn(NATIVE_EVENT_NAMES, type)) throw new Error(`unknown event ${type}`);
  const cwd = resolve(inputCwd ?? '');
  const hasTool = type !== 'session-start' && type !== 'prompt';
  return {
    type,
    sessionId: sessionId ?? null,
    agentId: agentId ?? null,
    source: source ?? null,
    cwd,
    prompt: prompt ?? null,
    transcriptPath: transcriptPath ?? null,
    tool: hasTool ? readTool(tools, requiredString(toolName, 'tool name'), toolArgs ?? {}, cwd) : null,
    toolInput: toolArgs ?? null,
    response: textsIn(output).join('\n') || null,
    result,
  };
}

// Claude Code and Copilot have their own event for a failed call.
const resultOfEvent = (type) => ({ 'post-tool': 'ok', 'post-tool-failure': 'failed' })[type];
// Copilot reports a shell command that fails as a success, so only this line of the result text tells.
const COPILOT_EXIT_LINE = /^<shellId: [^>\n]+ completed with exit code (-?\d+)>$/gm;
function copilotResult(type, { toolName, toolResult }) {
  if (type !== 'post-tool' || copilotTools[toolName] !== shell) return resultOfEvent(type);
  const code = [...String(toolResult?.textResultForLlm).matchAll(COPILOT_EXIT_LINE)].at(-1)?.[1];
  if (code === undefined) return 'unknown';
  return code === '0' ? 'ok' : 'failed';
}
// Codex does not tell a hook if a call failed.
const codexResult = (type) => (type === 'post-tool' ? 'unknown' : undefined);
function devinResult(type, input) {
  if (type !== 'post-tool') return undefined;
  const success = input.tool_response?.success;
  if (success === true) return 'ok';
  return success === false ? 'failed' : 'unknown';
}

const snakeCaseEventReader = (tools, cwdOf, resultOf) => (type, input) => normalEvent({
  type,
  sessionId: input.session_id,
  agentId: input.agent_id,
  source: input.source,
  cwd: cwdOf(input),
  prompt: input.prompt,
  transcriptPath: input.transcript_path,
  tools,
  toolName: input.tool_name,
  toolArgs: input.tool_input,
  output: [input.tool_response, input.error],
  result: resultOf(type, input),
});

function devinCwd(input) {
  return resolve(input.cwd || process.env.DEVIN_PROJECT_DIR || '', input.tool_input?.workdir ?? '');
}

function copilotToolArgs({ toolName, toolArgs }) {
  return typeof toolArgs === 'string' && toolName !== 'apply_patch' ? JSON.parse(toolArgs) : toolArgs;
}

const claudeContext = (type, text) => ({
  hookSpecificOutput: { hookEventName: NATIVE_EVENT_NAMES[type], additionalContext: text },
});

function permission({ deny, confirm }) {
  if (deny) return { permissionDecision: 'deny', permissionDecisionReason: deny };
  return confirm ? { permissionDecision: 'ask', permissionDecisionReason: confirm } : null;
}

function formatClaudeResult(type, result) {
  if (type === 'post-tool' && result.deny) return { decision: 'block', reason: result.deny };
  const decision = permission(result);
  if (!decision) return claudeContext(type, result.context);
  return { hookSpecificOutput: { hookEventName: NATIVE_EVENT_NAMES[type], ...decision } };
}

// Codex runs the tool after an "ask", and Devin documents no form to ask the user.
const confirmAsDeny = (result) => (result.confirm
  ? { deny: `Blocked: ${result.confirm} Use a command that keeps the data. If this command is necessary, ask the user to run it.` }
  : result);

export const adapters = {
  claude: {
    readEvent: snakeCaseEventReader(claudeTools, (input) => input.cwd, resultOfEvent),
    formatResult: formatClaudeResult,
  },
  codex: {
    readEvent: snakeCaseEventReader(codexTools, (input) => input.cwd, codexResult),
    formatResult: (type, result) => formatClaudeResult(type, confirmAsDeny(result)),
  },
  copilot: {
    readEvent: (type, input) => normalEvent({
      type,
      sessionId: input.sessionId,
      source: input.source,
      cwd: input.cwd,
      prompt: input.prompt,
      tools: copilotTools,
      toolName: input.toolName,
      toolArgs: copilotToolArgs(input),
      output: [input.toolResult, input.error],
      result: copilotResult(type, input),
    }),
    // Copilot ignores the Claude Code form with no message, and the tool runs. It has no block after a tool call, so a deny is context.
    formatResult: (type, result) => (
      type === 'post-tool' ? { additionalContext: result.deny ?? result.context } : permission(result) ?? { additionalContext: result.context }
    ),
  },
  devin: {
    // Devin reports a failed call as a normal result. With no tool reader, its kind is `other`, so no hook takes it for a done read or edit.
    readEvent: (type, input) => (
      snakeCaseEventReader(input.tool_response?.success === false ? {} : devinTools, devinCwd, devinResult)(type, input)
    ),
    formatResult: (type, result) => {
      const { deny, context } = confirmAsDeny(result);
      // Devin documents no block after a tool call, so a deny is context.
      return deny && type !== 'post-tool' ? { decision: 'block', reason: deny } : claudeContext(type, deny ?? context);
    },
  },
};
