// Finds the comments in GDScript function bodies.

// A comment is in the pattern too, so a quote in a comment does not start a string.
const STRING_OR_COMMENT = /("""(?:\\[\s\S]|[\s\S])*?(?:"""|$)|'''(?:\\[\s\S]|[\s\S])*?(?:'''|$)|"(?:\\.|[^"\\\n])*"|'(?:\\.|[^'\\\n])*')|#.*/g;
const FUNCTION_HEADER = /\bfunc\b[\s\w]*\(.*\)\s*(->[^:=]*)?:$/;
// A property accessor starts its line, or follows the `:` of the line of its `var`.
const ACCESSOR = String.raw`(?:^|\bvar\s+\w+\b.*:\s*)(?:get(?:\s*\(\s*\)(?:\s*->[^:=]*)?)?|set\s*\([^()]*\))\s*:`;
const ACCESSOR_HEADER = new RegExp(`${ACCESSOR}$`);
// A `func` with its body on the line of its header.
const HAS_FUNCTION = /\bfunc\b/;
const BODY_AFTER_COLON = /\)\s*(->[^:=]*)?:\s*[^\s\\]/;
// A property accessor with its body on the line of its header.
const ACCESSOR_WITH_BODY = new RegExp(String.raw`${ACCESSOR}\s*[^\s\\]`);
const PERMITTED_OWN_LINE = /^#@/;
const PERMITTED_ANYWHERE = /^#\s*TODO\b/;

/** Removes the text of each string. The lines that a string spans become one continued line. */
const withoutStrings = (text) => text.replace(STRING_OR_COMMENT, (match, string) => (
  string ? `0${'\\\n'.repeat(string.split('\n').length - 1)}` : match
));

const bracketChange = (code) => (code.match(/[([{]/g)?.length ?? 0) - (code.match(/[)\]}]/g)?.length ?? 0);

/** Gives the numbers, from 1, of the lines with a comment that is in a function body. */
export function bodyCommentLines(text) {
  const found = [];
  let dedented = []; // comments that are in a body only if a later line of that body follows
  const bodies = []; // each open body as `{ indent, depth }`, the innermost last
  let depth = 0;
  let continued = false;
  let statement = { indent: 0, functionIndent: 0, code: '' };
  for (const [index, line] of withoutStrings(text).split(/\r?\n/).entries()) {
    const indent = line.length - line.trimStart().length;
    const hash = line.indexOf('#');
    const code = (hash < 0 ? line : line.slice(0, hash)).trim();
    const comment = hash < 0 ? '' : line.slice(hash);
    // Inside brackets, a lambda body has statements of its own.
    if (code && !continued && depth <= (bodies.at(-1)?.depth ?? 0)) {
      while (bodies.at(-1)?.indent >= indent) bodies.pop();
      statement = { indent, functionIndent: indent, code: '' };
    }
    const position = code ? statement.indent : indent;
    const permitted = PERMITTED_ANYWHERE.test(comment) || (!code && PERMITTED_OWN_LINE.test(comment));
    if (comment && !permitted) {
      // Inside brackets, `get:` is a key of a dictionary.
      const oneLine = code && ((BODY_AFTER_COLON.test(code) && HAS_FUNCTION.test(`${statement.code} ${code}`))
        || (!depth && ACCESSOR_WITH_BODY.test(code)));
      if (oneLine || bodies.some((body) => position > body.indent)) found.push(index + 1);
      else if (!code && bodies.length) dedented.push(index + 1);
    }
    if (!code) continue;
    // The bodies that this line closed are gone. A body that is left goes on after the comments.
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
