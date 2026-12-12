# Project types

Read only the section for the type that you chose in step 3. Each section
says how to find the type in the facts, and which sections to add to the
core. The core is the title, the tagline, Install, and Usage, plus License
when the project has one.

If two types fit, use the first match in this order: monorepo, tooling or
collection, CLI, library, app or service, docs and internal. A CLI that
also exports an API is a CLI. Add an API section from the library type.

## Contents

- [Library](#library)
- [CLI](#cli): cli-section
- [App or service](#app-or-service)
- [Monorepo](#monorepo)
- [Tooling or collection](#tooling-or-collection)
- [Docs and internal](#docs-and-internal)

## Library

Find it: a manifest with no binary, and source files that other code
imports.

Add:
- Usage shows the import and one call, with the result in a comment or an
  output block.
- `## API` when the full reference fits in about 150 to 300 lines.
  Otherwise, write a short summary and link the generated docs.
- Supported runtime or language versions, in Install.

Optional: Features, Why, Related projects.

## CLI

Find it: the facts list a binary (`bin`, `[project.scripts]`, `[[bin]]`, or
`cmd/*/main.go`).

Add:
- Install gives one command for the main package manager, then other
  platforms.
- Usage starts with one real command and its real output.
- A terminal demo or a `console` block with output. See
  [visuals.md](visuals.md).
- Configuration: file location, environment variables, and precedence.

Optional: Known issues, Shell completion.

### cli-section

The lint found a binary but no CLI part. Add a `### CLI` subsection under
Usage, or show the `--help` output in a code block. Run the real binary to
get the output. Do not write the output from memory.

## App or service

Find it: a Dockerfile, a compose file, a web framework dependency, or a
start or serve script, and no package for others to install.

Add:
- A screenshot or a demo near the top. See [visuals.md](visuals.md).
- Configuration: each option with its type and default.
- Development: how to run it locally, and how to run the tests.
- Deploying: link the deploy guide. Do not paste secrets or real hosts.

Optional: Roadmap, Support.

## Monorepo

Find it: workspace config (`workspaces`, `pnpm-workspace.yaml`, a Cargo
workspace, `go.work`), or several manifests under `packages/`, `crates/`,
or `apps/`.

Add:
- A package table: name, path, one-line description, and a link to the
  package README.
- Install and Usage for the main entry point only.
- Development: how to build and test all packages.

Each package keeps its own README. Use the library or CLI type for it.

## Tooling or collection

Find it: a set of parts that a user installs or copies one by one, with no
single entry point: plugin sets, hook sets, dotfiles, or snippet
collections (for example, dotai or pre-commit-hooks).

Add:
- A catalog: a table, a list, or one subheading per part. Name each part,
  link it, and say what it does in one line.
- Install: how to install the whole set, and one part.

A catalog replaces Usage. Run the lint with `--type collection`: its
`usage` check then passes when the README has a catalog in one of these
shapes:

- A table with 2 or more rows.
- A list of 2 or more links, one after the other.
- 2 or more subheadings at the same level in one section, one per part
  (pre-commit-hooks uses one `####` per hook). The section must be a
  project section, such as Hooks or Plugins. Subheadings under a standard
  section, such as Install, Usage, FAQ, or Contributing, do not count.

Optional: Usage for one part, Configuration, Contributing.

## Docs and internal

Find it: no manifest and mostly Markdown (docs), or a tooling repository
for one team (internal).

For docs, Install and Usage are optional. Say how to read or build the
docs, and how to contribute.

For internal tooling:
- Drop badges and public community text.
- Keep Install, Usage, Configuration, and Development.
- Add Maintainers or owners, and the support channel.
- A license can be `UNLICENSED`, or "see the LICENSE file".
