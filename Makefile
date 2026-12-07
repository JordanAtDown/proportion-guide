# Machine-specific settings (BLENDER=...) go in local.mk, which git ignores.
-include local.mk

# Version of the `bpy` package used to test and build, locally and on GitHub.
BPY_VERSION := 5.3.0
BPY := uv run --isolated --no-project --python 3.13 --with bpy==$(BPY_VERSION) python -B
# Oldest Blender of the extension (blender_version_min in the manifest), with the Python it bundles.
MIN_BPY_VERSION := 4.2.0
MIN_BPY := uv run --isolated --no-project --python 3.11 --with bpy==$(MIN_BPY_VERSION) python -B
# Oldest Blender of the legacy add-on (OLDEST in tools/legacy_zip.py). PyPI no longer has its `bpy`,
# which was built against NumPy 1.
LEGACY_BPY_VERSION := 3.6.0
LEGACY_BPY := uv run --isolated --no-project --python 3.10 \
	--extra-index-url https://download.blender.org/pypi/ \
	--with bpy==$(LEGACY_BPY_VERSION) --with 'numpy<2' python -B

BLENDER ?= blender
SRC := proportion_guide
DIST := dist
MANIFEST_VERSION = $(shell python3 -B tools/release.py version)
ZIP = $(DIST)/sculpt-guides-$(MANIFEST_VERSION).zip
# For Blender before 4.2. Its name must not match sculpt-guides-*.zip, sent to the marketplace.
LEGACY_ZIP = $(DIST)/legacy-sculpt-guides-$(MANIFEST_VERSION).zip

# A Windows blender.exe driven from WSL needs Windows-style paths.
ifneq ($(filter %.exe,$(BLENDER)),)
path = '$(shell wslpath -w $(abspath $(1)))'
else
path = '$(abspath $(1))'
endif

.PHONY: check ci lint format test validate build compat compat-legacy hooks install notes release clean

# Everything, as run before a release.
check: ci compat-legacy

# What GitHub runs: all but 3.6, whose `bpy` download.blender.org refuses to its machines.
ci: lint test build compat

lint:
	uv run ruff check .
	uv run ruff format --check .

format:
	uv run ruff check --fix .
	uv run ruff format .

test:
	$(BPY) -m unittest discover -s tests -v

validate:
	$(BPY) tools/blender_ext.py validate $(SRC)

build: validate
	rm -rf $(DIST) && mkdir -p $(DIST)
	$(BPY) tools/blender_ext.py build --source-dir $(SRC) --output-filepath $(ZIP)
	$(BPY) tools/blender_ext.py validate $(ZIP)
	$(BPY) tools/check_package.py $(ZIP)
	$(BPY) tools/legacy_zip.py $(LEGACY_ZIP)

# The same tests, and the zips just built, on the oldest Blender of the extension.
compat: build
	$(MIN_BPY) tools/exit_early.py -m unittest discover -s tests -v
	$(MIN_BPY) tools/exit_early.py tools/check_package.py $(ZIP)
	$(MIN_BPY) tools/exit_early.py tools/check_package.py $(LEGACY_ZIP)

# And on the oldest Blender of the legacy add-on.
compat-legacy: build
	$(LEGACY_BPY) -m unittest discover -s tests -v
	$(LEGACY_BPY) tools/check_package.py $(LEGACY_ZIP)

# Has git run `make check` before each commit, in this clone.
hooks:
	git config core.hooksPath .githooks

# Installs and enables the extension in your own Blender preferences.
install: build
	"$(BLENDER)" --command extension install-file --repo user_default --enable $(call path,$(ZIP))

# Previews the notes of the next release.
notes:
	@python3 -B tools/release.py notes

# Publishes a GitHub release: make release VERSION=0.2.0
release:
	@test -n "$(VERSION)" || { echo "usage: make release VERSION=X.Y.Z"; exit 1; }
	$(MAKE) check
	python3 -B tools/release.py publish "$(VERSION)"

clean:
	rm -rf $(DIST) .ruff_cache
	find . -name __pycache__ -type d -prune -exec rm -rf {} +
