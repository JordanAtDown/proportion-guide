# Contributing to Sculpt Guides

## Requirements

- [uv](https://docs.astral.sh/uv/), `make`, `git`
- Python 3.11 or newer (`python3`), for the release script
- On Linux, the system libraries installed by the [CI](.github/workflows/ci.yml) workflow

No installed Blender is needed to test and build the extension.

## Getting started

```bash
uv sync      # Ruff, and bpy completion in your editor
make check   # lint, tests, build and older versions
make hooks   # run `make check` before each commit
```

The [pre-commit](.githooks/pre-commit) hook rejects the commit if `make check` fails (about twenty
seconds). It checks the files as they are on disk, including changes that are not staged. To skip it
once: `git commit --no-verify`.

Tests and builds use Blender as a Python module (`bpy`), downloaded by uv on the first run, in three
versions (350 to 430 MB each): 5.3 to develop, 4.2 LTS, the oldest one for the extension, and
3.6 LTS, the oldest one for the legacy add-on. PyPI no longer offers the last one: it comes from
<https://download.blender.org/pypi/>.

## Commands

| Command                      | Effect                                          |
| ---------------------------- | ----------------------------------------------- |
| `make check`                 | `ci`, then `compat-legacy`                      |
| `make ci`                    | `lint`, `test`, `build`, `compat`, like the CI  |
| `make lint`                  | Check the code with Ruff                        |
| `make format`                | Fix lint and formatting                         |
| `make hooks`                 | Enable the pre-commit hook in this clone        |
| `make test`                  | Tests                                           |
| `make build`                 | Build both zips into `dist/`                    |
| `make compat`                | Tests and zips on Blender 4.2                   |
| `make compat-legacy`         | Tests and legacy zip on Blender 3.6             |
| `make install`               | Install and enable the zip in your Blender      |
| `make notes`                 | Show what is new in the next release            |
| `make release VERSION=X.Y.Z` | Publish a GitHub release                        |
| `make clean`                 | Delete generated files                          |

Run a single test, filtering on its name:

```bash
uv run --isolated --no-project --python 3.13 --with bpy==5.3.0 python -B -m unittest discover -s tests -k test_refusals -v
```

## Trying it in Blender

`make install` changes the preferences of your Blender. It looks for `blender` in the `PATH`;
otherwise, give its path in a `local.mk` file, which git ignores:

```make
BLENDER := /path/to/blender
```

Under WSL, a Windows `blender.exe` works: paths are converted automatically.

## The two zips

Blender only supports extensions since 4.2. `make build` therefore produces:

| Zip                              | Blender       | Distribution                      |
| -------------------------------- | ------------- | --------------------------------- |
| `sculpt-guides-X.Y.Z.zip`        | 4.2 and newer | GitHub and extensions.blender.org |
| `legacy-sculpt-guides-X.Y.Z.zip` | 3.6 to 4.1    | GitHub                            |

The second one is a legacy add-on, built by `tools/legacy_zip.py` from the same sources: it adds the
`bl_info`, which does not belong in the sources of the extension. The code must therefore stay
compatible with Python 3.10 and the Blender 3.6 API.

The CI does not test 3.6: `download.blender.org` rejects GitHub's machines. Only `make check`, which
`make release` also runs, does.

The `bpy` 4.2 module crashes as Python exits, after the tests: `make compat` runs them through
`tools/exit_early.py`, which quits before that and keeps their result.

## Repository layout

| Folder               | Contents                                          |
| -------------------- | ------------------------------------------------- |
| `proportion_guide/`  | Extension code, the only content of the zips      |
| `docs/`              | Architecture and kinds of guides                  |
| `tests/`             | Tests                                             |
| `tools/`             | Build, package check and release                  |
| `marketplace/`       | Text and images of the Blender listing            |
| `.github/workflows/` | CI and release                                    |

## Conventions

- In `proportion_guide/`, use relative imports: Blender loads the installed extension under another
  package name.
- Documentation, code, comments and Blender UI are in English.
- The code is split into `core/` and `kinds/` (no `bpy`, tested without a window) and `ui/`: see
  [docs/architecture.md](docs/architecture.md). To add a kind of guide, follow
  [docs/guide-kinds.md](docs/guide-kinds.md).

## Recording changes

Any change visible to users adds a line to [CHANGELOG.md](CHANGELOG.md), under "Unreleased", in the
same commit:

```markdown
## [Unreleased]

### Added

- Description of the change, from the user's point of view.
```

Headings: `Added`, `Changed`, `Fixed`, `Removed`.

## Publishing a version

Versions follow the `X.Y.Z` format: `X` for a breaking change, `Y` for a new feature, `Z` for a fix.

From `main`, up to date and with no pending changes:

```bash
make notes                   # proofread the release text
make release VERSION=X.Y.Z
```

`make release`:

1. runs `make check`;
2. writes the version into `proportion_guide/blender_manifest.toml`;
3. files the "Unreleased" section under that number, with the date, and opens a new one;
4. creates a commit and the `vX.Y.Z` tag, then pushes them.

The tag triggers the [Release](.github/workflows/release.yml) workflow, which runs the checks again
and creates the GitHub release with both zips, the changelog section and the notes generated by
GitHub. It then sends the version to extensions.blender.org, if the repository has a token (see
below).

Publishing is refused if the "Unreleased" section is empty, if the tag already exists or if the
version is older than the current one.

## Blender marketplace (extensions.blender.org)

### First publication, by hand

The listing is created on the website, with a Blender ID account:

1. upload to <https://extensions.blender.org/> the `sculpt-guides-*` zip of the latest GitHub
   release;
2. fill in the listing with the contents of [`marketplace/`](marketplace/): the description, the
   icon, the featured image, the screenshots and the video;
3. submit it and wait for the moderators to approve it.

Before that, read the [terms of service](https://extensions.blender.org/terms-of-service/).

### Later versions, automatic

Once the extension is approved, create an API token from your account on extensions.blender.org,
then save it as a repository secret (the command asks for it without showing it):

```bash
gh secret set BLENDER_EXTENSIONS_TOKEN
```

Each `make release` then also sends the version to the marketplace, with the changelog section as
its notes. Without this secret, that step does nothing. See Blender's
[CI/CD documentation](https://developer.blender.org/docs/features/extensions/ci_cd/).

## If the workflow fails

- Temporary incident: run the workflow again from the *Actions* tab.
- Error in the code: fix it and publish the next version, without moving the tag.
