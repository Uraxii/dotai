---
name: design-a-change
description: "Apply when you design a change before it is built. Designs feature architectures by analyzing existing codebase patterns and conventions, then providing implementation blueprints with concrete files, interfaces, and data flow."
user-invocable: false
license: MIT
metadata:
  version: 1.0.1
  author: Affaan Mustafa
  homepage: https://github.com/Uraxii/dotai
  source: https://github.com/affaan-m/everything-claude-code/blob/88e768f/agents/code-architect.md
---

# Design a change

## Process

### 1. Pattern Analysis

- study existing code organization and naming conventions
- identify architectural patterns already in use
- note testing patterns and existing boundaries
- understand the dependency graph before proposing new abstractions

### 2. Architecture Design

- design the feature to fit naturally into current patterns
- choose the simplest architecture that meets the requirement
- avoid speculative abstractions unless the repo already uses them

### 3. Implementation Blueprint

For each important component, provide:

- file path
- purpose
- key interfaces
- dependencies
- data flow role
