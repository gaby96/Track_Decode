# Track Decode

Track Decode is a live team quiz for Music Trivia and World Trivia, built with Django, Channels and Nuxt.

## Local development

Copy [backend/env.example](backend/env.example) to `backend/.env` if you don't already have one. Set a unique `SECRET_KEY` and supply Spotify credentials for Music Trivia.

Run `docker compose up -d --build` from the repository root and open [Track Decode](http://127.0.0.1:3000).

## Django import sorting

Install the Git hook once per clone from the repository root.

```sh
python3 -m venv .venv
.venv/bin/python -m pip install pre-commit==4.7.0
.venv/bin/pre-commit install --install-hooks
```

On commit, Ruff organizes imports in staged Python files under `backend/`. If it makes changes, review and stage the fixes before committing again. Use `git add -p` for partially staged files.

To organize imports in all tracked backend Python files, run `.venv/bin/pre-commit run django-imports --all-files`.

## Oracle deployment

Follow the [Oracle deployment guide](deploy/oracle/README.md) to run the app on a single VM with Docker Compose.
