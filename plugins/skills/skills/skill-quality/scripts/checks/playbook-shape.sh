#!/bin/bash
# Checks each file whose closed frontmatter has `shape: playbook` or
# `shape: router`, at the top level or under `metadata:`. Other files are
# skipped. references/playbook-building-blocks.md states the same rules.
# - playbook: fails with no Reply label. Warns with no stop predicate, on a
#   loop with no limit, and on more than 10 top-level numbered steps.
# - router: fails with no Default label, and on a list item that links to a
#   .md file that does not exist.

. "${BASH_SOURCE[0]%/*}/../lib.sh" "$@"

shape_of() {
  awk '{ sub(/\r$/, "") } NR == 1 { if (!/^---$/) exit; next } /^---$/ { closed = 1; exit }
    /^[^ \t]/ { meta = /^metadata:/ }
    found == "" && (/^shape:/ || meta && /^[ \t]+shape:/) {
      sub(/^[ \t]*shape:[ \t]*/, ""); sub(/[ \t]+#.*/, ""); gsub(/["'\'' \t]/, ""); found = tolower($0) }
    END { if (closed) print found }' "$1"
}

# True when a line of the text on standard input starts with the label: after
# optional blockquote markers and an optional list or heading marker, in
# optional bold, with a colon inside or outside the bold. A label with no
# colon must end its line.
has_label() {
  grep -qiE "^[[:space:]]*(>[[:space:]]*)*(([-*+]|[0-9]+[.)])[[:space:]]+|#{1,6}[[:space:]]+)?(\*\*|__)?($1)(\*\*|__)?(:|[[:space:]]*$)"
}

# LINE<TAB>TEXT for each list item or paragraph of FILE, with its wrapped
# lines joined. Headings are left out.
items() {
  prose "$1" | awk '
    function flush() { if (text != "") print start "\t" text; text = "" }
    { body = $0; sub(/^[^\t]*\t/, "", body) }
    body ~ /^[ \t]*$/ || body ~ /^[ \t]*#/ { flush(); next }
    text == "" || body ~ /^[ \t]*([-*+]|[0-9]+[.)])[ \t]/ { flush(); start = $0; sub(/\t.*/, "", start); text = body; next }
    { sub(/^[ \t]+/, "", body); text = text " " body }
    END { flush() }'
}

step_count() {
  awk '
    { sub(/\r$/, "") }
    NR == 1 && /^---$/ { front = 1; next }
    front { if (/^---$/) front = 0; next }
    /^[ \t]*$/ { blank = 1; next }
    {
      gap = blank; blank = 0
      match($0, /^ */); indent = RLENGTH
      body = substr($0, indent + 1)
    }
    fence != "" {
      if (indent <= 3 && match(body, /^(```+|~~~+)/) &&
          substr(body, 1, length(fence)) == fence && substr(body, RLENGTH + 1) ~ /^[ \t]*$/)
        fence = ""
      next
    }
    indent > 3 || body ~ /^\t/ || (child_column && indent >= child_column) { next }
    match(body, /^(```+|~~~+)/) { fence = substr(body, 1, RLENGTH); child_column = 0; next }
    match(body, /^([-*+]|[0-9]+[.)])([ \t]+|$)/) {
      width = RLENGTH
      marker = substr(body, 1, width); sub(/[ \t]+$/, "", marker)
      padding = width - length(marker)
      child_column = indent + length(marker) + (padding >= 1 && padding <= 4 ? padding : 1)
      if (marker ~ /^[0-9]/ && length(marker) <= 10 && substr(body, width + 1) != "") steps++
      next
    }
    gap || body ~ /^(#{1,6}([ \t]|$)|>)/ { child_column = 0 }
    END { print steps + 0 }' "$1"
}

stop_words='stop|stops|done|exit|exits|finish|finished|complete|completed|end|ends'
loop_words='repeat|retry|retries|loop|iterate|go back|keep trying'
count='([0-9]+|<[^>]+>|one|two|three|four|five|six|seven|eight|nine|ten)'
limit="(at most|no more than|up to|max|maximum|maximum of) $count([^a-z]|$)|(^|[^a-z])$count (times|rounds|tries|attempts)"
limit="$limit|(^|[^a-z])(once|twice)([[:space:]]+(more|again))?[[:space:]]*([.,;:)]|$)"
# "until" alone is a loop, except after a negation in the same clause (a
# gate: "do not merge until the review passes") or before a step (a hold:
# "keep it until step 6").
# shortcut: a loop after a negation or before a step is missed ("never skip a
# test, and run it until it passes", "poll until step 4 succeeds"); a WARN that
# fires on gates and holds is worse. Upgrade if real playbooks hide loops so.
not_loop_until="(^|[^a-z])(do not|don't|don’t|never|must not)[^a-z].*until([^a-z]|$)|until (step|steps) $count"
list_item='^[[:space:]]*([-*+]|[0-9]+[.)])[[:space:]]'

# until_loop: true when a clause of the text on standard input has an "until"
# that is a loop. Clauses end at a semicolon or the end of a sentence; a dot
# inside a word, as in README.md, ends nothing.
until_loop() {
  awk '{ gsub(/;|[.!?]([ \t]|$)/, "\n"); print }' |
    grep -iE "(^|[^a-z-])until([^a-z-]|$)" | grep -viE "$not_loop_until" | grep -q .
}

# SKILL.md and every other .md file at any depth in the skill directory, so a
# playbook beside SKILL.md is checked too. It covers refs, each file once.
# -H follows the skill directory when it is a link; -type f lists no link
# inside it, so no link leads out. .git, node_modules and a nested skill (a
# folder with its own SKILL.md) are not part of this skill.
mds=() nested=()
while IFS= read -r file; do
  mds+=("$file")
  case $file in */SKILL.md) [ "$file" = "$skill" ] || nested+=("${file%SKILL.md}") ;; esac
done < <(find -H "$dir" \( -name .git -o -name node_modules \) -prune -o -type f -name '*.md' -print 2>/dev/null | LC_ALL=C sort)
files=("$skill")
for file in ${mds[@]+"${mds[@]}"}; do
  [ "$file" = "$skill" ] && continue
  for inner in ${nested[@]+"${nested[@]}"}; do
    case $file in "$inner"*) continue 2 ;; esac
  done
  files+=("$file")
done

for file in "${files[@]}"; do
  [ -f "$file" ] || continue
  shape=$(shape_of "$file")
  [ -n "$shape" ] || continue
  text=$(prose "$file" | cut -f2-)
  case $shape in
    playbook)
      has_label reply <<<"$text" ||
        fail "$file" "playbook has no Reply label" "end with '**Reply:** <items>.'"
      tr '\n' ' ' <<<"$text" | sed -E 's/\*\*|__//g' |
        grep -qiE "(^|[^a-z])($stop_words)[[:space:]]+(when|if|once|after)([^a-z]|$)" ||
        warn "$file" "playbook has no stop predicate" "add 'Done when <check>.'"
      steps=$(step_count "$file")
      [ "$steps" -le 10 ] || warn "$file" "playbook has $steps steps, over 10" "split it, or move detail to a reference"
      while IFS=$'\t' read -r line body; do
        body=$(sed -E 's/"[^"]*"//g' <<<"$body") # quoted user words are not steps
        # A hyphen joins a name such as diagnose-loop, which is not a loop.
        # "at least once" and "all at once" set no limit.
        { grep -qiE "(^|[^a-z-])($loop_words)([^a-z-]|$)" <<<"$body" || until_loop <<<"$body"; } &&
          ! sed -E 's/[Aa][Tt] [Ll][Ee][Aa][Ss][Tt] [Oo][Nn][Cc][Ee]|[Aa][Ll][Ll] [Aa][Tt] [Oo][Nn][Cc][Ee]//g' <<<"$body" | grep -qiE "$limit" &&
          warn "$file" "line $line has a loop with no limit" "add 'at most <N> times', and the route after the limit"
      done < <(items "$file")
      ;;
    router)
      has_label 'default( route)?' <<<"$text" ||
        fail "$file" "router has no Default label" "add 'Default: <route for a request that matches no route>.'"
      while IFS=$'\t' read -r line body; do
        [[ "$body" =~ $list_item ]] || continue
        while IFS= read -r target; do
          [ -n "$(resolve "$file" "$target")" ] ||
            fail "$file" "line $line routes to $target, which does not exist" "fix the path, or add the procedure file"
        done < <(text_targets <<<"$body" | grep -E '\.md$')
      done < <(items "$file")
      ;;
    *) warn "$file" "shape '$shape' is not playbook or router" "use 'shape: playbook' or 'shape: router'" ;;
  esac
done
finish
