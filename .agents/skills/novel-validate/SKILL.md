---
name: novel-validate
description: Diagnose source, metadata, index, EPUB or knowledge integrity issues in a novel workspace.
---

Run `python -m scripts.cli validate --novel <id>`. Report the findings. An index can be rebuilt from the canonical chapters with `index --novel <id> --rebuild`. Ask for mapping details when repair would require guessing chapter boundaries or reading order.
