const STRING_OR_COMMENT = /("""(?:\\[\s\S]|[\s\S])*?(?:"""|$)|'''(?:\\[\s\S]|[\s\S])*?(?:'''|$)|"(?:\\.|[^"\\\n])*"|'(?:\\.|[^'\\\n])*')|#.*/g;
const FUNCTION_HEADER = /\bfunc\b[\s\w]*\(.*\)\s*(->[^:=]*)?:$/;
const ACCESSOR = String.raw`(?:^|\bvar\s+\w+\b.*:\s*)(?:get(?:\s*\(\s*\)(?:\s*->[^:=]*)?)?|set\s*\([^()]*\))\s*:`;
const ACCESSOR_HEADER = new RegExp(`${ACCESSOR}$`);
const HAS_FUNCTION = /\bfunc\b/;
const BODY_AFTER_COLON = /\)\s*(->[^:=]*)?:\s*[^\s\\]/;
const ACCESSOR_WITH_BODY = new RegExp(String.raw`${ACCESSOR}\s*[^\s\\]`);
const PERMITTED_OWN_LINE = /^#@/;

const withoutStrings = (text) => text.replace(STRING_OR_COMMENT, (match, string) => (
  string ? `0${'\\\n'.repeat(string.split('\n').length - 1)}` : match
));

const bracketChange = (code) => (code.match(/[([{]/g)?.length ?? 0) - (code.match(/[)\]}]/g)?.length ?? 0);

/** Gives the numbers, from 1, of the lines with a comment that is in a function body. */
export function bodyCommentLines(text) {
  const found = [];
  let dedented = [];
  const bodies = [];
  let depth = 0;
  let continued = false;
  let statement = { indent: 0, functionIndent: 0, code: '' };
  for (const [index, line] of withoutStrings(text).split(/\r?\n/).entries()) {
    const indent = line.length - line.trimStart().length;
    const hash = line.indexOf('#');
    const code = (hash < 0 ? line : line.slice(0, hash)).trim();
    const comment = hash < 0 ? '' : line.slice(hash);
    if (code && !continued && depth <= (bodies.at(-1)?.depth ?? 0)) {
      while (bodies.at(-1)?.indent >= indent) bodies.pop();
      statement = { indent, functionIndent: indent, code: '' };
    }
    const position = code ? statement.indent : indent;
    const permitted = !code && PERMITTED_OWN_LINE.test(comment);
    if (comment && !permitted) {
      const oneLine = code && ((BODY_AFTER_COLON.test(code) && HAS_FUNCTION.test(`${statement.code} ${code}`))
        || (!depth && ACCESSOR_WITH_BODY.test(code)));
      if (oneLine || bodies.some((body) => position > body.indent)) found.push(index + 1);
      else if (!code && bodies.length) dedented.push(index + 1);
    }
    if (!code) continue;
    if (bodies.length) found.push(...dedented);
    dedented = [];

    continued = code.endsWith('\\');
    depth += bracketChange(code);
    while (bodies.at(-1)?.depth > depth) bodies.pop();
    if (HAS_FUNCTION.test(code)) statement.functionIndent = indent;
    statement.code += ` ${code}`;
    const header = statement.code.trim();
    if (code.endsWith(':') && (FUNCTION_HEADER.test(header) || ACCESSOR_HEADER.test(header))) {
      bodies.push({ indent: statement.functionIndent, depth });
      statement.code = '';
    }
  }
  return found.sort((a, b) => a - b);
}
