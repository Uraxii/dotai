# dotai

## Branching

All work is done in the `develop` branch, or a branch off `develop`. All changes bubble up to `develop`. New release = merge `develop` into `main`.

## Hooks

- Write each hook in Node. Follow the ECC pattern: a `command` hook starts Node, and the logic is JavaScript.
- If a source hook is not Node, write it again in Node. Do not keep the source language to save work.
- A hook part can use a different language only when all of these are true:
  1. The part does work for one language only.
  2. The work needs the toolchain of that language.
  3. A project that has files in that language always has that toolchain.
- Example: the code-quality hook runs Ruff on Python files. A project with Python files has Python. Thus the Ruff runner, the read of the Ruff settings, and the Python `ast` detector run in Python.
- The Node hook is always the entry point. It starts the part in the different language.
- If the toolchain is not found, the hook continues and gives a notice. It does not fail and does not block.

## Harnesses

- Plugins support Claude Code, Devin, Copilot, and Codex.
- If a harness cannot do something, write the fallback in the plugin. Do not drop the harness.

## Plugins

- A plugin does not cite a skill in a different plugin.
