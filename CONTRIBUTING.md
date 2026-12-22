# Contributing to opus-5-6-lint

Thanks for helping. This project only accepts information that an official Anthropic page states.

## Ground rules

- **Every claim needs a source.** Add it to `facts.json` with the page URL and a short quote that
  appears word for word on that page. `python tools/verify_sources.py` fetches each page and checks
  the quote.
- **No guesses.** If the docs don't say it, it goes in "What we could not confirm", not in the main text.
- **Small pull requests.** One topic per pull request.
- **New rules** need a fact in `facts.json`, an entry in `rules.json`, and a test that triggers it.

## Branches

This repository uses git flow:

- `main` holds released versions, tagged `vX.Y.Z`.
- `develop` collects finished work for the next release.
- Work happens on `feature/<topic>` branches cut from `develop` and merged back with `--no-ff`.
- Releases are prepared on `release/X.Y.Z`, merged into `main` and back into `develop`.

## Commit messages

Use `type(scope): description`, with `feat`, `fix`, `docs`, `test`, `chore` or `refactor`.

## Running the checks

```bash
python -m pip install pytest
python -m pytest -q
python tools/verify_sources.py      # needs network
```

CI runs only when started by hand (Actions → CI → Run workflow).
