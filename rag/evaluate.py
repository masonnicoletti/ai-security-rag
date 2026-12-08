"""Stage 7 - EVALUATE: human-authored questions -> retrieval and answer quality.

AI-assisted: written with Claude Code (Anthropic); reviewed by the team.
This module only loads and scores questions. The questions themselves are
written by team members who read the ATLAS sources (see eval/README.md).

Run:
  python -m rag.evaluate load
      eval/questions_*.yaml|jsonl  ->  eval_questions + eval_relevance
  python -m rag.evaluate retrieval [--model minilm --model bge] [--mode hnsw --mode exact]
                                   [-k 1 3 5 10] [--with-partner]
      -> docs/eval_retrieval.md   (one row per configuration)
  python -m rag.evaluate answers [--model minilm] [--mode hnsw] [-k 5]
                                 [--no-judge] [--judge-model NAME] [--sample 8] [--with-partner]
      -> docs/eval_answers_<config>.jsonl / .md and docs/eval_spotcheck_<config>.md

Retrieval metrics (document level, because labels are document level)
  For each question we retrieve the top-K chunks and look at the document each
  chunk came from, in rank order.
    recall@k  share of the question's labeled documents found in the top-k chunks
    hit@k     1 if at least one labeled document is in the top-k chunks, else 0
    MRR@K     1 / rank of the first chunk from a labeled document (0 if none in
              the top K); K is the largest k requested
  Several chunks from one document count once: a document is found or it is not.

Answer quality
  Each answer gets automatic checks (does it cite, are the citations real, did
  it cite a labeled document) and, unless --no-judge, two 0-2 scores from an
  LLM judge. Because the judge is itself a model, a seeded random sample is
  written to a spot-check sheet for a team member to grade by hand.
  The judge can be a different model on the same endpoint (--judge-model or
  $LLM_JUDGE_MODEL), so no model grades its own answers. The report names both
  models, with their digests when the server is Ollama.

Partner questions (q_type 'partner') are a held-out set. They are left out of
every run unless --with-partner is given, so day-to-day tuning never sees them.
"""

from __future__ import annotations

import argparse
import json
import os
import random
import re
import sqlite3
import time
import urllib.error
import urllib.request
from pathlib import Path

import yaml

from rag import config, generate
from rag.db import connect

EVAL_DIR = config.ROOT / "eval"
DOCS_DIR = config.ROOT / "docs"
PARTNER_STEM = "questions_partner"       # eval/questions_partner.yaml|jsonl
OWN_TYPES = ("attack", "defense", "evidence", "threat-model", "id-lookup")
PARTNER_TYPE = "partner"
DEFAULT_KS = (1, 3, 5, 10)
MIN_OWN_QUESTIONS = 25                   # the assignment's minimum


# ---------------------------------------------------------------- question files

def question_files(eval_dir: Path = EVAL_DIR) -> list[Path]:
    return sorted(p for p in eval_dir.glob("questions_*")
                  if p.suffix in (".yaml", ".yml", ".jsonl"))


def parse_question_file(path: Path) -> list[dict]:
    """Read one question file into a list of dicts, without judging the content.

    YAML:   author: <name>            JSONL: one object per line with the same
            questions:                       per-question fields plus "author"
              - q_id: ...
                q_type: ...
                question: ...
                relevant_doc_ids: [atlas:..., ...]
    A question may carry its own `author`; otherwise the file's author applies.
    In the partner file every question is given q_type 'partner'.
    """
    is_partner = path.stem == PARTNER_STEM
    if path.suffix == ".jsonl":
        entries, file_author = [], None
        for line_no, line in enumerate(path.read_text(encoding="utf-8").splitlines(), start=1):
            if not line.strip():
                continue
            try:
                entries.append(json.loads(line))
            except json.JSONDecodeError as e:
                raise ValueError(f"{path.name} line {line_no}: not valid JSON ({e.msg})") from e
    else:
        try:
            data = yaml.safe_load(path.read_text(encoding="utf-8"))
        except yaml.YAMLError as e:
            raise ValueError(f"{path.name}: not valid YAML ({e})") from e
        if not isinstance(data, dict) or not isinstance(data.get("questions"), list):
            raise ValueError(f"{path.name}: expected `author:` and a `questions:` list")
        entries, file_author = data["questions"], data.get("author")

    questions = []
    for i, entry in enumerate(entries, start=1):
        if not isinstance(entry, dict):
            raise ValueError(f"{path.name}: question #{i} is not a mapping")
        questions.append({
            "q_id": entry.get("q_id"),
            "question": entry.get("question"),
            "relevant_doc_ids": entry.get("relevant_doc_ids"),
            "author": entry.get("author") or file_author,
            "q_type": PARTNER_TYPE if is_partner else entry.get("q_type"),
            "file": path.name,
        })
    return questions


def _text(value) -> str:
    return value.strip() if isinstance(value, str) else ""


def validate(questions: list[dict], known_doc_ids: set[str]) -> list[str]:
    """Every problem found, as readable messages (empty list = all good)."""
    errors, seen = [], {}
    for q in questions:
        where = f"{q['file']}: {q['q_id'] or '(no q_id)'}"
        q_id = _text(q["q_id"])
        if not q_id:
            errors.append(f"{where}: q_id is missing or is not text (quote it if it is a number)")
        elif q_id in seen:
            errors.append(f"{where}: q_id is also used in {seen[q_id]}")
        else:
            seen[q_id] = q["file"]
        if not _text(q["question"]):
            errors.append(f"{where}: question text is missing")
        if not _text(q["author"]):
            errors.append(f"{where}: author is missing (the team member who wrote it)")
        in_partner_file = Path(q["file"]).stem == PARTNER_STEM
        if q["q_type"] == PARTNER_TYPE and not in_partner_file:
            errors.append(f"{where}: q_type 'partner' is only for eval/{PARTNER_STEM}.yaml")
        elif q["q_type"] != PARTNER_TYPE and q["q_type"] not in OWN_TYPES:
            errors.append(f"{where}: q_type {q['q_type']!r} is not one of {', '.join(OWN_TYPES)}")

        ids = q["relevant_doc_ids"]
        if not isinstance(ids, list) or not ids or not all(isinstance(d, str) for d in ids):
            errors.append(f"{where}: relevant_doc_ids must be a non-empty list of doc ids")
            continue
        if len(set(ids)) != len(ids):
            errors.append(f"{where}: relevant_doc_ids lists a document twice")
        for doc_id in ids:
            if doc_id not in known_doc_ids:
                hint = (f" (did you mean atlas:{doc_id}?)"
                        if f"atlas:{doc_id}" in known_doc_ids else "")
                errors.append(f"{where}: {doc_id!r} is not a doc_id in documents{hint}")
    return errors


def load_questions(conn: sqlite3.Connection, eval_dir: Path = EVAL_DIR) -> list[dict]:
    """Validate every question file, then make eval_questions and
    eval_relevance mirror the files exactly (the files are the source of truth
    for questions; the tables are rebuilt from them in one transaction)."""
    files = question_files(eval_dir)
    if not files:
        raise SystemExit(f"no question files in {eval_dir}/ (see eval/README.md for the format)")
    known = {r[0] for r in conn.execute("SELECT doc_id FROM documents")}
    if not known:
        raise SystemExit("documents is empty; run `python -m rag.build` first")
    try:
        questions = [q for path in files for q in parse_question_file(path)]
    except ValueError as e:
        raise SystemExit(str(e))
    errors = validate(questions, known)
    if errors:
        raise SystemExit("question files have problems; nothing was loaded:\n  "
                         + "\n  ".join(errors))
    with conn:    # one transaction: either all questions are replaced or none
        conn.execute("DELETE FROM eval_relevance")
        conn.execute("DELETE FROM eval_questions")
        conn.executemany(
            "INSERT INTO eval_questions (q_id, question, relevant_doc_ids, author, q_type)"
            " VALUES (?,?,?,?,?)",
            [(q["q_id"].strip(), q["question"].strip(), json.dumps(q["relevant_doc_ids"]),
              q["author"].strip(), q["q_type"]) for q in questions])
        conn.executemany(
            "INSERT INTO eval_relevance (q_id, doc_id) VALUES (?,?)",
            [(q["q_id"].strip(), d) for q in questions for d in q["relevant_doc_ids"]])
    return questions


def read_questions(conn: sqlite3.Connection, with_partner: bool = False) -> list[dict]:
    """Questions from the database, labels taken from the FK-enforced eval_relevance."""
    relevant: dict[str, list[str]] = {}
    for q_id, doc_id in conn.execute("SELECT q_id, doc_id FROM eval_relevance ORDER BY q_id, doc_id"):
        relevant.setdefault(q_id, []).append(doc_id)
    questions = [{"q_id": r["q_id"], "question": r["question"], "author": r["author"],
                  "q_type": r["q_type"], "relevant": relevant.get(r["q_id"], [])}
                 for r in conn.execute(      # own questions first, then the partner set
                     "SELECT * FROM eval_questions ORDER BY q_type = 'partner', q_id")]
    if not with_partner:
        questions = [q for q in questions if q["q_type"] != PARTNER_TYPE]
    if not questions:
        raise SystemExit("no evaluation questions loaded; write eval/questions_<name>.yaml, "
                         "then run `python -m rag.evaluate load`")
    return questions


def group_of(question: dict) -> str:
    return "partner" if question["q_type"] == PARTNER_TYPE else "own"


# ---------------------------------------------------------------- retrieval metrics

def first_relevant_rank(ranked_doc_ids: list[str], relevant: set[str]) -> int | None:
    """1-based rank of the first chunk whose document is labeled relevant."""
    for rank, doc_id in enumerate(ranked_doc_ids, start=1):
        if doc_id in relevant:
            return rank
    return None


def doc_recall_at_k(ranked_doc_ids: list[str], relevant: set[str], k: int) -> float:
    """Share of the labeled documents that appear among the top-k chunks."""
    return len(set(ranked_doc_ids[:k]) & relevant) / len(relevant)


def score_question(ranked_doc_ids: list[str], relevant, ks) -> dict:
    relevant, max_k = set(relevant), max(ks)
    rank = first_relevant_rank(ranked_doc_ids[:max_k], relevant)
    return {"first_rank": rank,
            "rr": 1.0 / rank if rank else 0.0,
            "recall": {k: doc_recall_at_k(ranked_doc_ids, relevant, k) for k in ks},
            "hit": {k: 1.0 if set(ranked_doc_ids[:k]) & relevant else 0.0 for k in ks}}


def aggregate(scores: list[dict], ks) -> dict:
    n = len(scores)
    return {"n": n,
            "mrr": sum(s["rr"] for s in scores) / n,
            "recall": {k: sum(s["recall"][k] for s in scores) / n for k in ks},
            "hit": {k: sum(s["hit"][k] for s in scores) / n for k in ks}}


def run_retrieval(searcher, questions: list[dict], mode: str, ks) -> list[dict]:
    """Score every question for one (embedding model, search mode)."""
    rows = []
    for q in questions:
        hits = searcher.search(q["question"], max(ks), mode)
        rows.append({**q, **score_question([h["doc_id"] for h in hits], q["relevant"], ks),
                     "top_doc": hits[0]["doc_id"] if hits else None})
    return rows


def built_models() -> list[str]:
    """Short names of the embedding models that have an index on disk."""
    from rag.index import paths_for   # imported here: it loads torch and faiss
    return [short for short in config.MODELS
            if paths_for(config.index_name(short))[0].exists()]


def _metric_header(ks) -> str:
    cols = [f"recall@{k}" for k in ks] + [f"hit@{k}" for k in ks] + [f"MRR@{max(ks)}"]
    return "| " + " | ".join(cols) + " |"


def _metric_cells(agg: dict, ks) -> str:
    cells = ([f"{agg['recall'][k]:.3f}" for k in ks] + [f"{agg['hit'][k]:.3f}" for k in ks]
             + [f"{agg['mrr']:.3f}"])
    return "| " + " | ".join(cells) + " |"


def retrieval_report(results: dict[str, list[dict]], ks) -> str:
    """Markdown for docs/eval_retrieval.md. `results` maps a configuration
    label such as 'minilm / hnsw' to its per-question rows."""
    ks = sorted(ks)
    first_label = next(iter(results))
    groups = [g for g in ("own", "partner")
              if any(group_of(r) == g for r in results[first_label])]
    counts = {g: sum(group_of(r) == g for r in results[first_label]) for g in groups}
    lines = [
        "# Retrieval evaluation", "",
        f"- corpus: ATLAS {config.ATLAS_RELEASE}; chunk config `{config.CHUNK_CONFIG}`",
        "- questions: " + ", ".join(f"{counts[g]} {g}" for g in groups)
        + ("" if "partner" in groups else " (partner questions held out; add --with-partner)"),
        f"- recall@k: share of a question's labeled documents found in the top-k chunks; "
        f"hit@k: at least one found; MRR@{max(ks)}: mean of 1/rank of the first chunk from a "
        f"labeled document (0 if none in the top {max(ks)}). Several chunks from one document count once.",
        "- produced by `python -m rag.evaluate retrieval`; do not edit by hand", ""]
    if counts.get("own", 0) < MIN_OWN_QUESTIONS and "own" in groups:
        lines += [f"**Note: only {counts['own']} own questions; the assignment requires at "
                  f"least {MIN_OWN_QUESTIONS}.**", ""]
    for g in groups:
        title = "Own questions" if g == "own" else "Partner questions (held out, never tuned on)"
        lines += [f"## {title} (n={counts[g]})", "",
                  "| configuration " + _metric_header(ks),
                  "|---" * (2 * len(ks) + 2) + "|"]
        for label, rows in results.items():
            agg = aggregate([r for r in rows if group_of(r) == g], ks)
            lines.append(f"| {label} " + _metric_cells(agg, ks))
        lines.append("")

    rows = results[first_label]
    own = [r for r in rows if group_of(r) == "own"]
    if own:
        lines += [f"## Own questions by type ({first_label})", "",
                  "| q_type | n " + _metric_header(ks), "|---" * (2 * len(ks) + 3) + "|"]
        for q_type in OWN_TYPES:
            subset = [r for r in own if r["q_type"] == q_type]
            if subset:
                lines.append(f"| {q_type} | {len(subset)} " + _metric_cells(aggregate(subset, ks), ks))
        lines.append("")

    lines += [f"## Per question ({first_label})", "",
              f"| q_id | q_type | labeled docs | first relevant rank | recall@{max(ks)} | top document returned |",
              "|---|---|---|---|---|---|"]
    for r in sorted(rows, key=lambda r: (group_of(r) == "partner", r["q_id"])):   # own first
        rank = r["first_rank"] if r["first_rank"] else f"miss (not in top {max(ks)})"
        lines.append(f"| {r['q_id']} | {r['q_type']} | {len(r['relevant'])} | {rank} | "
                     f"{r['recall'][max(ks)]:.2f} | {r['top_doc']} |")
    return "\n".join(lines) + "\n"


def evaluate_retrieval(models: list[str], modes: list[str], ks, with_partner: bool) -> str:
    from rag.search import Searcher   # imported here: it loads torch and faiss
    conn = connect()
    questions = read_questions(conn, with_partner)
    results: dict[str, list[dict]] = {}
    for model in models:
        searcher = Searcher(model, conn=conn)
        for mode in modes:
            results[f"{searcher.model_short} / {mode}"] = run_retrieval(searcher, questions, mode, ks)
    return retrieval_report(results, ks)


# ---------------------------------------------------------------- answer quality

JUDGE_SYSTEM = """\
You grade one answer produced by a question-answering system that was given numbered sources.
Return only a JSON object: {"answers_question": 0, "supported": 0, "notes": "one sentence"}

answers_question
  2 = fully answers the question
  1 = partly answers it, or answers a slightly different question
  0 = does not answer it, or says the sources do not answer it
supported
  2 = every factual claim is supported by the source it cites
  1 = some claims are unsupported, uncited, or cited to the wrong source
  0 = most claims are unsupported or there are no citations
If the answer says the sources do not answer the question, give supported 2 when that is
true of the sources shown and 0 when the sources do contain the answer.
Judge only against the sources shown, not against your own knowledge."""


def build_judge_messages(question: str, hits: list[dict], answer: str) -> list[dict]:
    user = (f"Question: {question}\n\nSources given to the system:\n\n"
            f"{generate.format_sources(hits)}\n\nAnswer to grade:\n{answer}")
    return [{"role": "system", "content": JUDGE_SYSTEM}, {"role": "user", "content": user}]


def parse_judge(text: str) -> dict | None:
    """The judge's JSON, or None if it did not follow the format."""
    match = re.search(r"\{.*\}", text, re.DOTALL)
    if not match:
        return None
    try:
        data = json.loads(match.group(0))
    except json.JSONDecodeError:
        return None
    scores = {key: data.get(key) for key in ("answers_question", "supported")}
    if not all(isinstance(v, int) and not isinstance(v, bool) and v in (0, 1, 2)
               for v in scores.values()):
        return None
    return {**scores, "notes": str(data.get("notes", ""))}


def answer_row(question: dict, result: dict, judgement: dict | None) -> dict:
    """One line of the answers file: the answer plus its automatic checks."""
    relevant = set(question["relevant"])
    cited_docs = list(dict.fromkeys(c["doc_id"] for c in result["cited"]))   # each document once
    return {
        "q_id": question["q_id"], "group": group_of(question), "q_type": question["q_type"],
        "question": question["question"], "relevant_doc_ids": question["relevant"],
        "retrieved_doc_ids": [h["doc_id"] for h in result["hits"]],
        "retrieved_chunk_ids": [h["chunk_id"] for h in result["hits"]],
        "answer": result["answer"],
        "cited_doc_ids": cited_docs,
        "invalid_citations": result["invalid_citations"],
        "has_citation": bool(result["cited"]),
        "retrieved_relevant": bool(relevant & {h["doc_id"] for h in result["hits"]}),
        "cited_relevant": bool(relevant & set(cited_docs)),
        "no_answer": generate.NO_ANSWER in (result["answer"] or ""),
        "judge": judgement,
        "retrieval_ms": round(result["retrieval_ms"], 1),
        "generation_ms": round(result["generation_ms"], 1),
    }


def with_retries(llm, attempts: int = 3, wait_s: float = 2.0):
    """Wrap an LLM function so one dropped request does not lose a whole run."""
    def call(messages):
        for attempt in range(1, attempts + 1):
            try:
                return llm(messages)
            except RuntimeError:
                if attempt == attempts:
                    raise
                time.sleep(wait_s * attempt)
    return call


def run_answers(searcher, questions: list[dict], k: int, mode: str,
                llm=None, judge: bool = True, judge_llm=None) -> list[dict]:
    """Generate (and optionally judge) an answer for every question.

    `judge_llm` grades the answers; it defaults to `llm`. Passing a different
    model keeps a model from grading its own answers.
    """
    llm = llm or generate.call_llm
    judge_llm = judge_llm or llm
    rows = []
    for i, q in enumerate(questions, start=1):
        result = generate.answer_question(q["question"], searcher, k, mode, llm=llm)
        judgement = None
        if judge:
            judgement = parse_judge(judge_llm(build_judge_messages(q["question"], result["hits"],
                                                                   result["answer"])))
        rows.append(answer_row(q, result, judgement))
        print(f"  [{i}/{len(questions)}] {q['q_id']}")
    return rows


def _share(rows: list[dict], key: str) -> str:
    return f"{sum(bool(r[key]) for r in rows) / len(rows):.2f}"


def _judge_mean(rows: list[dict], key: str) -> str:
    scored = [r["judge"][key] for r in rows if r["judge"]]
    return f"{sum(scored) / len(scored):.2f}" if scored else "-"


def judge_settings(judge_model: str | None) -> dict | None:
    """Endpoint settings for the judge: the answer endpoint, with the judge's
    model name if one is given. None when no endpoint is configured."""
    settings = generate.llm_settings()
    if settings is None:
        return None
    return {**settings, "model": judge_model} if judge_model else settings


def model_digest(base_url: str, model: str, timeout: float = 5.0) -> str | None:
    """The model's version digest, if the server is Ollama (GET /api/tags).

    The OpenAI-compatible API names a model but not its version; Ollama's own
    API also gives a digest, so a rerun can confirm it used the same weights.
    Any other server, or any error, gives None.
    """
    root = re.sub(r"/(v1/?)?(chat/completions)?/?$", "", base_url.rstrip("/"))
    try:
        with urllib.request.urlopen(f"{root}/api/tags", timeout=timeout) as response:
            tags = json.load(response).get("models", [])
    except (urllib.error.URLError, OSError, ValueError, AttributeError):
        return None
    for tag in tags:
        if model in (tag.get("name"), tag.get("model")) and tag.get("digest"):
            return str(tag["digest"])[:12]
    return None


def describe_model(settings: dict) -> str:
    digest = model_digest(settings["base_url"], settings["model"])
    return f"`{settings['model']}`" + (f" (digest {digest})" if digest else "")


def answers_report(rows: list[dict], tag: str, judged: bool,
                   models: dict[str, str] | None = None) -> str:
    """`models` maps a role ('answers', 'judge') to a model description."""
    groups = [g for g in ("own", "partner") if any(r["group"] == g for r in rows)]
    lines = [
        f"# Answer quality: {tag}", "",
        f"- corpus: ATLAS {config.ATLAS_RELEASE}; chunk config `{config.CHUNK_CONFIG}`; "
        f"{len(rows)} questions",
        *(f"- {role} model: {name}" for role, name in (models or {}).items()),
        "- automatic checks: share of answers that cite a source, cite a source that was not "
        "in the prompt, cite a labeled document, or say the sources do not answer",
        "- judge scores are 0-2 from an LLM judge (rubric in rag/evaluate.py); spot-check them "
        f"by hand with docs/eval_spotcheck_{tag}.md",
        "- produced by `python -m rag.evaluate answers`; do not edit by hand", "",
        "| group | n | answers question (0-2) | supported (0-2) | cites a source | invalid citation "
        "| retrieved a labeled doc | cites a labeled doc | says no answer |",
        "|---|---|---|---|---|---|---|---|---|"]
    for g in groups:
        sub = [r for r in rows if r["group"] == g]
        invalid = f"{sum(bool(r['invalid_citations']) for r in sub) / len(sub):.2f}"
        lines.append(f"| {g} | {len(sub)} | {_judge_mean(sub, 'answers_question')} | "
                     f"{_judge_mean(sub, 'supported')} | {_share(sub, 'has_citation')} | {invalid} | "
                     f"{_share(sub, 'retrieved_relevant')} | {_share(sub, 'cited_relevant')} | "
                     f"{_share(sub, 'no_answer')} |")
    if judged:
        unparsed = sum(r["judge"] is None for r in rows)
        if unparsed:
            lines += ["", f"The judge reply could not be parsed for {unparsed} answers; "
                          "they are left out of the judge means."]
        weak = [r for r in rows if r["judge"] and
                (r["judge"]["answers_question"] < 2 or r["judge"]["supported"] < 2)]
        lines += ["", "## Answers the judge marked down (start the failure analysis here)", "",
                  "| q_id | group | answers | supported | retrieved a labeled doc | judge note |",
                  "|---|---|---|---|---|---|"]
        for r in weak:
            note = r["judge"]["notes"].replace("|", "/").replace("\n", " ")
            lines.append(f"| {r['q_id']} | {r['group']} | {r['judge']['answers_question']} | "
                         f"{r['judge']['supported']} | {'yes' if r['retrieved_relevant'] else 'no'} | {note} |")
    return "\n".join(lines) + "\n"


def spotcheck_sheet(rows: list[dict], tag: str, sample: int, seed: int = 0) -> str:
    """A seeded random sample for a team member to grade by hand."""
    picked = random.Random(seed).sample(rows, min(sample, len(rows)))
    lines = [f"# Spot check: {tag}", "",
             f"{len(picked)} of {len(rows)} answers, sampled with seed {seed}. For each one, read the "
             "answer against the cited sources (chunk text: `python -m rag.generate \"<question>\" --echo`), "
             "fill in your own 0-2 scores using the judge rubric in rag/evaluate.py, and note any "
             "disagreement with the judge. Report the agreement rate.", ""]
    for r in sorted(picked, key=lambda r: r["q_id"]):
        judge = (f"answers {r['judge']['answers_question']}, supported {r['judge']['supported']} "
                 f"({r['judge']['notes']})" if r["judge"] else "not judged")
        lines += [f"## {r['q_id']} ({r['group']}, {r['q_type']})", "",
                  f"**Question:** {r['question']}", "",
                  f"**Answer:** {r['answer']}", "",
                  f"- labeled documents: {', '.join(r['relevant_doc_ids'])}",
                  f"- cited documents: {', '.join(r['cited_doc_ids']) or 'none'}",
                  f"- judge: {judge}",
                  "- human grader: ______  answers (0-2): __  supported (0-2): __  agree with judge? __",
                  "- notes: ", ""]
    return "\n".join(lines) + "\n"


def evaluate_answers(model: str, mode: str, k: int, judge: bool, sample: int,
                     with_partner: bool, judge_model: str | None = None) -> list[Path]:
    answer_settings = generate.llm_settings()
    if answer_settings is None:
        raise SystemExit("LLM_BASE_URL is not set; answer evaluation needs the course endpoint "
                         "or a local OpenAI-compatible server")
    if not answer_settings["model"]:
        raise SystemExit("LLM_MODEL is not set")
    grader_settings = judge_settings(judge_model)
    models = {"answers": describe_model(answer_settings)}
    if judge:
        models["judge"] = describe_model(grader_settings)
        if grader_settings["model"] == answer_settings["model"]:
            models["judge"] += " (same model as the answers: it grades its own output)"
    from rag.search import Searcher   # imported here: it loads torch and faiss
    conn = connect()
    questions = read_questions(conn, with_partner)
    searcher = Searcher(model, conn=conn)
    tag = f"{searcher.model_short}_{mode}_k{k}"
    print(f"answering {len(questions)} questions ({tag}); " + "; ".join(
        f"{role}: {name}" for role, name in models.items()))
    try:
        rows = run_answers(
            searcher, questions, k, mode,
            llm=with_retries(lambda m: generate.call_llm(m, settings=answer_settings)),
            judge=judge,
            judge_llm=with_retries(lambda m: generate.call_llm(m, settings=grader_settings)))
    except RuntimeError as e:
        raise SystemExit(f"answer evaluation stopped: {e}")
    DOCS_DIR.mkdir(exist_ok=True)
    outputs = {DOCS_DIR / f"eval_answers_{tag}.jsonl":
                   "".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows),
               DOCS_DIR / f"eval_answers_{tag}.md": answers_report(rows, tag, judge, models),
               DOCS_DIR / f"eval_spotcheck_{tag}.md": spotcheck_sheet(rows, tag, sample)}
    for path, text in outputs.items():
        path.write_text(text, encoding="utf-8")
    return list(outputs)


# ---------------------------------------------------------------- command line

def main() -> None:
    ap = argparse.ArgumentParser(description="Load evaluation questions and score the pipeline.")
    sub = ap.add_subparsers(dest="command", required=True)

    sub.add_parser("load", help="eval/questions_* -> eval_questions, eval_relevance")

    r = sub.add_parser("retrieval", help="recall@k, hit@k and MRR per configuration")
    r.add_argument("--model", action="append",
                   help="embedding model(s); default: every model with a built index")
    r.add_argument("--mode", action="append", choices=["hnsw", "exact"],
                   help="search mode(s); default: both")
    r.add_argument("-k", type=int, nargs="+", default=list(DEFAULT_KS))
    r.add_argument("--with-partner", action="store_true",
                   help="include the held-out partner questions (final runs only)")

    a = sub.add_parser("answers", help="generate, check and judge an answer per question")
    a.add_argument("--model", default=config.DEFAULT_MODEL)
    a.add_argument("--mode", choices=["hnsw", "exact"], default="hnsw")
    a.add_argument("-k", type=int, default=generate.DEFAULT_K)
    a.add_argument("--no-judge", action="store_true", help="skip the LLM judge")
    a.add_argument("--judge-model", default=os.environ.get("LLM_JUDGE_MODEL", "").strip() or None,
                   help="model that grades the answers, on the same endpoint "
                        "(default: $LLM_JUDGE_MODEL, else the answer model $LLM_MODEL)")
    a.add_argument("--sample", type=int, default=8, help="answers on the spot-check sheet")
    a.add_argument("--with-partner", action="store_true",
                   help="include the held-out partner questions (final runs only)")
    args = ap.parse_args()

    if args.command == "load":
        questions = load_questions(connect())
        own = sum(q["q_type"] != PARTNER_TYPE for q in questions)
        print(f"loaded {len(questions)} questions ({own} own, {len(questions) - own} partner)")
        if own < MIN_OWN_QUESTIONS:
            print(f"note: the assignment requires at least {MIN_OWN_QUESTIONS} own questions")
    elif args.command == "retrieval":
        models = args.model or built_models()
        if not models:
            raise SystemExit("no index built; run `python -m rag.build` first")
        report = evaluate_retrieval(models, args.mode or ["hnsw", "exact"], args.k,
                                    args.with_partner)
        print(report)
        DOCS_DIR.mkdir(exist_ok=True)
        out = DOCS_DIR / "eval_retrieval.md"
        out.write_text(report, encoding="utf-8")
        print(f"wrote {out.relative_to(config.ROOT)}")
    else:
        for path in evaluate_answers(args.model, args.mode, args.k, not args.no_judge,
                                     args.sample, args.with_partner, args.judge_model):
            print(f"wrote {path.relative_to(config.ROOT)}")


if __name__ == "__main__":
    main()
