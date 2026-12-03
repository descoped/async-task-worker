# Release Process

A release is one run of `.github/workflows/release-pypi.yml`, started by hand. It validates, tests, builds and
publishes to PyPI, then creates the tag and the GitHub release. Do not create the GitHub release yourself: a release
made on the Releases page publishes nothing.

## 1. Update the README and docs

Every release brings the documentation up to date before anything is published. Check `README.md`, the diagrams in
`docs/` and this file against the code on `master` and the changes since the last release: examples, imports,
signatures and defaults, the API routes, the extras and the supported Python versions. Fix what is wrong through a
pull request and merge it first.

## 2. Set the version

`pyproject.toml` on `master` must hold the version being released. If it does not, bump it through a pull request:

```bash
uv version 0.6.0          # updates pyproject.toml and uv.lock
git commit -am "chore: release 0.6.0"
```

Follow [SemVer](https://semver.org/): MAJOR for breaking changes, MINOR for new features, PATCH for fixes.

## 3. Start the release

```bash
gh workflow run release-pypi.yml --ref master -f version=0.6.0 -f notes="$(cat notes.md)"
```

Or from the Actions tab: **Release to PyPI** → **Run workflow**, on `master`.

| Input     | Meaning                                                                    |
|-----------|----------------------------------------------------------------------------|
| `version` | The version to release, `X.Y.Z`. Must equal `pyproject.toml` on `master`.  |
| `notes`   | Release notes in Markdown. Empty: generated from the merged pull requests. |
| `dry_run` | Validate, test and build only. Publishes nothing.                          |

## What the workflow does

1. **Validate**: the version is `X.Y.Z`, the run is on `master`, `pyproject.toml` matches, the tag `vX.Y.Z` does not
   exist and the version is not on PyPI.
2. **Test**: ruff and the test suite on Python 3.11 and 3.15, the oldest and newest supported.
3. **Build**: `uv build`, then `twine check --strict` on the wheel and the sdist.
4. **Publish**: attests the build and uploads it to PyPI with the `PYPI_API_TOKEN` organization secret.
5. **GitHub release**: creates the tag `vX.Y.Z` at the tested commit and the release, with the wheel and sdist
   attached.

The tag is created last, so a run that fails before publishing leaves nothing behind: fix the cause and start it
again. If it fails after publishing, re-run the failed jobs: the upload skips files already on PyPI.

## Release notes

```markdown
## What's changed

### New features
### Fixes
### Dependencies

**Full changelog**: https://github.com/descoped/async-task-worker/compare/v0.5.0...v0.6.0
```

## After the release

- The version is on [PyPI](https://pypi.org/project/async-task-worker/). The index can lag the upload by a minute
  or two; install with `--refresh` if it does not resolve.
- `pip install async-task-worker==0.6.0` imports, and `pip install "async-task-worker[all]==0.6.0"` provides the
  extras.
