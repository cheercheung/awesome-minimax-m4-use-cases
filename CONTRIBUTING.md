# Contributing to Awesome MiniMax M4 Use Cases

[Propose a case or correction](https://github.com/cheercheung/awesome-minimax-m4-use-cases/issues/new/choose) with an original public source, creator, date, an explicit M4 attribution and a viewable artifact. Include the harness or preview status when the creator discloses it. For a comparison, link the shared brief and the outputs.

Preserve the relevant source language when quoting a published brief. Check media reuse terms before adding a preview, link to the original, and credit creator assets separately. Record a source or a playback fix in the case entry and in each edition that displays it.

The case inventory lives in [`data/catalog.json`](data/catalog.json). Use the next available case number for a new entry. When adding it to the gallery, preserve the category navigation, link the detail page and credit the original source. The automated audit checks case IDs, all editions, card structure, links and preview hashes. Run `python3 scripts/audit.py` and `git diff --check` before opening a pull request.

The [catalog license](LICENSE) applies to the maintainers’ original catalog text. Third-party examples, videos, artwork and assets retain their own rights.
