# Blake corpus

`corpus.json` uses William Blake texts from public-domain editions retrieved
on 2026-12-07: Wikisource's transcription of *The Pickering Manuscript*
(https://en.wikisource.org/w/index.php?title=The_Pickering_Manuscript/Auguries_of_Innocence&action=render),
and Project Gutenberg ebooks [#1934](https://www.gutenberg.org/ebooks/1934),
[#574](https://www.gutenberg.org/ebooks/574), and
[#45315](https://www.gutenberg.org/ebooks/45315). Passage-level source IDs
and edition notes are recorded in the JSON.

This local corpus is the only permitted text source for spoken output. Every
proposed word must pass `euterpe.blake_corpus.validate_tokens` before rendering.
