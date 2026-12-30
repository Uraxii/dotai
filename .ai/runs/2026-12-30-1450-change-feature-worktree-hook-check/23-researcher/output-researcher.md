## Verdict

**Partly solved. I found no project that meets all the wishes.**
- **Closest on the rule:** [claude-cmd-guard](https://github.com/michaeldmoser/claude-cmd-guard). It uses a real parser, path limits and session-owned worktrees, but it is Claude Code only.
- **Closest on reach:** [cc-safety-net](https://github.com/kenryu42/claude-code-safety-net). It is Node, with adapters for all four harnesses, but its analyzer is large and has no per-agent roots.
- **Best fit, in my judgment:** let the shell expand the command, then check the real paths when `rm`, `find` or `git` starts. The hook only injects this check. Both halves exist in separate projects; I found nobody who combines them with a root per agent. **It needs a prototype first.**

**Check this now: Codex does not support `ask`.** Its docs say `permissionDecision: "ask"` marks the hook as failed and [continues the tool call](https://developers.openai.com/codex/hooks.md). The [source](https://github.com/openai/codex/blob/main/codex-rs/hooks/src/engine/output_parser.rs) also rejects it. If our hook returns `ask` there, the delete runs. Use `deny`.

## Solutions

I read READMEs and, except for dcg, parts of the source or tests. I ran nothing. "Last" is the newest commit in my clone.

| Name | Method | Variables, loops | Path limit | Harnesses | Last / license | Main gap |
|---|---|---|---|---|---|---|
| [claude-cmd-guard](https://github.com/michaeldmoser/claude-cmd-guard) | Rust, tree-sitter-bash | Same-command variables, literal `for` lists, `mktemp`, possible `cd` results | `safe_paths`, plus worktrees stamped with the session ID | Claude | 2026-12-12, MIT | Default rule covers recursive `rm`, not `find -delete`; `xargs rm` is never proven safe; subagents share one session ID |
| [cc-safety-net](https://github.com/kenryu42/claude-code-safety-net) | TypeScript, own parser | Some; literal loops tracked | cwd, temp, static `allow_paths` | All four, and more | 2026-12-30, MIT | Standard mode allows most unknown targets such as `rm -rf "$X"`; strict blocks them, even known-looking ones; `find . -delete` is blocked inside the project |
| [dcg](https://github.com/Dicklesworthstone/destructive_command_guard) | Rust rules (README only) | Blocks variable-rooted deletes | Literal temp paths; `rm -rf ./build` is blocked | Claude, Codex, Copilot, others; Devin not seen | 2026-12-28, MIT **with a rider** | Many false blocks for us; the rider denies all rights to OpenAI, Anthropic and those acting for them, so get legal advice |
| [rm-to-trash-hook](https://github.com/ShlomoStept/rm-to-trash-hook) | Hook rewrites `rm` to its own trash binary | Shell expands operands; computed command names are not covered | None | Claude, Codex | 2026-07-20, MIT | `find -delete` not covered; Codex sandbox can refuse the trash |
| [omamori](https://github.com/yottayoshida/omamori) | PATH shims for `rm`, `git`, `find`, `rsync`, plus hooks | Shell expands before the shim | Not per agent | Claude, Codex, Cursor; others shim only | 2026-12-24, MIT/Apache | macOS only; `/bin/rm` bypasses the shim |
| [termaxa](https://github.com/termaxa/termaxa) | Rust policy, preview, backup | Same-line variables | Policy path rules | Claude, Codex, Copilot, others; Devin not seen | 2026-12-29, MIT/Apache | About 70,900 lines; no backup for `find -exec rm`, `xargs rm` or scripts |

## Parsers for Node

- **[unbash](https://github.com/webpro-nl/unbash) is the best fit.** ISC, no dependencies, synchronous, typed syntax tree with positions. README size: 100K minified. Last commit 2026-12-16. Gaps: no zsh, and it returns a partial tree on errors, so check `errors` in nested scripts too.
- **[sh-syntax](https://github.com/un-ts/sh-syntax):** MIT, WASM over mvdan/sh, active, [4.5 MB unpacked](https://registry.npmjs.org/sh-syntax). The unbash README says it has experimental zsh support.
- **[tree-sitter-bash](https://github.com/tree-sitter/tree-sitter-bash):** MIT, last commit 2025-12-02, needs a native addon or WASM. Codex uses it.
- **Avoid:** [bash-parser](https://registry.npmjs.org/bash-parser) (npm release from 2017) and [shell-quote](https://registry.npmjs.org/shell-quote) (splits words, gives no syntax tree).

A parser gives structure, not values. We would still own `cd`, variables and `find`.

**Built-in checks**
- **Codex:** [auto-accepts only plain word commands](https://github.com/openai/codex/blob/main/codex-rs/shell-command/src/bash.rs) joined by safe operators. It flags [`rm` with force](https://github.com/openai/codex/blob/main/codex-rs/shell-command/src/command_safety/is_dangerous_command.rs), without a path check there.
- **Claude Code:** splits compound commands. [Critical-path removals](https://code.claude.com/docs/en/permission-modes.md) (root, home, `"$DIR"/*`) cannot be approved by a hook `allow`. It accepts `rm -rf "${DIR:?}"/*`.
- **Copilot:** I found no public description of its parser.

## What the harnesses allow

- **All four can rewrite a command:** [Claude](https://code.claude.com/docs/en/hooks.md) `updatedInput`; [Codex](https://developers.openai.com/codex/hooks.md) `updatedInput`, only with `allow`; [Copilot](https://docs.github.com/en/copilot/reference/hooks-reference) `modifiedArgs`; [Devin](https://docs.devin.ai/cli/extensibility/hooks/overview.md) `updatedInput`.
- **Agent ID:** Claude, Codex (optional field in its [schema](https://github.com/openai/codex/blob/main/codex-rs/hooks/src/schema.rs)) and Copilot provide it for subagents. In Devin's docs I found only `session_id`.
- **`CLAUDE_ENV_FILE`** is not available to PreToolUse, so it cannot set a root for each command.

## Recovery

Harness checkpoints do not solve this.
- **Claude:** [does not track files that only Bash changed](https://code.claude.com/docs/en/checkpointing), and usually not subagent edits.
- **Copilot:** [restores only files Copilot changed](https://docs.github.com/en/copilot/how-tos/copilot-cli/use-copilot-cli/roll-back-changes). Whether that includes shell deletes is not stated in the parts I read.
- **Codex:** its `undo` feature is a [removed no-op flag](https://github.com/openai/codex/blob/main/codex-rs/features/src/lib.rs).
- **Devin:** I found nothing.

## Real incidents

- **`$HOME` reused as a temp folder, then deleted:** [OpenAI's statement, quoted by Simon Willison](https://simonwillison.net/2026/Jul/16/bad-codex-bug/).
- **`rm -rf tests/ patches/ plan/ ~/`**, and `rm -rf ~` for a folder literally named `~`: [Docker's write-up](https://www.docker.com/blog/coding-agent-horror-stories-the-rm-rf-incident/).
- **A loop of `git worktree remove --force`** removed 29 worktrees: [Mergify](https://mergify.com/blog/the-day-my-ai-agent-deleted-29-git-worktrees).

So variables, `~`, loops and forced worktree removal matter most. Exotic quoting does not appear in these reports.

## Options, in order

**1. Run-time check, injected by the hook (prototype first).**
- **How:** if a command mentions a guarded program, the hook prepends a shim directory to PATH and the allowed roots for this agent. The shims for `rm`, `find` and `git` resolve the real paths, then run the real program or refuse with a short reason.
- **Benefit:** loops, globs, variables, `cd`, `$(...)`, `xargs` and `bash -c` need no special parsing.
- **Remove:** most variable, `cd`, link and substitution code.
- **Cost:** three small shims and one adapter per harness. A shim can refuse but cannot ask.
- **Largest risk:** Codex accepts a rewrite only with `allow`, which could skip its normal approval. Test this first. `/bin/rm`, `sudo`, PATH resets and deletes from Python or Node bypass the shim, so keep a simple hook `deny` for the first three. In Claude, permission rules see the rewritten text.

**2. unbash plus a small rule set, modelled on claude-cmd-guard.**
- **How:** pass paths that are proven inside the roots. Otherwise deny and tell the agent to use literal paths or `${VAR:?}`. claude-cmd-guard [denies first and asks the user if the same command is repeated](https://github.com/michaeldmoser/claude-cmd-guard#runtime-values-are-sent-back-to-claude).
- **Remove:** our tokenizer and quoting code, but not the path logic.
- **Cost:** one dependency.
- **Largest risk:** special cases keep growing, and values known only at run time still cause blocks.

**3. Adopt cc-safety-net.**
- **Remove:** nearly all our parsing and harness adapters.
- **Cost:** 2.3 MB unpacked, and its policy replaces ours. Its [library API](https://github.com/kenryu42/claude-code-safety-net/blob/main/src/entries/api.ts) takes only `command` and `cwd`, so roots per agent need extra work.
- **Largest risk:** we must choose between open gaps (standard) and more false blocks (strict).

None of these protects against `mv` of a needed file into the worktree followed by a delete. The `mv` itself needs a check.

## Not confirmed

- No option was tested in a harness. Option 1 is my inference from documented features.
- Whether Codex `allow` with `updatedInput` skips its approval step.
- Whether shell startup files in each harness reset PATH after injection.
- Original GitHub issues for Claude deletes: blocked from this session, so I used secondary sources.
- `safe-rm`, `trash-cli`, `gtrash`, `rip`, LD_PRELOAD and file system snapshots: I did not review them for agent use.
- cc-safety-net and Devin: I read the adapter, but did not see it work.