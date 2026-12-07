---
paths:
  - "tools/release.py"
  - "tests/test_release.py"
  - ".github/workflows/**"
  - "marketplace/**"
---

# Release pipeline

- `make release` runs `make check`, then `tools/release.py` bumps the version in the manifest, dates
  the changelog, commits, tags and pushes. It requires `main`, a clean working tree and a non-empty
  unreleased changelog section.
- Only a `v*` tag publishes: a push to `main` runs CI alone. The tag triggers `release.yml`, which
  reuses `ci.yml` as its build job and publishes both zips with that version's changelog section.
- Its last job sends the version to extensions.blender.org when the `BLENDER_EXTENSIONS_TOKEN`
  secret exists. It takes `dist/sculpt-guides-*.zip`, which the legacy zip's name must not match.
- `release.py` runs on the system `python3`: keep it to the standard library.
- `marketplace/` holds the listing text and images; none of it goes into the zips.
