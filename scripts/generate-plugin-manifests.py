#!/usr/bin/env python3
"""Generate every plugin manifest and both marketplace files from one list.

Every plugin in the repository needs a `plugin.json`, a
`.claude-plugin/plugin.json`, and a `.codex-plugin/plugin.json`, and each
must appear in `.claude-plugin/marketplace.json`, in
`.agents/plugins/marketplace.json`, and in the plugin table in `README.md`.
A plugin with an `agent-roles/` directory gets one agent file per role and
harness. Each plugin and each of its skills also gets a `README.md`, except a
plugin README listed in HAND_WRITTEN_READMES. A plugin's skill-summaries.md,
if any, supplies the text of its skill READMEs. The pstack skills' copies of
the model defaults in `plugins/pstack/models.json` are restamped too.
That is three manifests, two marketplace entries, and one table row per
plugin, whose names, versions, and descriptions all have to agree.

A plugin that only suits some harnesses lists them in `harnesses`; it then
gets no manifest or marketplace entry for the others.

Edit PLUGINS below and rerun this script. Never hand-edit a generated
file: `--check` exits 2 when one has drifted.
"""

from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
from collections.abc import Callable
from pathlib import Path


REPOSITORY_ROOT = Path(__file__).resolve().parents[1]
REPOSITORY_URL = "https://github.com/Uraxii/dotai"
AUTHOR = {"name": "Uraxii", "url": "https://github.com/Uraxii"}
MARKETPLACE_DESCRIPTION = (
    "Skills and agents for software development work."
)

# The version a plugin gets when its entry below carries no explicit one.
FIRST_RELEASE = "1.0.0"

PLUGIN_TABLE_START = "<!-- dotai:plugins:start -->"
PLUGIN_TABLE_END = "<!-- dotai:plugins:end -->"
# Plugins whose README.md a person writes; the generator leaves it alone.
HAND_WRITTEN_READMES = {"nikki-stack", "ox-vibesec", "pstack", "shunt"}
HOOK_WIRING_PATHS = {
    "claude": Path("hooks/claude-hooks.json"),
    "codex": Path("hooks/codex-hooks.json"),
    "copilot": Path("hooks.json"),
}

# A plugin with an `agent-roles/` directory writes each agent one time there.
# The role frontmatter names tools by function and a model tier; these tables
# give the real name in each harness.
AGENT_TOOLS = {
    "claude": {
        "read": ["Read"], "search": ["Grep", "Glob"], "shell": ["Bash"],
        "write": ["Write"], "edit": ["Edit"],
    },
    "copilot": {
        "read": ["read"], "search": ["search"], "shell": ["execute"],
        "write": ["edit"], "edit": ["edit"],
    },
    "devin": {
        "read": ["read"], "search": ["grep", "glob"], "shell": ["exec"],
        "write": ["write"], "edit": ["edit"],
    },
}
AGENT_MODELS = {
    "claude": {"largest": "opus", "middle": "sonnet", "smallest": "haiku"},
    "copilot": {
        "largest": "claude-opus-5.5",
        "middle": "claude-sonnet-5.5",
        "smallest": "claude-haiku-5.5",
    },
    "devin": {"largest": "opus", "middle": "sonnet", "smallest": "swe"},
    "codex": {
        "largest": "gpt-6.3-astra",
        "middle": "gpt-6.2-sol",
        "smallest": "gpt-6-luna",
    },
}
# Devin has no manifest field for agents and reads only `agents/<name>.md`.
AGENT_PATHS = {
    "claude": "agents/claude/{}.md",
    "copilot": "agents/copilot/{}.agent.md",
    "devin": "agents/{}.md",
    "codex": "agents/codex/{}.toml",
}
# Fills `{skills_directory}` in a role file. Only Claude Code is known to
# replace a variable in the text of an agent file.
AGENT_SKILLS_DIRECTORY = {
    "claude": "`${CLAUDE_PLUGIN_ROOT}/skills`",
    "copilot": "the path that your brief gives",
    "devin": "the path that your brief gives",
    "codex": "the path that your brief gives",
}


def pstack_entry() -> dict[str, object]:
    """pstack is the michael-denyer/pstack-claude plugin.

    Its own manifest is the source, so the generator reads its name,
    version, and description and never writes pstack's manifests. The
    generator does restamp the model sections in pstack's SKILL.md files
    from models.json; see pstack_model_files.
    """
    manifest = json.loads(
        (REPOSITORY_ROOT / "plugins/pstack/.claude-plugin/plugin.json").read_text()
    )
    return {
        "name": manifest["name"],
        "version": manifest["version"],
        "description": manifest["description"],
        "marketplace_version": True,
    }


PSTACK = pstack_entry()

PLUGINS: list[dict[str, object]] = [
    PSTACK,
    {
        "name": "artifact",
        "version": "1.1.0",
        "description": (
            "Explain a code change as a self-contained interactive HTML page."
        ),
        "short": "Rich HTML explanations of a diff, branch, or PR.",
        "long": (
            "Turns a diff, branch, or pull request into one HTML file that "
            "explains what moved, why it moved, and what a reviewer should "
            "look at first. The page carries its own styles and scripts, so "
            "it opens in a browser with no server behind it."
        ),
        "keywords": ["html", "code-review"],
        "prompts": [
            "Explain this branch as an HTML page.",
            "Turn the diff against main into a reviewable HTML explainer.",
        ],
    },
    {
        "name": "notion",
        "version": "1.1.0",
        "description": (
            "Reach Notion from the command line, and publish a code-change "
            "explainer as a Notion page."
        ),
        "short": "Notion CLI access and Notion-page explainers.",
        "long": (
            "Drives the Notion API through the ntn command line tool: read "
            "and search content, create pages, query databases, upload "
            "files, and deploy workers. Also publishes an explanation of a "
            "diff, branch, or pull request as a native Notion page."
        ),
        "keywords": ["notion", "cli"],
        "prompts": [
            "Create a Notion page from these notes.",
            "Explain this pull request as a Notion page.",
        ],
    },
    {
        "name": "azure",
        "version": "1.1.0",
        "description": (
            "Read Azure DevOps projects, repos, pipelines, releases, and "
            "work items over the REST API."
        ),
        "short": "Read-only Azure DevOps queries.",
        "long": (
            "Answers inventory questions about an Azure DevOps organization "
            "over the read-only REST API: which projects and repositories "
            "exist, what the build and release pipelines did, which "
            "environments and Kubernetes resources they deploy to, and "
            "which work items a WIQL query returns."
        ),
        "keywords": ["azure-devops", "ci"],
        "prompts": [
            "List the build pipelines in this Azure DevOps project.",
            "Which release last deployed to the production environment?",
        ],
    },
    {
        "name": "llm-wiki",
        "version": "1.2.0",
        "description": (
            "Keep research findings in a searchable project knowledgebase "
            "instead of re-deriving them."
        ),
        "short": "Project knowledgebase for research findings.",
        "long": (
            "Captures a finding and the source it came from in a "
            "project-local .kb store, or a global one, through the llmwiki "
            "command line tool. Search matches on meaning, so an answer "
            "written down in an earlier session comes back instead of being "
            "researched again."
        ),
        "keywords": ["knowledge-base", "research"],
        "prompts": [
            "Save what we just found out to the knowledgebase.",
            "Search the knowledgebase before researching this.",
        ],
    },
    {
        "name": "proton",
        "version": "1.1.0",
        "description": (
            "Read and store secrets in Proton Pass through pass-cli, so none "
            "lands in a repo or a shell history."
        ),
        "short": "Proton Pass secret retrieval and storage.",
        "long": (
            "Fetches an API key, token, password, or SSH key from Proton "
            "Pass with the pass-cli tool, authenticating with a personal "
            "access token held in the operating system keyring. Every read "
            "states its reason, an expired session recovers on its own, and "
            "a new secret goes back to Proton Pass rather than into a file."
        ),
        "keywords": ["secrets", "proton-pass"],
        "prompts": [
            "Get the API key for this service from Proton Pass.",
            "Store this new token in Proton Pass.",
        ],
    },
    {
        "name": "sandbox",
        "version": "1.1.0",
        "description": (
            "Give an agent a throwaway podman container with its own clone "
            "of the repo, ports, and a virtual display."
        ),
        "short": "Throwaway podman containers for agent work.",
        "long": (
            "Brings up a disposable podman container holding a private clone "
            "of a repository, published ports, and a virtual display the "
            "agent can screenshot. Use it when work must not touch the real "
            "checkout, when several agents each need their own tree and "
            "ports on one machine, or when a windowed application has to run "
            "with no desktop available."
        ),
        "keywords": ["podman", "containers"],
        "prompts": [
            "Run this migration in a throwaway podman sandbox.",
            "Start a sandbox container and screenshot the app.",
        ],
    },
    {
        "name": "codex-worker",
        "version": "1.1.0",
        "harnesses": ["claude"],
        "description": (
            "Delegate a code change from Claude Code to an outside Codex CLI "
            "worker."
        ),
        "short": "Run Codex CLI workers from Claude Code.",
        "long": (
            "Guides a Claude Code session that hands a code change to a Codex "
            "CLI run. Covers the sandbox scope, the background run, "
            "monitoring, follow-ups, and an independent review. Do not use it "
            "when the agent itself runs inside Codex."
        ),
        "keywords": ["delegation", "cli-worker"],
        "prompts": [
            "Delegate this change to a Codex worker.",
            "Run a Codex worker on this branch and review its diff.",
        ],
    },
    {
        # Claude Code loads hooks/hooks.json implicitly. OX --status checks that exact path.
        "name": "ox-vibesec",
        "version": "1.3.0",
        "harnesses": ["claude"],
        "hooks": ["devin"],
        "devin_manifest": {
            "description": "Run OX VibeSec security guidance and tool checks in Devin.",
            "skills": [],
        },
        "description": (
            "Wire the OX Security VibeSec hooks and its status and login "
            "commands through a plugin instead of settings.json."
        ),
    },
    {
        "name": "mpocock",
        "version": "1.6.0",
        "hooks": ["claude", "codex"],
        "description": (
            "Matt Pocock's skills for planning, building, and reviewing code: "
            "grilling and domain modeling, specs and tickets, TDD, bug "
            "diagnosis, code review, wayfinding maps, session handoffs, and "
            "more."
        ),
        "short": "Matt Pocock's engineering and productivity skills.",
        "long": (
            "Every skill in the engineering, productivity, and misc buckets of "
            "Matt Pocock's skills repository, https://github.com/mattpocock/skills, "
            "under MIT. The engineering skills take an idea from a grilling "
            "session to a spec, tickets, and code (to-spec, to-tickets, "
            "implement, tdd, diagnosing-bugs, code-review, pr), and wayfinder "
            "charts work too big for one session as a map of decision "
            "tickets. The productivity skills sharpen thinking and writing "
            "(grilling, teach, writing-for-agents). handoff, a dotai rewrite, "
            "writes down what a session established, decided, and left open, "
            "for a fresh agent to read instead of the transcript. Run "
            "setup-matt-pocock-skills once per repository to configure the "
            "issue tracker and domain docs the other skills read."
        ),
        "keywords": [
            "handoff", "context", "planning", "tdd", "code-review",
            "issue-tracker", "domain-modeling",
        ],
        "prompts": [
            "Write a handoff document for this session.",
            "Wayfind this idea into a map of decision tickets.",
            "Grill me on this plan.",
            "Turn this conversation into a spec and break it into tickets.",
        ],
    },
    {
        "name": "skills",
        "version": "1.5.0",
        "hooks": ["claude", "codex", "copilot"],
        "description": (
            "Review and author SKILL.md files, finding and repairing the "
            "smells that stop a skill triggering."
        ),
        "short": "Review and repair SKILL.md files.",
        "long": (
            "Reads a SKILL.md against a list of known smells, such as a "
            "description that never says when to use the skill, "
            "instructions that restate what the model already does, and a "
            "body too long to load. Reports each smell with its repair, and "
            "writes a new skill to the same bar."
        ),
        "keywords": ["skill-authoring", "review"],
        "prompts": [
            "Review this SKILL.md and tell me why it never triggers.",
            "Write a new skill for this workflow.",
        ],
    },
    {
        "name": "codebase-memory",
        "version": "2.3.1",
        "hooks": ["claude", "copilot"],
        "agents": ["claude", "copilot"],
        "mcp_servers": {
            "codebase-memory-mcp": {"command": "codebase-memory-mcp", "args": []}
        },
        "description": (
            "Query a code graph through the codebase-memory-mcp server, "
            "skill, and graph-verification agents."
        ),
        "short": "Code-graph MCP tools, skill, and agents for Claude Code and Copilot CLI.",
        "long": (
            "Registers the codebase-memory-mcp server and ships upstream's "
            "codebase-memory skill, its scout, verify, and auditor agents, "
            "and its hooks. A session-start and subagent-start hook injects "
            "the graph-first instructions and any graph context into the "
            "session and every subagent. Needs the codebase-memory-mcp "
            "binary on PATH. Claude Code and Copilot CLI only for now."
        ),
        "keywords": ["code-intelligence", "static-analysis", "mcp"],
        "prompts": [
            "Who calls this function?",
            "What breaks if I change this symbol?",
        ],
    },
    {
        "name": "caveman",
        "version": "1.1.0",
        "description": (
            "Answer in a compressed register that drops filler and keeps "
            "every technical fact."
        ),
        "short": "A terse reply style that keeps the substance.",
        "long": (
            "Switches replies into a compressed style for the rest of the "
            "session: no pleasantries, no hedging, no narration of tool "
            "calls. Numbers, code, error strings, and negations stay exact, "
            "and the style steps aside for security warnings and for "
            "anything a reader could misread when compressed."
        ),
        "keywords": ["writing-style", "token-efficiency"],
        "prompts": [
            "Turn on caveman mode for the rest of this session.",
            "Be brief and use fewer tokens from here on.",
        ],
    },
    {
        "name": "asd-ste100",
        "version": "1.1.0",
        "description": (
            "Rewrite ambiguous English into ASD-STE100 Simplified Technical "
            "English so agents and readers cannot misread it."
        ),
        "short": "Rewrite English so it has one reading.",
        "long": (
            "Applies the ASD-STE100 Simplified Technical English rules to "
            "text that an agent or a downstream system must parse without a "
            "human to resolve ambiguity: tool descriptions, error messages, "
            "inter-agent instructions, and status reports. Ships a "
            "stdlib-only linter for the structural rules. Vendored unedited "
            "from danyuchn/asd-ste100-skill."
        ),
        "keywords": ["writing-style", "controlled-language"],
        "prompts": [
            "Rewrite this error message in Simplified Technical English.",
            "Make this tool description impossible for an agent to misread.",
        ],
    },
    {
        "name": "gaming",
        "description": (
            "Install ANR FG frame generation into PC games through "
            "OptiScaler, with GPU spoofing and per-game recipes."
        ),
        "short": "Install ANR FG into a game.",
        "long": (
            "Installs ANR FG (Apex Neural Rendering frame generation) into a "
            "PC game through OptiScaler and spoofs the GPU so the game offers "
            "the DLSS frame generation that ANR replaces. Covers Windows and "
            "Linux/Proton, keeps per-game spoof recipes with evidence labels, "
            "and looks up the OptiScaler wiki and ANR issues for games it "
            "does not know yet."
        ),
        "keywords": ["gaming", "frame-generation", "optiscaler"],
        "prompts": [
            "Install ANR frame generation into The Witcher 3.",
            "Get DLSS frame gen working on my RTX 3080 with ANR.",
        ],
    },
    {
        "name": "nexus-mods",
        "description": "Manage Nexus Mods with Vortex on Windows.",
        "short": "Manage mods with Vortex.",
        "long": (
            "Find compatible files on Nexus Mods. Use Vortex to install, "
            "update, enable, disable, or remove mods. Check downloads, "
            "staging, and deployment after each change."
        ),
        "keywords": ["nexus-mods", "vortex", "gaming"],
        "prompts": [
            "Install this Nexus Mods file with Vortex.",
            "Check if Vortex deployed this mod.",
        ],
    },
    {
        "name": "steer",
        "version": "1.4.3",
        "hooks": ["claude", "codex", "copilot", "devin"],
        "copilot_hook_path": "hooks/copilot-hooks.json",
        "devin_manifest": {
            "description": "Remind Devin when to ask before editing Markdown.",
        },
        "skills": False,
        "description": (
            "Harness hooks that steer agent behaviour, independent of any skill."
        ),
        "short": "Harness hooks independent of skills.",
        "long": (
            "Claude Code checks Markdown edits and requests a recap when appropriate. "
            "Codex and Copilot CLI default to recaps after Opus 5 or Fable turns that changed something. "
            "Devin does not provide a transcript to plugin hooks. Its "
            "UserPromptSubmit hook reminds the agent to ask before editing Markdown. "
            "It does not block edits or request a recap."
        ),
        "keywords": ["harness", "hooks"],
        "prompts": [
            "Install the steer harness hooks.",
        ],
    },
    {
        "name": "nikki-stack",
        "version": "0.5.0",
        "hooks": ["claude", "codex", "copilot", "devin"],
        "agents": ["claude", "copilot", "devin", "codex"],
        "copilot_hook_path": "hooks/copilot-hooks.json",
        "devin_manifest": {
            "description": (
                "Guard hooks, agents, and skills for a unified development "
                "harness. Plugin hooks can fail open in Devin, so a guard hook is "
                "advice there."
            ),
        },
        "description": (
            "One unified development harness. This version has the guard "
            "hooks, the agents, the principle skills, the 12 workflows, "
            "and a code-quality hook."
        ),
        "short": "Guard hooks, agents, and skills for one development harness.",
        "long": (
            "The base of a unified development harness for Claude Code, "
            "Codex, Copilot CLI, and Devin. This version has a hook runner and "
            "guard hooks. They ask you to confirm a destructive command, "
            "or block it where the harness cannot ask. They stop skipped Git "
            "hooks and weaker lint settings, give guidance before a Markdown "
            "write, apply your own hookify rule files, and warn about loops, "
            "wide changes, and a large context. "
            "The hook tool:run-journal writes each tool call to the log "
            "`tools.jsonl`, in the folder of the active pipeline run "
            "(`.ai/pipelines/<run>/`), or in `nikki-stack/` in the temporary "
            "folder if there is no run. The log also shows when a hook gave "
            "guidance, and if it blocked the call. The log hides common secrets "
            "with a copy of secretlint and a few rules of its own, but it cannot "
            "find all secrets. A `secretlint-disable` comment in a command turns "
            "this off for the text after it. To turn the log off, put "
            "tool:run-journal in NIKKI_STACK_DISABLED_HOOKS. "
            "The plugin has these agents: explorer, "
            "architect, critic, diagnoser, programmer, skill-writer, verifier, "
            "reviewer, and security-reviewer. "
            "It also has the main agent Zakia, which starts "
            "with the pipeline skill. To use it in Claude Code, set "
            '`"agent": "nikki-stack:zakia"` in your Claude settings. In Devin, '
            "an always-on rule loads it. Codex and Copilot have no main agent. "
            "The plugin has the entry skill pipeline, which shows a plan and waits for you to "
            "confirm it, the skill handoff, which "
            "you run to hand off to a new session, the principle skills, and skills for exploring, "
            "designing, reviewing, and security review. "
            "The skill principle-write-a-skill also teaches how to build a hook, "
            "and has a starter with examples for all four harnesses. "
            "The pipeline skill has 12 workflows, one file for each, and each "
            "step names who does it: an agent, the main session, or you. Each "
            "agent writes its report in its own folder in the folder of the run, "
            "and code changes occur in a Git worktree. The README lint needs Python "
            "3.11 or later, and the skill lint needs bash. "
            "The code-quality hook edit:code-quality runs after each tool "
            "call, also a shell command. It gives each agent the rules for each "
            "language that the call touched, one time. In Copilot, it cannot "
            "tell a subagent from the main agent. After a write, it gives "
            "advice if the written code breaks a rule that it can check. It says when a check did not run. It does not "
            "block. It also gives "
            "writing standards for scripts in Bash, sh, zsh, PowerShell, fish, "
            "and xonsh. To check the Python rules it needs Python and Ruff, "
            "and to check the JavaScript and TypeScript rules it needs ESLint "
            "with a project config. After a shell command, it starts no program "
            "of the project, so ESLint does not check then. To turn a hook "
            "off, put its ID in "
            "NIKKI_STACK_DISABLED_HOOKS. Hooks need Node 22.18 or later on PATH. "
            "Plugin hooks can fail open in Devin, so a guard hook is advice "
            "there, not a guarantee."
        ),
        "keywords": ["harness", "hooks", "workflow"],
        "prompts": [
            "Install the nikki-stack hooks.",
        ],
    },
    {
        "name": "shunt",
        "version": "1.0.1",
        "marketplace_version": True,
        "hooks": ["claude", "codex", "copilot", "devin"],
        "copilot_hook_path": "hooks/copilot-hooks.json",
        "devin_manifest": {
            "description": "Delegate large reads to a small subagent.",
        },
        "skills": False,
        "description": "Delegate large reads to subagents to save main-agent context.",
        "short": "Delegate large reads to subagents.",
        "long": (
            "A vendored, patched fork of Spotify's shunt plugin from "
            "portal-ai-plugins. Hooks block full large-file reads on Claude "
            "Code, Copilot CLI, and Devin, and large Bash reads on Codex. They "
            "redirect agents to the bulk-reader skill. Small reader subagents "
            "return concise answers with line citations; chunked reads handle "
            "exact content and edits. See "
            "plugins/shunt/upstream-source.md for source and patch details."
        ),
        "keywords": ["token-optimization", "delegation"],
        "prompts": [
            "Use the bulk-reader skill to summarize this large file.",
        ],
    },
    {
        "name": "personal-instructions",
        "version": "1.0.11",
        "hooks": ["claude", "codex", "copilot"],
        "copilot_hook_path": "hooks/copilot-hooks.json",
        "devin_manifest": {
            "description": "Load personal instructions as an always-on Devin rule.",
        },
        "devin_rule_sources": ["instructions.md", "main-agent-instructions.md"],
        "skills": False,
        "description": (
            "Inject a hand-edited instructions.md at session start and, where "
            "the harness has a subagent-start hook, subagent start."
        ),
        "short": "Your personal rules in every session.",
        "long": (
            "Reads the plugin's instructions.md at session start and subagent "
            "start and adds it to context in Claude Code, Codex, and Copilot "
            "CLI. Edit that file to change your shared rules. "
            "Rules only the main agent should get go in "
            "main-agent-instructions.md, which is injected at session start "
            "only. Fresh subagents do not get it; forked subagents inherit "
            "it from the parent's history. Devin uses one always-on rule made "
            "from both files, with no separate main-agent scope. Run "
            "`python3 scripts/generate-plugin-manifests.py` after editing either file."
        ),
        "keywords": ["harness", "hooks", "instructions"],
        "prompts": [
            "Install my personal instructions into every session.",
        ],
    },
    {
        "name": "mise",
        "version": "1.0.0",
        "description": (
            "Set up and change mise in a repository: tools, environment "
            "values, tasks, the lockfile, test runs, and CI."
        ),
        "short": "Playbooks and templates for mise setups and test runs.",
        "long": (
            "Gives an agent playbooks for a new mise setup, for changes to "
            "tools, environment values and tasks, and for test runs that "
            "scale by one task per suite. It also has a chooser for "
            "backends, task forms and config files, templates, and a script "
            "that checks a repository's setup."
        ),
        "keywords": ["mise", "dev-environment", "tasks", "testing"],
        "prompts": [
            "Set up mise for this repository.",
            "Add an integration test suite to the mise tasks.",
        ],
    },
    {
        "name": "playwright",
        "version": "1.1.0",
        "devin_manifest": {
            "description": (
                "Automate browsers with playwright-cli, set up story-gallery "
                "component testing, and inspect Playwright trace files."
            ),
        },
        "description": (
            "Automate browsers with playwright-cli, set up story-gallery "
            "component testing, and inspect Playwright trace files."
        ),
        "short": "Browser automation, component testing, and trace inspection with Playwright.",
        "long": (
            "Ships Microsoft's official Playwright agent skills from "
            "microsoft/playwright under Apache-2.0: playwright-cli drives "
            "browser sessions, snapshots, mocking, tracing, and video "
            "recording from the command line; playwright-component-testing "
            "scaffolds React or Vue story galleries driven by the built-in "
            "mount fixture; and playwright-trace inspects trace .zip archives "
            "without opening a browser."
        ),
        "keywords": ["playwright", "browser-automation", "testing", "traces"],
        "prompts": [
            "Open this URL in playwright-cli and inspect the page.",
            "Set up Playwright component testing with a story gallery.",
            "Inspect this Playwright trace.zip file for failed actions.",
        ],
    },
]


ALL_HARNESSES = ["claude", "codex", "copilot"]


def on_harness(plugin: dict[str, object], harness: str) -> bool:
    """A plugin is on every harness unless its entry lists `harnesses`."""
    return harness in plugin.get("harnesses", ALL_HARNESSES)


def version_of(plugin: dict[str, object]) -> str:
    return str(plugin.get("version", FIRST_RELEASE))


def claude_agent_paths(plugin: dict[str, object], root: Path = REPOSITORY_ROOT) -> list[str]:
    plugin_root = root / "plugins" / str(plugin["name"])
    # Role files count too: on the first run the generated files do not exist yet.
    names = {
        path.name
        for directory in ("agent-roles", "agents/claude")
        for path in (plugin_root / directory).glob("*.md")
    }
    return [f"./agents/claude/{name}" for name in sorted(names)]


def agent_file(harness: str, role_text: str, role_path: Path) -> str:
    """Render one role file as the agent file of one harness."""
    _, frontmatter, body = role_text.split("---\n", 2)
    role = dict(line.split(": ", 1) for line in frontmatter.splitlines())
    body = body.strip().replace("{skills_directory}", AGENT_SKILLS_DIRECTORY[harness])
    note = f"# Generated from {role_path} by scripts/generate-plugin-manifests.py."
    model = AGENT_MODELS[harness][role["tier"]]
    if harness == "codex":
        if "'''" in body:
            raise ValueError(f"{role_path}: ''' ends the TOML string")
        return (
            f"{note}\n"
            f"name = {json.dumps(role['name'])}\n"
            f"description = {json.dumps(role['description'])}\n"
            f"model = {json.dumps(model)}\n"
            f"developer_instructions = '''\n{body}\n'''\n"
        )
    tools = list(dict.fromkeys(
        name
        for function in role["tools"].split(", ")
        for name in AGENT_TOOLS[harness][function]
    ))
    tools_key = "allowed-tools" if harness == "devin" else "tools"
    return "\n".join([
        "---",
        note,
        f"name: {role['name']}",
        f"description: {json.dumps(role['description'])}",
        f"{tools_key}:",
        *(f"  - {tool}" for tool in tools),
        f"model: {model}",
        "---",
        "",
        body,
        "",
    ])


def agent_files(plugin: dict[str, object], root: Path) -> dict[Path, str]:
    plugin_root = Path("plugins") / str(plugin["name"])
    return {
        plugin_root / AGENT_PATHS[harness].format(role.stem): agent_file(
            harness, role.read_text(encoding="utf-8"), role.relative_to(root)
        )
        for role in sorted((root / plugin_root / "agent-roles").glob("*.md"))
        for harness in plugin["agents"]
    }


def hook_wiring_paths(plugin: dict[str, object]) -> dict[str, Path]:
    paths = HOOK_WIRING_PATHS.copy()
    if copilot_path := plugin.get("copilot_hook_path"):
        paths["copilot"] = Path(str(copilot_path))
    if "devin_manifest" not in plugin:
        return paths
    if paths["copilot"] == Path("hooks.json"):
        if "copilot" in plugin.get("hooks", []):
            raise ValueError(f"{plugin['name']}: copilot and devin hooks both use hooks.json")
        del paths["copilot"]
    paths["devin"] = Path("hooks.json")
    return paths


def core_manifest(plugin: dict[str, object]) -> dict[str, object]:
    return {
        "name": plugin["name"],
        "version": version_of(plugin),
        "description": plugin["description"],
        "author": AUTHOR,
    }


def claude_manifest(plugin: dict[str, object], root: Path = REPOSITORY_ROOT) -> dict[str, object]:
    manifest = core_manifest(plugin)
    if "claude" in plugin.get("hooks", []):
        manifest["hooks"] = "./hooks/claude-hooks.json"
    if "claude" in plugin.get("agents", []):
        manifest["agents"] = claude_agent_paths(plugin, root)
    return manifest


def codex_manifest(plugin: dict[str, object]) -> dict[str, object]:
    hook_harnesses = plugin.get("hooks", [])
    ships_skills = bool(plugin.get("skills", True))
    manifest = core_manifest(plugin)
    manifest["homepage"] = REPOSITORY_URL
    manifest["repository"] = REPOSITORY_URL
    manifest["keywords"] = [
        "codex",
        *(["skills"] if ships_skills else []),
        *plugin["keywords"],
    ]
    capabilities = []
    if ships_skills:
        manifest["skills"] = "./skills/"
        capabilities.append("Skills")
    if "codex" in hook_harnesses:
        manifest["hooks"] = "./hooks/codex-hooks.json"
        capabilities.append("Hooks")
    manifest["interface"] = {
        "displayName": plugin["name"],
        "shortDescription": plugin["short"],
        "longDescription": plugin["long"],
        "developerName": AUTHOR["name"],
        "category": "Developer Tools",
        "capabilities": capabilities,
        "defaultPrompt": plugin["prompts"],
    }
    return manifest


def claude_marketplace() -> dict[str, object]:
    return {
        "name": "Uraxii",
        "owner": {"name": AUTHOR["name"]},
        "description": MARKETPLACE_DESCRIPTION,
        "plugins": [
            {
                "name": plugin["name"],
                "source": f"./plugins/{plugin['name']}",
                **(
                    {"version": version_of(plugin)}
                    if plugin.get("marketplace_version") else {}
                ),
                "description": plugin["description"],
            }
            for plugin in PLUGINS
        ],
    }


def agents_marketplace() -> dict[str, object]:
    return {
        "name": "uraxii",
        "interface": {"displayName": "Uraxii"},
        "plugins": [
            {
                "name": plugin["name"],
                "source": {
                    "source": "url",
                    "url": f"{REPOSITORY_URL}.git",
                    "ref": "main",
                    "path": f"plugins/{plugin['name']}",
                },
                "policy": {
                    "installation": "AVAILABLE",
                    "authentication": "ON_INSTALL",
                },
                "category": "Productivity",
            }
            for plugin in PLUGINS
            if on_harness(plugin, "codex")
        ],
    }


def plugin_table() -> str:
    rows = "\n".join(
        f"| `{plugin['name']}` | {plugin['description']} |" for plugin in PLUGINS
    )
    return f"| Plugin | What it does |\n|---|---|\n{rows}"


def readme_with_plugin_table(root: Path) -> str:
    """The README as it should read, with only its plugin table restamped.

    Twelve names and descriptions copied into the README by hand is a list
    nothing re-asserts, and it drifts the first time a description here
    changes. The prose around the markers stays whatever a person wrote.
    """
    current = (root / "README.md").read_text()
    before, start, rest = current.partition(PLUGIN_TABLE_START)
    _, end, after = rest.partition(PLUGIN_TABLE_END)
    if not start or not end:
        raise SystemExit(
            f"README.md needs a {PLUGIN_TABLE_START} ... {PLUGIN_TABLE_END} block"
        )
    return f"{before}{start}\n\n{plugin_table()}\n\n{end}{after}"


PSTACK_SKILLS = Path("plugins/pstack/skills")
MODELS_SOURCE = (
    "stamped from `plugins/pstack/models.json` "
    "(edit there, rerun `python3 scripts/generate-plugin-manifests.py`)"
)


def next_section(rest: str) -> int:
    """Where the next `## ` heading outside a code fence starts, else the end."""
    fence, offset = "", 0
    for line in rest.split("\n"):
        if not fence and line.startswith("## "):
            return offset
        if line[:3] in ("```", "~~~"):
            fence = "" if fence == line[:3] else fence or line[:3]
        offset += len(line) + 1
    return len(rest)


def restamp(
    text: str, start: str, end: str | Callable[[str], int], body: str, label: object
) -> str:
    """Replace what lies between `start` and the first `end` after it.

    An `end` of next_section runs to the next `## ` heading, which then
    follows one blank line, or to the end of the file, keeping its trailing
    newlines, so the stamped section may be the last one.
    """
    before, found_start, rest = text.partition(start)
    if callable(end):
        cut = end(rest)
        old, after = rest[:cut], rest[cut:]
        found_end = "\n\n" if after else "\n" * (len(old) - len(old.rstrip("\n")))
    else:
        _, found_end, after = rest.partition(end)
    if not found_start or (not found_end and isinstance(end, str)):
        raise SystemExit(f"{label} needs a block from {start!r} to {end!r}")
    return f"{before}{start}{body}{found_end}{after}"


def code_list(models: list[str]) -> str:
    return ", ".join(f"`{model}`" for model in models)


def pstack_model_files(root: Path) -> dict[Path, str]:
    """Each pstack SKILL.md with only its copies of models.json restamped.

    These copies drifted once already: models.json moved the strongest tier
    to opus and every skill went on naming fable.
    """
    if not (root / "plugins/pstack").is_dir():
        return {}  # a partial tree, as the generator tests build
    source = root / "plugins/pstack/models.json"
    if not source.is_file():
        raise SystemExit(f"{source.relative_to(root)} is missing")
    models = json.loads(source.read_text())
    tiers = models["tiers"]

    def role_models(role: dict[str, str]) -> list[str]:
        tier = tiers[role["models"]]
        return tier if isinstance(tier, list) else [tier]

    files: dict[Path, str] = {}

    def stamp(
        skill: str, start: str, end: str | Callable[[str], int], body: str
    ) -> None:
        path = PSTACK_SKILLS / skill / "SKILL.md"
        text = files.get(path) or (root / path).read_text()
        files[path] = restamp(text, start, end, body, path)

    for skill in dict.fromkeys(role["skill"] for role in models["roles"]):
        if skill == "interrogate":
            continue  # its defaults are the reviewer table below
        bullets = "\n".join(
            f"- {role['role']}: {code_list(role_models(role))}"
            for role in models["roles"] if role["skill"] == skill
        )
        stamp(skill, "\n## Models\n\n", next_section, (
            f"Role defaults, {MODELS_SOURCE}. A matching role line in the "
            "`pstack-models.md` override sheet overrides each at runtime; "
            "`/setup-pstack` writes it and lists its path per runtime.\n\n"
            f"{bullets}"
        ))

    (reviewers,) = (r for r in models["roles"] if r["role"] == "interrogate reviewers")
    stamp("interrogate", "|----------|---------------|\n", "\n\nFor each reviewer:", "\n".join(
        f"| Reviewer {chr(ord('A') + index)} | `{model}` |"
        for index, model in enumerate(role_models(reviewers))
    ))

    stamp("setup-pstack", "leaves it on.\n\n", "\nsession hook:", "\n".join(
        f"{role['role']}: {', '.join(role_models(role))}" for role in models["roles"]
    ) + f"\n\ndefault effort: {models['defaultEffort']}")
    stamp("setup-pstack", "\n## Models\n\n", next_section, (
        f"{MODELS_SOURCE[0].upper()}{MODELS_SOURCE[1:]}.\n\n"
        f"- Available Claude models: {code_list(models['available'])}\n"
        f"- Default panel: {code_list(tiers['panel'])}\n"
        f"- Reasoning effort levels: {code_list(models['efforts'])}\n"
        f"- Default reasoning effort: `{models['defaultEffort']}`\n"
        f"- Single-role default: `{tiers['default']}`"
    ))
    return files


def scalar(value: str) -> str:
    """Decode one YAML scalar: double-quoted, single-quoted, or plain."""
    if value[:1] == '"':
        return json.JSONDecoder().raw_decode(value)[0]
    if value[:1] == "'":
        return value[1:value.rindex("'")].replace("''", "'")
    return value.partition(" #")[0].rstrip()


def skill_frontmatter(text: str, label: object) -> dict[str, str]:
    """Read `name`, `description`, the invocation flags, `compatibility`, and `metadata`.

    Plain, quoted, and folded (`>-` or `|`) values, like lint-skills.sh reads.
    """
    lines = text.splitlines()
    if not lines or lines[0].strip() != "---":
        raise SystemExit(f"{label} has no frontmatter")
    fields: dict[str, list[str]] = {}
    key = None
    for line in lines[1:]:
        if line.strip() == "---":
            break
        if not line.strip():
            continue  # a blank line inside a folded block keeps the block going
        if line[:1] in (" ", "\t") and key:
            fields[key].append(line.strip())
            continue
        key, _, value = line.partition(":")
        value = value.strip()
        fields[key] = [] if value in (">", ">-", "|", "|-") else [value]
    found = {
        k: scalar(" ".join(fields.get(k, [])).strip())
        for k in (
            "name", "description", "compatibility",
            "user-invocable", "disable-model-invocation",
        )
    }
    for k in ("version", "author"):
        found[k] = next(
            (
                scalar(entry.partition(":")[2].strip())
                for entry in fields.get("metadata", [])
                if entry.startswith(f"{k}:")
            ),
            "",
        )
    return found


def skills_of(plugin: dict[str, object], root: Path) -> list[dict[str, str]]:
    skills_root = root / "plugins" / str(plugin["name"]) / "skills"
    return [
        {"dir": skill_md.parent.name, **skill_frontmatter(skill_md.read_text(encoding="utf-8"), skill_md)}
        for skill_md in sorted(skills_root.glob("*/SKILL.md"))
    ]


def install_section(plugin: dict[str, object], *, include_devin: bool = False) -> str:
    name = plugin["name"]
    blocks = []
    if on_harness(plugin, "claude"):
        blocks.append(
            "Claude Code:\n\n```\n/plugin marketplace add Uraxii/dotai\n"
            f"/plugin install {name}@Uraxii\n```"
        )
    if on_harness(plugin, "codex"):
        blocks.append(
            "Codex CLI:\n\n```\ncodex plugin marketplace add Uraxii/dotai --ref main\n"
            f"codex plugin add {name}@uraxii\n```"
        )
    if on_harness(plugin, "copilot"):
        blocks.append(
            "Copilot CLI:\n\n```\ncopilot plugin marketplace add Uraxii/dotai\n"
            f"copilot plugin install {name}@Uraxii\n```"
        )
    if include_devin and "devin_manifest" in plugin:
        blocks.append(
            "Devin CLI:\n\n```\n"
            f"devin plugins install Uraxii/dotai#plugins/{name}\n```"
        )
    return "## Install\n\n" + "\n\n".join(blocks) + (
        "\n\nFor other harnesses, see the "
        f"[repository README]({REPOSITORY_URL}#install)."
    )


def source_section(path: str) -> str:
    return (
        "## Source\n\n"
        f"- Repository: [Uraxii/dotai]({REPOSITORY_URL})\n"
        f"- This directory: [`{path}`]({REPOSITORY_URL}/tree/main/{path})\n"
        f"- Issues: [{REPOSITORY_URL}/issues]({REPOSITORY_URL}/issues)\n"
        f"- Author: [{AUTHOR['name']}]({AUTHOR['url']})"
    )


GENERATED_NOTE = (
    "<!-- Generated by scripts/generate-plugin-manifests.py. "
    "Do not edit by hand. -->"
)
SUMMARY_NOTE = GENERATED_NOTE.replace(".py.", ".py from ../../skill-summaries.md.")


def plugin_readme(plugin: dict[str, object], root: Path) -> str:
    name = plugin["name"]
    parts = [GENERATED_NOTE, f"# {name}", str(plugin.get("long", plugin["description"]))]
    skills = skills_of(plugin, root)
    if skills:
        rows = "\n".join(
            f"| [`{s['name']}`](skills/{s['dir']}/README.md) | {s['description']} |"
            for s in skills
        )
        parts.append(f"## Skills\n\n| Skill | What it does |\n|---|---|\n{rows}")
    if plugin.get("hooks"):
        harnesses = ", ".join(f"`{h}`" for h in plugin["hooks"])
        location = "" if "devin" in plugin["hooks"] else " under `hooks/`"
        parts.append(
            f"## Hooks\n\nShips hooks{location} for {harnesses}. "
            "Plugin installation wires them."
        )
    parts += [install_section(plugin, include_devin=True), source_section(f"plugins/{name}")]
    return "\n\n".join(parts) + "\n"


def skill_summaries(plugin_root: Path, skills: list[dict[str, str]]) -> dict[str, str]:
    """Map each skill directory to its section of the plugin's skill-summaries.md.

    Empty when the plugin has no such file.
    """
    source = plugin_root / "skill-summaries.md"
    if not source.is_file():
        return {}
    parts = re.split(r"^## (.+)$", source.read_text(encoding="utf-8"), flags=re.MULTILINE)
    sections = {name.strip(): text.strip() for name, text in zip(parts[1::2], parts[2::2])}
    directories = [skill["dir"] for skill in skills]
    for directory in directories:
        if not sections.get(directory):
            raise SystemExit(f"{source} has no text for skill `{directory}`")
    for name in sections:
        if name not in directories:
            raise SystemExit(f"{source}: there is no skill named `{name}`")
    return sections


def summary_readme(plugin: dict[str, object], skill: dict[str, str], summary: str) -> str:
    command = f"/{plugin['name']}:{skill['name']}"
    if skill["user-invocable"] == "false":
        use = (
            "You do not run this skill yourself. The agent loads it when it fits "
            "the work, or when you ask for it by name. It is not in the Claude "
            "Code `/` menu."
        )
    elif skill["disable-model-invocation"] == "true":
        use = f"You must start this skill yourself. In Claude Code, run `{command}`."
    else:
        use = (
            "The agent starts this skill when it fits the work. In Claude Code, "
            f"you can also run `{command}`."
        )
    return "\n\n".join([
        SUMMARY_NOTE,
        f"# {skill['name']}",
        summary,
        *requirements_section(skill),
        f"## Use\n\n{use}",
        f"## Install\n\nThis skill comes with the full `{plugin['name']}` plugin, "
        "which also installs agents and hooks. See [Install](../../README.md#install).",
        f"## Credits\n\nAuthor: {skill['author']}. The agent instructions are in "
        "[SKILL.md](SKILL.md). [NOTICE.md](../../NOTICE.md) lists the sources and "
        "licenses of the ported parts.",
    ]) + "\n"


def requirements_section(skill: dict[str, str]) -> list[str]:
    return [f"## Requirements\n\n{skill['compatibility']}"] if skill["compatibility"] else []


def skill_readme(plugin: dict[str, object], skill: dict[str, str], summary: str = "") -> str:
    if summary:
        return summary_readme(plugin, skill, summary)
    path = f"plugins/{plugin['name']}/skills/{skill['dir']}"
    return "\n\n".join([
        GENERATED_NOTE,
        f"# {skill['name']}",
        skill["description"],
        f"Ships in the [`{plugin['name']}`](../../README.md) plugin of "
        f"[Uraxii/dotai]({REPOSITORY_URL}). The agent reads "
        "[SKILL.md](SKILL.md); this file is for people.",
        *requirements_section(skill),
        install_section(plugin),
        source_section(path),
    ]) + "\n"


def readme_files(root: Path) -> dict[Path, str]:
    files: dict[Path, str] = {}
    for plugin in PLUGINS:
        plugin_root = Path("plugins") / str(plugin["name"])
        if plugin["name"] not in HAND_WRITTEN_READMES:
            files[plugin_root / "README.md"] = plugin_readme(plugin, root)
        skills = skills_of(plugin, root)
        summaries = skill_summaries(root / plugin_root, skills)
        for skill in skills:
            files[plugin_root / "skills" / skill["dir"] / "README.md"] = skill_readme(
                plugin, skill, summaries.get(skill["dir"], "")
            )
    return files


def wanted_files(root: Path) -> dict[Path, str]:
    """Map every generated path to the exact text it should hold."""
    files: dict[Path, str] = {
        Path(".claude-plugin/marketplace.json"): render(claude_marketplace()),
        Path(".agents/plugins/marketplace.json"): render(agents_marketplace()),
        Path("README.md"): readme_with_plugin_table(root),
        **readme_files(root),
        **pstack_model_files(root),
    }
    for plugin in PLUGINS:
        if plugin is PSTACK:
            continue
        plugin_root = Path("plugins") / str(plugin["name"])
        files.update(agent_files(plugin, root))
        copilot = core_manifest(plugin)
        if "copilot" in plugin.get("agents", []):
            copilot["agents"] = "./agents/copilot/"
        if on_harness(plugin, "copilot"):
            if copilot_path := plugin.get("copilot_hook_path"):
                copilot["hooks"] = f"./{copilot_path}"
            elif "devin" in plugin.get("hooks", []):
                copilot["hooks"] = {}
            files[plugin_root / "plugin.json"] = render(copilot)
        files[plugin_root / ".claude-plugin/plugin.json"] = render(
            claude_manifest(plugin, root)
        )
        if "mcp_servers" in plugin:
            files[plugin_root / ".mcp.json"] = render(
                {"mcpServers": plugin["mcp_servers"]}
            )
        if on_harness(plugin, "codex"):
            files[plugin_root / ".codex-plugin/plugin.json"] = render(
                codex_manifest(plugin)
            )
        if "devin_manifest" in plugin:
            devin = {
                "name": plugin["name"],
                "version": version_of(plugin),
                **plugin["devin_manifest"],
            }
            files[plugin_root / ".devin-plugin/plugin.json"] = render(devin)
        if sources := plugin.get("devin_rule_sources"):
            sections = []
            for source in sources:
                try:
                    text = (root / plugin_root / source).read_text()
                except FileNotFoundError:
                    continue
                sections.append("\n".join(line.rstrip() for line in text.splitlines()).strip())
            if sections:
                files[plugin_root / "AGENTS.md"] = "\n\n".join([GENERATED_NOTE, *sections]) + "\n"
    return files


def stale_manifests(root: Path) -> list[Path]:
    """Return manifests on disk for a harness the plugin opted out of."""
    stale = []
    for plugin in PLUGINS:
        plugin_root = Path("plugins") / str(plugin["name"])
        for harness, manifest in (
            ("codex", ".codex-plugin/plugin.json"),
            ("copilot", "plugin.json"),
        ):
            if not on_harness(plugin, harness) and (root / plugin_root / manifest).is_file():
                stale.append(plugin_root / manifest)
    return stale


def stale_devin_rules(root: Path, files: dict[Path, str]) -> list[Path]:
    stale = []
    marker = GENERATED_NOTE.encode("utf-8")
    for plugin in PLUGINS:
        if not plugin.get("devin_rule_sources"):
            continue
        relative = Path("plugins") / str(plugin["name"]) / "AGENTS.md"
        rule = root / relative
        if relative in files or rule.is_symlink() or not rule.is_file():
            continue
        with rule.open("rb") as stream:
            if stream.read(len(marker)) == marker:
                stale.append(relative)
    return stale


def missing_hook_wiring(root: Path) -> list[Path]:
    """Return declared hook wiring paths that are absent from `root`."""
    missing = []
    for plugin in PLUGINS:
        plugin_root = Path("plugins") / str(plugin["name"])
        for harness in plugin.get("hooks", []):
            wiring = plugin_root / hook_wiring_paths(plugin)[str(harness)]
            if not (root / wiring).is_file():
                missing.append(wiring)
    return missing


def undeclared_hook_wiring(root: Path) -> list[Path]:
    """Return hook wiring paths on disk that their plugin does not declare."""
    undeclared = []
    for plugin in PLUGINS:
        if plugin is PSTACK:
            continue
        plugin_root = Path("plugins") / str(plugin["name"])
        declared_harnesses = plugin.get("hooks", [])
        for harness, relative_path in hook_wiring_paths(plugin).items():
            wiring = plugin_root / relative_path
            if (root / wiring).is_file() and harness not in declared_harnesses:
                undeclared.append(wiring)
    return undeclared


RELEASE_REFS = ("origin/main", "main")


def git(root: Path, *arguments: str) -> subprocess.CompletedProcess[str]:
    try:
        return subprocess.run(
            ["git", *arguments], cwd=root, capture_output=True, text=True
        )
    except FileNotFoundError:  # no git: behave as outside a repository
        return subprocess.CompletedProcess(["git"], 128, "", "")


def unversioned_skills(root: Path) -> list[str]:
    """Name each skill with no `metadata.version`, or that changed since the
    last release (the main branch) without a new one.

    Skills carry their own semver, separate from the plugin's. With no main
    branch to compare with (a copy of the tree, a shallow clone), only the
    missing-version part runs.
    """
    base = next(
        (ref for ref in RELEASE_REFS
         if git(root, "rev-parse", "--verify", "--quiet", ref).returncode == 0),
        None,
    )
    problems = []
    for skill_md in sorted((root / "plugins").glob("*/skills/*/SKILL.md")):
        relative = skill_md.relative_to(root)
        version = skill_frontmatter(skill_md.read_text(encoding="utf-8"), relative)["version"]
        if not version:
            problems.append(f"{relative}: add metadata.version (start at 1.0.0)")
            continue
        if base is None:
            continue
        released = git(root, "show", f"{base}:{relative.as_posix()}")
        if released.returncode != 0:
            continue  # new since the release
        unchanged = git(
            root, "diff", "--quiet", base, "--", str(relative.parent),
            f":(exclude){relative.parent.as_posix()}/README.md",
        )
        if unchanged.returncode == 0:
            continue
        if skill_frontmatter(released.stdout, relative)["version"] == version:
            problems.append(
                f"{relative}: changed since {base} but metadata.version is "
                f"still {version}; bump it"
            )
    return problems


def render(document: dict[str, object]) -> str:
    return json.dumps(document, indent=2, ensure_ascii=False) + "\n"


def drifted(files: dict[Path, str], root: Path) -> list[Path]:
    changed = []
    for relative, text in sorted(files.items()):
        absolute = root / relative
        if not absolute.is_file() or absolute.read_text() != text:
            changed.append(relative)
    return changed


def write(files: dict[Path, str], root: Path) -> list[Path]:
    changed = drifted(files, root)
    for relative in changed:
        absolute = root / relative
        absolute.parent.mkdir(parents=True, exist_ok=True)
        absolute.write_text(files[relative])
    return changed


def main(arguments: list[str] | None = None, root: Path = REPOSITORY_ROOT) -> int:
    """Generate into `root`, which the tests point at a copy of the tree.

    The output root used to be the module constant, so calling this script
    at all rewrote the checkout it lives in. A test exercising write mode
    then overwrote whatever the person running it had not committed yet.
    """
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument(
        "--check",
        action="store_true",
        help="exit 2 if regenerating would change a file, and name the files",
    )
    options = parser.parse_args(arguments)
    files = wanted_files(root)
    stale_rules = stale_devin_rules(root, files)

    if options.check:
        changed = drifted(files, root)
        missing_wiring = missing_hook_wiring(root)
        undeclared_wiring = undeclared_hook_wiring(root)
        stale = stale_manifests(root)
        versions = unversioned_skills(root)
        if not (changed or missing_wiring or undeclared_wiring or stale or stale_rules or versions):
            print(f"{len(files)} generated files are up to date.")
            return 0
        if changed:
            print("These generated files do not match generate-plugin-manifests.py:")
            for relative in changed:
                print(f"  {relative}")
            print(
                "Edit PLUGINS in the generator, plugins/pstack/models.json, or "
                "the plugin's agent-roles/ and rerun it, never the file itself."
            )
        if missing_wiring:
            print("These declared plugin hook wiring files are missing:")
            for relative in missing_wiring:
                print(f"  {relative}")
        if undeclared_wiring:
            print("These plugin hook wiring files are undeclared:")
            for relative in undeclared_wiring:
                print(f"  {relative}")
        if stale:
            print("These manifests are for a harness the plugin opted out of; delete them:")
            for relative in stale:
                print(f"  {relative}")
        if stale_rules:
            print("These generated Devin rules have no instruction sources; regenerate to remove them:")
            for relative in stale_rules:
                print(f"  {relative}")
        if versions:
            print("These skills need a metadata.version change:")
            for problem in versions:
                print(f"  {problem}")
        return 2

    changed = write(files, root)
    for relative in changed:
        print(f"wrote {relative}")
    for relative in stale_rules:
        (root / relative).unlink()
        print(f"removed {relative}")
    print(f"{len(files)} generated files, {len(changed)} rewritten.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
