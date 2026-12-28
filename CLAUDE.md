# lowball

CLI for tracking Steam game prices and alerting on drops.

## Commands

```bash
pip install -e ".[dev]"                          # install
python -m pytest -v                              # all tests
python -m pytest tests/test_db.py::test_name -v  # single test
ruff check . && ruff format --check .            # lint, same as CI
ruff format .                                    # auto-format
```

Before saying a task is done, run tests and lint and show the output.
Code must work on Python 3.12-3.14.

## Conventions

- Prices are integers in the smallest currency unit (4999 = 49.99), never floats.
  Parse input with `price.parse_price()`, display with `alerts.format_price()`.
- Store-specific code stays in `tracker/stores/`, behind the `Store` ABC.
- Code, comments and commits in English, even if I write in Polish.
- Commit messages follow Conventional Commits (`feat:`, `fix:`, `chore:`...)

## Boundaries

- Ask before adding a dependency or changing the database schema.
- Don't change existing tests to make them pass; ask first.
- Keep changes within the scope of the task.

## Gotchas

- Tests must never call the real Steam API; mock HTTP.
- Tests and manual runs must not touch my real database; set `LOWBALL_DB`
  to a temporary path.
