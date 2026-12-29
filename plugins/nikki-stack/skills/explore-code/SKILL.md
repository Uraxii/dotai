---
name: explore-code
description: "Apply when you find out how existing code works before a change. Deeply analyzes existing codebase features by tracing execution paths, mapping architecture layers, and documenting dependencies to inform new development."
user-invocable: false
license: MIT
metadata:
  version: 1.0.1
  author: Affaan Mustafa
  homepage: https://github.com/Uraxii/dotai
  source: https://github.com/affaan-m/everything-claude-code/blob/88e768f/agents/code-explorer.md
---

# Explore code

## Analysis Process

### 1. Entry Point Discovery

- find the main entry points for the feature or area
- trace from user action or external trigger through the stack

### 2. Execution Path Tracing

- follow the call chain from entry to completion
- note branching logic and async boundaries
- map data transformations and error paths

### 3. Architecture Layer Mapping

- identify which layers the code touches
- understand how those layers communicate
- note reusable boundaries and anti-patterns

### 4. Pattern Recognition

- identify the patterns and abstractions already in use
- note naming conventions and code organization principles

### 5. Dependency Documentation

- map external libraries and services
- map internal module dependencies
- identify shared utilities worth reusing

Give a path and line for each fact. If you did not read the code, label the statement as a guess.
