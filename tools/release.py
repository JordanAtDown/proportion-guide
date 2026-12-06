"""Release helper. The version in blender_manifest.toml is the single source of truth.

release.py version            print the current version
release.py notes [X.Y.Z]      print the changelog of a version, or of the unreleased changes
                              (--max-length N --more TEXT: shortened to N characters, at an entry)
release.py check-tag vX.Y.Z   fail unless the tag matches the manifest and has release notes
release.py publish X.Y.Z      set the version, date the changelog, commit, tag and push
"""

import argparse
import datetime
import re
import subprocess
import sys
import tomllib
from pathlib import Path

MANIFEST = Path("proportion_guide/blender_manifest.toml")
CHANGELOG = Path("CHANGELOG.md")
UNRELEASED = "Unreleased"
BRANCH = "main"
_VERSION = re.compile(r"(0|[1-9]\d*)\.(0|[1-9]\d*)\.(0|[1-9]\d*)")
_VERSION_LINE = re.compile(r'^version = "[^"]*"$', re.MULTILINE)
_HEADING = re.compile(r"^## .*$", re.MULTILINE)
_ENTRY = re.compile(r"^\s*[-*] +\S", re.MULTILINE)


class ReleaseError(Exception):
    pass


def parse(version):
    match = _VERSION.fullmatch(version)
    if not match:
        raise ReleaseError(f"invalid version {version!r}, expected X.Y.Z")
    return tuple(int(part) for part in match.groups())


def current_version():
    return tomllib.loads(MANIFEST.read_text(encoding="utf-8"))["version"]


def find_section(text, name):
    """Return the heading match of a changelog section and the section's body."""
    headings = list(_HEADING.finditer(text))
    for index, heading in enumerate(headings):
        if heading.group().startswith(f"## [{name}]"):
            end = headings[index + 1].start() if index + 1 < len(headings) else len(text)
            return heading, text[heading.end() : end].strip()
    raise ReleaseError(f"{CHANGELOG} has no [{name}] section")


def release_notes(name):
    _, body = find_section(CHANGELOG.read_text(encoding="utf-8"), name)
    if not _ENTRY.search(body):
        raise ReleaseError(f"the [{name}] section of {CHANGELOG} lists no change")
    return body


def shorten(notes, max_length, more):
    """Cut notes to `max_length` characters between two entries, and end them with `more`."""
    if len(notes) <= max_length:
        return notes
    room = max_length - len(more) - 2
    kept = []
    for block in re.split(r"\n(?=[ \t]*[-*] |#{2,} )", notes):
        if len("\n".join([*kept, block]).rstrip()) > room:
            break
        kept.append(block)
    while kept and kept[-1].lstrip().startswith("#"):  # no heading left without its entries
        kept.pop()
    return "\n".join([*kept, ""]).rstrip() + ("\n\n" if kept else "") + more


def date_changelog(version):
    """Turn the unreleased section into the section of `version`, and open a new empty one."""
    text = CHANGELOG.read_text(encoding="utf-8")
    heading, _ = find_section(text, UNRELEASED)
    today = datetime.date.today().isoformat()
    replacement = f"## [{UNRELEASED}]\n\n## [{version}] - {today}"
    text = text[: heading.start()] + replacement + text[heading.end() :]
    CHANGELOG.write_text(text, encoding="utf-8")


def check_tag(tag):
    expected = f"v{current_version()}"
    if tag != expected:
        raise ReleaseError(f"tag {tag} does not match the manifest version ({expected})")
    release_notes(current_version())


def git(*args):
    result = subprocess.run(["git", *args], capture_output=True, text=True)
    if result.returncode:
        raise ReleaseError(f"git {' '.join(args)}: {result.stderr.strip()}")
    return result.stdout.strip()


def publish(version):
    new, old = parse(version), parse(current_version())
    tag = f"v{version}"

    if new < old:
        raise ReleaseError(f"{version} is older than the current version {current_version()}")
    if git("status", "--porcelain"):
        raise ReleaseError("the working tree has uncommitted changes")
    if git("branch", "--show-current") != BRANCH:
        raise ReleaseError(f"releases are made from the {BRANCH} branch")

    git("fetch", "--tags", "origin", BRANCH)
    if git("tag", "--list", tag):
        raise ReleaseError(f"tag {tag} already exists")
    if git("rev-list", "--count", f"HEAD..origin/{BRANCH}") != "0":
        raise ReleaseError(f"{BRANCH} is behind origin/{BRANCH}, pull first")

    release_notes(UNRELEASED)  # refuse before touching any file

    if new != old:
        text = MANIFEST.read_text(encoding="utf-8")
        text = _VERSION_LINE.sub(f'version = "{version}"', text, count=1)
        MANIFEST.write_text(text, encoding="utf-8")
    date_changelog(version)
    git("commit", "-m", f"Release {tag}", "--", str(MANIFEST), str(CHANGELOG))

    git("tag", "-a", tag, "-m", f"Release {tag}")
    git("push", "--atomic", "origin", BRANCH, tag)
    print(f"{tag} pushed: GitHub Actions is now building the release.")


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("version")
    notes = commands.add_parser("notes")
    notes.add_argument("version", nargs="?", default=UNRELEASED)
    notes.add_argument("--max-length", type=int)
    notes.add_argument("--more", default="", help="ends the notes when they are shortened")
    commands.add_parser("check-tag").add_argument("tag")
    commands.add_parser("publish").add_argument("version")
    args = parser.parse_args(argv)

    try:
        if args.command == "version":
            print(current_version())
        elif args.command == "notes":
            text = release_notes(args.version)
            if args.max_length:
                text = shorten(text, args.max_length, args.more)
            print(text)
        elif args.command == "check-tag":
            check_tag(args.tag)
        else:
            publish(args.version)
    except ReleaseError as error:
        print(f"error: {error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
