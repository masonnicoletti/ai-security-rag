# Evaluation questions

The assignment requires that evaluation questions be **written by humans who read the corpus**.
No AI assistant writes, edits or suggests the questions in this folder (see
[docs/COLLABORATION.md](../docs/COLLABORATION.md)). The code that loads and scores them is in
[rag/evaluate.py](../rag/evaluate.py).

## Files

- `questions_<name>.yaml`: one file per author, e.g. `questions_ian.yaml`. Only edit your own.
- `questions_partner.yaml` (or `.jsonl`): the partner team's 10 questions, exactly as received
  apart from the format. Every question in this file is stored with `q_type: partner`. It is a
  held-out set: it is left out of every run unless you pass `--with-partner`.

## Format (YAML)

```yaml
author: <your full name>
questions:
  - q_id: <short unique id, e.g. your-name-01>
    q_type: <attack | defense | evidence | threat-model | id-lookup>
    question: <the question, in your own words>
    relevant_doc_ids:
      - <atlas:... id of a document that answers it>
      - <another, if more than one document is needed>
```

Put the question in quotes if it contains a colon, and quote a `q_id` that is only digits.

A `.jsonl` file is also accepted, one question per line:
`{"q_id": "...", "question": "...", "relevant_doc_ids": ["atlas:..."], "author": "...", "q_type": "..."}`.

## Rules the loader enforces

- `q_id` is unique across all files.
- `question` and `author` are not empty.
- `q_type` is one of the five categories above (the partner file needs none).
- `relevant_doc_ids` is a non-empty list, and every id is a `doc_id` in the `documents` table.
  A doc id is `atlas:` plus the ATLAS id, for example the id shown on a technique's page on
  atlas.mitre.org. To look one up by title:
  `sqlite3 data/atlas.db "SELECT doc_id, title FROM documents WHERE title LIKE '%<words>%'"`.
  [data/MITRE_ATLAS.md](../data/MITRE_ATLAS.md) is the whole corpus as one readable file, with
  every section headed by its doc id.

If any question fails a rule, nothing is loaded and every problem is listed.

## Commands

```bash
.venv/bin/python -m rag.evaluate load                     # files -> eval_questions, eval_relevance
.venv/bin/python -m rag.evaluate retrieval                # -> docs/eval_retrieval.md
.venv/bin/python -m rag.evaluate answers                  # -> docs/eval_answers_*.{jsonl,md}, docs/eval_spotcheck_*.md
.venv/bin/python -m rag.evaluate retrieval --with-partner # final runs only
```

Re-run `load` after any edit to a question file. Labels are document-level, so re-chunking or
changing the embedding model never invalidates them.

Target: at least 25 questions in total across the team, spread over the five categories.
