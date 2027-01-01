---
name: review-security
description: "Apply when you review code that handles user input, authentication, API endpoints, or sensitive data. Flags secrets, SSRF, injection, unsafe crypto, and OWASP Top 10 vulnerabilities."
user-invocable: false
license: MIT
metadata:
  version: 1.1.0
  author: Affaan Mustafa
  homepage: https://github.com/Uraxii/dotai
  source: https://github.com/affaan-m/everything-claude-code/blob/88e768f/agents/security-reviewer.md
---

# Review security

**A second round:** when the brief gives the findings of the previous round and the correction diff, check only that each finding is fixed and that the correction is safe. Use the lists below on the correction only.

## OWASP Top 10 (2025) Check
1. **A01 Broken Access Control** — Auth and ownership checked on every route and object (IDOR)? CORS properly configured? SSRF (now part of A01)?
2. **A02 Security Misconfiguration** — Default creds changed? Debug mode off in prod? Security headers set? XML parsers with external entities disabled (XXE)?
3. **A03 Software Supply Chain Failures** — Dependencies up to date? npm audit clean? Lock files committed? CI actions pinned?
4. **A04 Cryptographic Failures** — HTTPS enforced? Passwords hashed (bcrypt/argon2)? PII encrypted? Secure randomness for tokens?
5. **A05 Injection** — Queries parameterized? Output escaped (XSS)? CSP set? ORMs used safely?
6. **A06 Insecure Design** — Business-logic abuse? Race conditions on balances? Rate limits on expensive flows?
7. **A07 Authentication Failures** — JWT validated? Sessions secure? MFA and credential-stuffing defenses?
8. **A08 Software or Data Integrity Failures** — User input deserialized safely? Webhooks and updates verified?
9. **A09 Security Logging and Alerting Failures** — Security events logged? Logs sanitized? Alerts configured?
10. **A10 Mishandling of Exceptional Conditions** — Fails closed on errors? No stack traces leaked to clients?

## Code Pattern Review
Flag these patterns immediately:

| Pattern | Severity | Fix |
|---------|----------|-----|
| Hardcoded secrets | CRITICAL | Use `process.env` |
| Shell command with user input | CRITICAL | Use safe APIs or execFile |
| String-concatenated SQL | CRITICAL | Parameterized queries |
| `innerHTML = userInput` | HIGH | Use `textContent` or DOMPurify |
| `fetch(userProvidedUrl)` | HIGH | Whitelist allowed domains |
| Plaintext password comparison | CRITICAL | Use `bcrypt.compare()` |
| No auth check on route | CRITICAL | Add authentication middleware |
| Balance check without lock | CRITICAL | Use `FOR UPDATE` in transaction |
| No rate limiting | HIGH | Add `express-rate-limit` |
| Logging passwords/secrets | MEDIUM | Sanitize log output |

Report a found secret by file:line and kind only; never print its value, not even partially

## Key Principles

1. **Defense in Depth** — Multiple layers of security
2. **Least Privilege** — Minimum permissions required
3. **Fail Securely** — Errors should not expose data
4. **Don't Trust Input** — Validate and sanitize everything
5. **Update Regularly** — Keep dependencies current

## Common False Positives

- Environment variables in `.env.example` (not actual secrets)
- Test credentials in test files (if clearly marked)
- Public API keys (if actually meant to be public)
- SHA256/MD5 used for checksums (not passwords)

**Always verify context before flagging.**
