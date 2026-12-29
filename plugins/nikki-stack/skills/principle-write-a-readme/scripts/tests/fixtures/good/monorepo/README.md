# toolbelt

Small shell utilities for build scripts, published as separate packages.

## Packages

| Package | What it does |
|---|---|
| [retry](packages/retry) | Reruns a command until it succeeds. |
| [stamp](packages/stamp) | Writes the build time into a file. |

## Install

Install one package:

```sh
pnpm add @toolbelt/retry
```

## Usage

```js
import { retry } from "@toolbelt/retry";

await retry(() => fetch(url), { times: 3 });
```

## Contributing

Run `pnpm test` from the root. Ask in the
[issue tracker](https://github.com/example/toolbelt/issues).

## License

[MIT](LICENSE)
