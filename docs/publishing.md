# Publishing v0.1.0

The project is intended to be public and free under MIT. These steps publish the local repository; they do not post announcements or contact anyone.

## Prerequisites

Sign into GitHub CLI with `gh auth login`. Choose the intended account or organization. Do not store tokens in repository files. Check that the chosen owner does not already have an unrelated repository named `search-console-doctor`.

## Validate and commit

From the repository root:

```bash
python3 -m unittest discover -s tests -v
python3 scripts/check_skills.py
git status --short
```

Inspect the files to be published. Only synthetic examples belong in this repo. Commit the reviewed project files before creating the remote.

## Create the public repository

For your authenticated personal account, if no remote repo exists yet:

```bash
gh repo create search-console-doctor --public --source=. --remote=origin --push \
  --description 'Free Claude skills and a local CSV diagnostic for investigating Google Search traffic drops.'
```

For an organization, use the explicit `organization/search-console-doctor` name instead. If `origin` is already configured, inspect it before proceeding; do not replace or force-push an unrelated remote.

Add topics using `gh repo edit --add-topic claude-code --add-topic agent-skills --add-topic seo --add-topic google-search-console --add-topic search-analytics --add-topic python`.

Confirm the remote is public and the pushed commit matches the local commit. Verify GitHub Actions passes on GitHub. Then create a release:

```bash
gh release create v0.1.0 --target "$(git rev-parse HEAD)" \
  --title 'v0.1.0 — Search Console Doctor' --notes-file docs/release-notes.md
```

Do not claim Linux/Python matrix checks passed until the hosted run completes. A successful local run establishes only the local environment tested.

## After publication

Verify a clean checkout and Claude Code installation. The Vercel skills CLI can discover skills from GitHub repositories; test the actual public repo URL before adding that optional installation route to the README. Adapt the prepared launch posts with the actual URL. Follow [launch-plan.md](launch-plan.md).
