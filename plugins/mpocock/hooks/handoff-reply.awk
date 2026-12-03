# The JSON and header side of handoff-reply.sh. Load after hook-json.awk,
# with LC_ALL=C and JSON_MODE empty.
#
# MODE=payload reads the hook input on stdin, with HARNESS set to claude,
# codex, copilot or devin. It prints the cwd, then each path the edit names,
# one per line. A path that holds a newline is left out.
#
# MODE=header reads a handoff file and prints its title, then its
# next_session_name, each on one line of at most 120 characters. A missing
# value prints as an empty line.

BEGIN {
  if (ENVIRON["MODE"] == "payload") {
    while ((getline line) > 0) text = text line "\n"
    if (!jparse(text) || JT[""] != "object") exit 1
    harness = ENVIRON["HARNESS"]
    print one_line(jget("/cwd"))
    if (harness == "copilot") {
      # shortcut: Copilot does not document the toolArgs path key, so path and
      # then file_path are guessed; fix this when a real payload is logged.
      base = "/toolArgs"
      if (JT[base] == "string") {
        if (!jparse(jdecode(JR[base])) || JT[""] != "object") exit 0
        base = ""
      } else if (JT[base] != "object") exit 0
      print_path(first_string(base "/path", base "/file_path"))
      exit 0
    }
    if (harness == "devin") {
      # shortcut: Devin does not document its tool_input keys, so file_path,
      # path and the Codex patch key are guessed; fix this when a real
      # payload is logged.
      print_path(first_string("/tool_input/file_path", "/tool_input/path"))
    } else if (harness == "claude") print_path(jget("/tool_input/file_path"))
    if (harness == "codex" || harness == "devin") patch_paths(jget("/tool_input/command"))
    exit 0
  }
}

ENVIRON["MODE"] == "header" {
  sub(/\r$/, "")
  if (FNR == 1) {
    if ($0 != "---") exit
    next
  }
  if ($0 == "---") exit
  if (match($0, /^(title|next_session_name):/)) VALUES[substr($0, 1, RLENGTH - 1)] = yaml_scalar(substr($0, RLENGTH + 1))
}

END {
  if (ENVIRON["MODE"] != "header") exit
  print shown(VALUES["title"])
  print shown(VALUES["next_session_name"])
}

function first_string(first, second) {
  return JT[first] == "string" && JR[first] != "" ? jget(first) : jget(second)
}

function print_path(path) {
  if (path != "" && !index(path, "\n")) print path
}

# The file paths in the headers of an apply_patch text.
function patch_paths(patch,    lines, n, i) {
  n = split(patch, lines, "\n")
  for (i = 1; i <= n; i++) {
    sub(/\r$/, "", lines[i])
    if (match(lines[i], /^\*\*\* (Add File|Update File|Move to): /)) print_path(substr(lines[i], RLENGTH + 1))
  }
}

function one_line(s) {
  return index(s, "\n") ? "" : s
}

# A YAML scalar on one line: a double-quoted value decodes its escapes as
# JSON does, and a single-quoted value turns '' into '.
function yaml_scalar(raw) {
  gsub(/^[ \t]+|[ \t]+$/, "", raw)
  if (raw ~ /^".*"$/ && length(raw) > 1) return jdecode(substr(raw, 2, length(raw) - 2))
  if (raw ~ /^'.*'$/ && length(raw) > 1) {
    raw = substr(raw, 2, length(raw) - 2)
    gsub(/''/, "'", raw)
  }
  return raw
}

# The value as the reply shows it: each byte that is not part of valid UTF-8
# becomes ?, U+2028, U+2029 and control characters become one space, and the
# text is cut to 120 characters on a character boundary.
function shown(value,    i, count, max_bytes) {
  # 121 characters of up to 4 bytes: enough for the 120-character cut, and
  # valid_utf8 stays fast on a huge line.
  max_bytes = 484
  value = valid_utf8(substr(value, 1, max_bytes))
  gsub(/\342\200[\250\251]/, " ", value)
  gsub(/[\001-\037\177]+/, " ", value)
  gsub(/^ +| +$/, "", value)
  count = 0
  for (i = 1; i <= length(value); i++) {
    if (substr(value, i, 1) !~ /[\200-\277]/ && ++count > 120) {
      value = substr(value, 1, i - 1)
      break
    }
  }
  return value
}

# The text with each byte outside a valid UTF-8 sequence replaced by ?. Byte
# classes keep it correct under LC_ALL=C.
function valid_utf8(text,    char, out) {
  char = "[\001-\177]|[\302-\337][\200-\277]|\340[\240-\277][\200-\277]" \
    "|[\341-\354\356\357][\200-\277][\200-\277]|\355[\200-\237][\200-\277]" \
    "|\360[\220-\277][\200-\277][\200-\277]|[\361-\363][\200-\277][\200-\277][\200-\277]" \
    "|\364[\200-\217][\200-\277][\200-\277]"
  out = ""
  while (text != "") {
    if (match(text, "^(" char ")+")) {
      out = out substr(text, 1, RLENGTH)
      text = substr(text, RLENGTH + 1)
    } else {
      out = out "?"
      text = substr(text, 2)
    }
  }
  return out
}
