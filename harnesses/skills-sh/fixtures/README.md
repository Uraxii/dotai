# skills.sh fixtures

No payload fixtures. The skills CLI installs skills only. It has no hooks.

## Live check (2026-12-09, linux-x64, skills 1.10.1)

```sh
npm install --prefix sk skills@1.10.1
B=$PWD/sk/node_modules/.bin/skills
export HOME=<tmp> DISABLE_TELEMETRY=1
cd <proj> && git init
$B add Uraxii/dotai/plugins/pstack --list
# Found 61 skills ... poteto-mode
$B add Uraxii/dotai/plugins/pstack -s poteto-mode -a cursor -y
# universal: Cursor
```

Result on disk:

```text
./.agents/skills/poteto-mode    (directory)
```

`DISABLE_TELEMETRY=1` also skips the skills.sh security audit check. So the audit result for dotai skills was not seen.

## Not done

Cursor and Gemini CLI were not installed. Their reading of `.agents/skills` is not checked. No Windows run was done.
