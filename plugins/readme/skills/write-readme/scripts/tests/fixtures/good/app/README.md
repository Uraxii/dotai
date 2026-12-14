# tasktrack

![Task board with three columns of cards](docs/board.png)

Tracks team tasks on a shared board in the browser.

## Install

Start the app and its database with Docker Compose:

```sh
docker compose up
```

## Usage

Open http://localhost:8080 and create a board. Set the port in `.env`:

```ini
PORT=8080
```

## Development

```sh
npm test
```

See [CONTRIBUTING.md](CONTRIBUTING.md). Report bugs in the
[issue tracker](https://github.com/example/tasktrack/issues).

## License

[Apache-2.0](LICENSE)
