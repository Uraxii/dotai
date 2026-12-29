# Example: library README

A small Python library. It shows a one-paragraph tagline, code before long
prose, a short API section in the README, and License last. The project is
invented. Use the shape, not the words.

````markdown
# globwatch

[![CI](https://github.com/example/globwatch/actions/workflows/ci.yml/badge.svg)](https://github.com/example/globwatch/actions/workflows/ci.yml)
[![PyPI](https://img.shields.io/pypi/v/globwatch)](https://pypi.org/project/globwatch/)

Watches a directory tree and calls your function when a file that matches a
glob pattern changes. It uses the native file events of each platform, so it
does not poll.

```python
from globwatch import watch

for change in watch("src", "**/*.py"):
    print(change.kind, change.path)
```

```console
modified src/app/models.py
created src/app/views.py
```

## Install

```sh
pip install globwatch
```

It needs Python 3.10 or later. It has no other dependencies.

## Usage

Pass a root directory and one or more patterns. `watch` yields one `Change`
for each event. Stop it with Ctrl+C, or break out of the loop.

```python
from globwatch import watch

for change in watch(".", "*.md", "docs/**/*.rst", debounce=0.2):
    rebuild_docs(change.path)
```

`debounce` joins events that come within 0.2 seconds into one change.

## API

### `watch(root, *patterns, debounce=0.1, ignore=())`

Yields `Change` objects. `ignore` takes patterns to skip, such as `.git/**`.

### `Change`

- `kind`: `"created"`, `"modified"`, or `"deleted"`.
- `path`: the path relative to `root`.

## Limitations

It does not follow symbolic links. On network drives, the operating system
may not send file events, so changes can be missed.

## Related

- watchdog: a full file-event library with more event types.
- entr: a command-line tool that runs a command when files change.

## Contributing

Report bugs and ask questions in the [issue tracker](https://github.com/example/globwatch/issues).
To set up a development copy, read [CONTRIBUTING.md](CONTRIBUTING.md).

## License

MIT. See [LICENSE](LICENSE).
````
