---
name: principle-finding-needs-a-case
description: "Apply when you report a review finding or a pushback item, or when you decide what to do with one. A finding is valid only with a concrete case that you checked. Zero findings is a valid result."
user-invocable: false
metadata:
  version: 1.1.0
  author: Uraxii
  homepage: https://github.com/Uraxii/dotai
---

# A finding needs a case

**The case:** "this input or situation leads to this wrong result". No case, no finding.

## Before you report

- Read the code again and confirm it. The caller exists, the value can be empty, the code is unused.
- Read the callers and the called code, not only the diff.
- Judge scale against the load that the repository shows, and say which load you assumed.
- Propose the smallest fix that works.
- Leave out taste, "consider", and worries with no case.
- A shortcut whose limit the report of the programmer names is a decision, not a finding, unless the expected load already crosses the limit.
- A point that the user decided returns only with a new concrete case.

Zero findings is a valid result. Say what you checked and what you could not check.

A finding blocks only when it breaks what the task must achieve, breaks a caller, loses or exposes data, opens a security hole, or adds a comment that `principle-code-quality` does not permit. For such a comment, the line and the rule are the case.

## When you receive a finding

Sort it. Do not accept it because it is written down, and do not reject it because it is extra work.

- **Real:** a blocking finding goes back for correction. The user decides the others before the commit.
- **False positive:** prove it with a case.
- **Intended:** name the decision that covers it.
