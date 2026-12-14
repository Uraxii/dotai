# Example: CLI README

A small command-line tool. It shows a demo before the first H2, one install
command first, a CLI subsection with real `--help` output, and a known
problem in its own section. The project is invented. Use the shape, not the
words.

````markdown
# fdiff

Compares two text files and shows only the changed lines, with word-level
highlights. It reads files of any size in a stream, so it does not load
them into memory.

![Terminal: fdiff compares two config files and shows two changed lines](docs/demo.gif)

## Install

```sh
brew install fdiff
```

On other platforms, download a binary from the
[releases page](https://github.com/example/fdiff/releases), or build it:

```sh
cargo install fdiff
```

## Usage

Compare two files:

```console
$ fdiff old.conf new.conf
12  - port = 8080
12  + port = 9090
```

Use `--context 2` to show 2 unchanged lines around each change.

### CLI

```console
$ fdiff --help
Usage: fdiff [OPTIONS] <OLD> <NEW>

Options:
  -c, --context <N>  Unchanged lines to show around each change [default: 0]
      --no-color     Do not color the output
  -h, --help         Print help
```

Exit status: 0 when the files are the same, 1 when they differ, 2 on error.

## Configuration

fdiff reads `~/.config/fdiff/config.toml`. Command-line options override
the file. Set `NO_COLOR=1` to turn off color.

## Known issues

On Windows, the old console does not show colors. Use Windows Terminal, or
pass `--no-color`.

## Contributing

Ask questions and report bugs in the
[issue tracker](https://github.com/example/fdiff/issues). Run the tests with
`cargo test`. Read [CONTRIBUTING.md](CONTRIBUTING.md) before you open a pull
request.

## License

Apache-2.0. See [LICENSE](LICENSE).
````
