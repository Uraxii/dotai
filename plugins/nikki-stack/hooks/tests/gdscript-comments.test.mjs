import assert from 'node:assert/strict';
import { test } from 'node:test';
import { bodyCommentLines } from '../code-quality/gdscript-comments.mjs';

const script = (...lines) => lines.join('\n');

const FOUND = [
  ['own-line and trailing comments in a body', script('func a():', '\t# one', '\tvar x = 1 # two', '\t## three', '\treturn x'), [2, 3, 4]],
  ['a method of an inner class', script('class Inner:', '\tstatic func a() -> Array[int]:', '\t\t# one', '\t\treturn []'), [3]],
  ['a lambda assigned in a body', script('func a():', '\tvar f = func(x):', '\t\t# one', '\t\treturn x'), [3]],
  ['a lambda at class level', script('var f = func():', '\t# one', '\tpass'), [2]],
  ['a lambda in the arguments of a call', script('signal_a.connect(func():', '\t# one', '\tpass # two', ')', '# not in a body'), [2, 3]],
  ['a signature on many lines', script('func a(', '\t\tvalue: int,', '\t\tother := ")") -> void:', '\t# one', '\tpass'), [4]],
  ['get and set', script('var x: int:', '\tget:', '\t\t# one', '\t\treturn x', '\tset(value):', '\t\tx = value # two'), [3, 6]],
  ['a comment after a string on many lines', script('func a():', '\tvar s = """', '# text', '""" # one', '\t# two'), [4, 5]],
  ['a comment after a line that continues', script('func a():', '\tvar x = 1 + \\', '2', '\t# one'), [4]],
  ['a comment dedented in the middle of a body', script('func a():', '\tvar x = 1', '# one', '', '# two', '\treturn x'), [3, 5]],
  ['a comment at the `func` level in the middle of a method', script('class B:', '\tfunc a():', '\t\tvar x = 1', '\t# one', '\t\treturn x'), [4]],
  ['a dedented comment before a line that continues', script('func a():', '\tvar x = [', '# one', '\t\t1]'), [3]],
  ['a trailing comment on a one-line `func`', script('func a(): pass # one', 'static func b(x := 1) -> int: return x # two', 'func c(', '\t\tx): return x # three'), [1, 2, 4]],
  ['CRLF line ends', 'func a():\r\n\t# one\r\n\tpass\r\n', [2]],
];
for (const [name, text, lines] of FOUND) {
  test(`finds ${name}`, () => assert.deepEqual(bodyCommentLines(text), lines));
}

// Each case has one body comment on its last line, so an empty result cannot pass.
const PERMITTED = [
  ['a `#@` line and a `# TODO`', ['func a():', '\t#@warning_ignore', '\t# TODO: write this', '\tpass']],
  ['a # in a string', ['func a():', '\tvar color = "#fff"', "\tvar other = '\\'#'", '\tpass']],
  ['a # in a triple-quoted string', ['func a():', '\tvar s = """', '\t# text', '\t"""', "\tvar t = '''#'''"]],
  ['a signature comment', ['func a( # first', '\t\tvalue, # second', '\t\tother): # third', '\tpass']],
  ['comments between two functions', ['func a():', '\tpass', '# between', 'func b():', '\tpass', 'var x = 1', 'class C:', '\tfunc c():', '\t\tpass', '\t# between methods', '\tfunc d():', '\t\tpass']],
  ['a comment after a one-line lambda is closed', ['func a(): pass', '# doc', 'var x = 1 # value']],
  ['class-level comments and arrays', ['# header', '## Doc.', 'var list = [', '\t# item', '\t1, # item', ']', 'class B:', '\t## Doc.', '\tvar y = 2', 'func a():', '\tpass', '', '## Doc.', 'func b():', '\tpass']],
];
for (const [name, lines] of PERMITTED) {
  test(`permits ${name}`, () => {
    assert.deepEqual(bodyCommentLines(script(...lines, 'func last():', '\tpass # found')), [lines.length + 2]);
  });
}
