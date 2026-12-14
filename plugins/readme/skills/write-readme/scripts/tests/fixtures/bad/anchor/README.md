# demo

Parses CSV files into typed rows.

## Install

```sh
pip install demo
```

## Usage

Read a file and get one typed row per line:

```python
import demo

rows = demo.read("data.csv")
print(rows[0].name)
```

## Configuration

See [the license](#licence) before you ship rows.

## Contributing

Report bugs and ask questions in the
[issue tracker](https://github.com/example/demo/issues).

## License

[MIT](LICENSE)
