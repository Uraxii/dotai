# OX playbook

## Find the application for a repo

List the OX applications. Pick the one whose repository URL is `{repo}`.
If no URL matches, pick the one whose name is the repository name, and set
`matched_on` to `repo_name`. Do not guess between two candidates: return the
first exact match only.
