# Example: hub README

A large tool with many topics. The README keeps Install and Usage complete,
then gives each topic a short H2 with one paragraph and a link to
`docs/<topic>.md`. The project is invented. Use the shape, not the words.

````markdown
# shipver

[![CI](https://github.com/example/shipver/actions/workflows/ci.yml/badge.svg)](https://github.com/example/shipver/actions/workflows/ci.yml)
[![npm](https://img.shields.io/npm/v/shipver)](https://www.npmjs.com/package/shipver)

Bumps the version, writes the changelog, tags the commit, and publishes the
package in one command. Plugins add support for other registries and
release hosts.

## Install

```sh
npm install --save-dev shipver
```

## Usage

Run it from a clean working tree on the release branch:

```console
$ npx shipver
? Select the next version: 2.4.0 (minor)
✔ Wrote CHANGELOG.md
✔ Tagged v2.4.0
✔ Published shipver@2.4.0
```

Use `--dry-run` to see each step without a change.

## Configuration

Put options in `.shipver.json` or under `shipver` in `package.json`. Each
option has a default, so an empty file works. Read the
[configuration guide](docs/configuration.md) for all options.

## Changelog

shipver writes the changelog from commit messages that follow Conventional
Commits. To use your own template, read [docs/changelog.md](docs/changelog.md).

## CI mode

With `--ci`, shipver asks no questions and fails on the first error. Read
[docs/ci.md](docs/ci.md) for the token setup on each CI host.

## Plugins

Plugins add registries and release hosts. Read [docs/plugins.md](docs/plugins.md)
for the plugin list and the plugin API.

## Troubleshooting

Run with `--verbose` to print each command. Read
[docs/troubleshooting.md](docs/troubleshooting.md) for common errors and
their fixes.

## Contributing

Ask questions in [Discussions](https://github.com/example/shipver/discussions).
Read [CONTRIBUTING.md](CONTRIBUTING.md) for the build and test steps, and
[ARCHITECTURE.md](ARCHITECTURE.md) to find your way in the code.

## License

MIT. See [LICENSE](LICENSE).
````
