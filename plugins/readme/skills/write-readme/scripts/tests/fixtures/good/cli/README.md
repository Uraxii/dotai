# fdiff

[![CI](https://github.com/example/fdiff/actions/workflows/ci.yml/badge.svg)](https://github.com/example/fdiff/actions/workflows/ci.yml)

Shows the changed lines between two text files, with word highlights.

## Install

```sh
npm install --global fdiff
```

## Usage

```console
$ fdiff old.txt new.txt
3c3
< color: red
> color: blue
```

### CLI

```text
fdiff [--context N] OLD NEW
```

Run `fdiff --help` for every flag.

## Contributing

Ask questions in [discussions](https://github.com/example/fdiff/discussions).
Run the tests with `npm test` before you open a pull request.

## License

[MIT](LICENSE)
