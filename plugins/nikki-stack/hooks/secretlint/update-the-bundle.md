# Update the copy of secretlint

`secretlint.bundle.mjs` is built from `bundle-entry.mjs`. `no-debug-output.mjs` replaces the `debug` package. To update, change the versions below, then run these commands from this folder:

```sh
here=$PWD
build=$(mktemp -d)
cp bundle-entry.mjs no-debug-output.mjs "$build"
cd "$build"
npm install --ignore-scripts --save-exact @secretlint/core@15.5.0 \
  @secretlint/secretlint-rule-preset-recommend@13.1.0 esbuild@0.28.2 \
  lodash.sortby@4.7.0 lodash.uniq@4.5.0 lodash.uniqwith@4.5.0 escape-string-regexp@4.0.0
npx --no-install esbuild bundle-entry.mjs --bundle --platform=node --format=esm \
  --alias:debug=./no-debug-output.mjs --outfile="$here/secretlint.bundle.mjs"
for name in @secretlint/core @secretlint/profiler @secretlint/secretlint-rule-preset-recommend \
  @textlint/regexp-string-matcher boundary escape-string-regexp lodash.sortby lodash.uniq \
  lodash.uniqwith picomatch structured-source; do
  for file in node_modules/$name/LICENSE* node_modules/$name/license; do
    [ -f "$file" ] || continue
    printf '\n===== %s: %s =====\n\n' "$name" "${file##*/}"
    cat "$file"
  done
done > "$here/licenses-of-bundled-packages.txt"
cd "$here"
```

The preset has its own copy of the `lodash` packages and of `escape-string-regexp`. They are installed here only for their license texts. After an update, look in the bundle for a package that is new (the `// node_modules/` lines and the license comments), add it to the list and to `NOTICE.md`, and run the hook tests.
