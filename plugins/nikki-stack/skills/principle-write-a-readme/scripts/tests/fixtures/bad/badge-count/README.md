# demo

[![b0](https://img.shields.io/badge/b-0-blue)](https://example.com/0)
[![b1](https://img.shields.io/badge/b-1-blue)](https://example.com/1)
[![b2](https://img.shields.io/badge/b-2-blue)](https://example.com/2)
[![b3](https://img.shields.io/badge/b-3-blue)](https://example.com/3)
[![b4](https://img.shields.io/badge/b-4-blue)](https://example.com/4)
[![b5](https://img.shields.io/badge/b-5-blue)](https://example.com/5)
[![b6](https://img.shields.io/badge/b-6-blue)](https://example.com/6)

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

## Contributing

Report bugs and ask questions in the
[issue tracker](https://github.com/example/demo/issues).

## License

[MIT](LICENSE)
