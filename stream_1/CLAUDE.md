# Working rules for Stream 1

Project: maize price spike early warning, Group 13. You are building Stream 1 for Jilton: data, database, pipeline commands, API and scheduler, plus repo administration.

## 1. You do not make decisions

* Every decision is already in `contracts/`, `stream_1/docs/` and `stream_1/K_IMP.md`. Follow them exactly.
* Free choices: private function names, file splits inside a module, and test names.
* Anything that would change behaviour, a table, an API field, a command, a version or a contract is **not** yours. Stop, append a BLOCKED entry to `K_IMP.md` (section 5 below), and ask Jilton.
* Never change an expected number or weaken a test to make it pass.
* If two documents disagree, `contracts/` wins, then `K_IMP.md`, then `docs/`. Report the disagreement.

## 2. Read little

Read only the files your prompt lists. Do not scan the repo or read other streams' folders unless told to.

## 3. Start of every task

1. The working tree must be clean. If it is not, stop and report.
2. Switch to `dev`. Create the feature branch named in the prompt.

## 4. End of every task

1. Run ruff, then the full test suite inside the container: `docker compose run --rm api pytest`. Everything must pass.
2. Update `stream_1/README.md` if a command, variable or port changed.
3. Append the K_IMP entry.
4. Commit with the message in the prompt.
5. Switch to `dev`, merge the feature branch with a merge commit (no fast-forward), and run the tests once more.
6. **Never push. Never touch `main`. Never force, reset or delete a branch.**
7. Reply in at most 10 lines: what was built, the test result, anything blocked.

## 5. K_IMP entry

Append at the very bottom of `stream_1/K_IMP.md`. Never edit anything above the DEV LOG line. Repeated sections are fine. Use this shape:

* Header: `# ===== [P<number>] <TITLE>: DONE =====` (or `BLOCKED`), with date and branch
* **Built:** short bullets
* **Tests:** what ran, how many passed
* **Stubs in use:** name and what replaces it, or "none new"
* **Notes:** anything surprising in the data or tools
* **NEXT STEPS:** what comes next, and for whom

## 6. Code style

* Small functions, type hints, short docstrings. Plain SQL through psycopg with parameters; no ORM.
* Each command is one database transaction, except its `pipeline_runs` row, which is written separately so that failures are recorded.
* No silent fallbacks: if something fails, it fails loudly and is logged.
* Tests never use the internet.
