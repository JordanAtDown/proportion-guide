# Developer documentation

These documents explain how Sculpt Guides is built. They are for contributors and for agents: read the
one that matches your task before you change the code.

| Document                           | Read it to                                                     |
| ---------------------------------- | -------------------------------------------------------------- |
| [architecture.md](architecture.md) | Understand the folders, who uses what, and the life of a guide |
| [guide-kinds.md](guide-kinds.md)   | Understand the kinds of guides (shapes) and add a new one      |
| [shortcuts.md](shortcuts.md)       | Know the keys, and handle a new guide like the others          |
| [state.md](state.md)               | Choose where a new setting is kept: guide, scene or 3D view    |

Other documents: [CONTRIBUTING.md](../CONTRIBUTING.md) (tools, release),
[CLAUDE.md](../CLAUDE.md) (working rules for agents), [CHANGELOG.md](../CHANGELOG.md).

## Keeping the documentation up to date

- If the structure changes (a folder, a dependency, the contract of a base class), update the matching
  document in the same commit.
- Documents explain the *why* and the contract. Details of the code stay in the docstrings (for
  example `proportion_guide/kinds/base.py`). Do not copy code here: it gets out of date.
- Write in simple English, with short sentences.
