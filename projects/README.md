# Projects

The Harness Engineering series has one project. The builds of Part V, the minimal harness of [post 24](hrn-024), the harness with hooks and sub-agents of [post 25](hrn-025) and the coding agent of [post 26](hrn-026), are taught inside their posts, and their code lies there, under `posts/NN-slug/snippets/`.

- **hrn-p01 [night-shift](night-shift/README.md)** (a program for the command line), built after post 26: it lets a coding agent, a local model or a script work through a list of tasks alone, for developers who want to find a branch in the morning that they can read commit by commit. Each task has a check, every attempt is judged on a clean checkout, and all earlier checks run again before a commit. Version 0.1.0 (2026-12-25), under the git tag `night-shift-v0.1.0` in this repository; nothing is published to PyPI. It is evaluated with 16 workers that have one bad habit each and with 235 kills (`night-shift/docs/EVALUATION.md`), and its dependencies were audited on that date (`night-shift/docs/SECURITY.md`). It shares no code with post 26.

A project gets its own directory here, with its own README, lockfile, tests, evaluation, and release notes.
