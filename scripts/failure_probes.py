"""Failure analysis: run the stress-test probes, write docs/failure_probes.{jsonl,md}.

AI-assisted: written with Claude Code (Anthropic); reviewed by the team.

Run:  python scripts/failure_probes.py [--model minilm --model bge] [-k 5]
      (needs LLM_BASE_URL / LLM_MODEL, see README "Local model")

The probes in eval/probes_*.yaml are written by team members to make the
pipeline fail on purpose. They are NOT evaluation questions: rag.evaluate only
loads eval/questions_*, so probes never enter the reported metrics.

For each probe and each embedding model this records
  - retrieval: the top 10 chunks (document, chunk type, score) and the rank of
    each expected document, so a failure can be placed at a stage;
  - generation: the answer from the top-k chunks, its citations, and whether
    it gave the "no answer" sentence.
The automatic check is only a first pass: a probe with no expected documents
should be refused; a probe with expected documents should be answered and cite
at least one of them. The failure analysis itself is done by reading the
answers, which this report prints in full.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import yaml

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from rag import config, generate  # noqa: E402
from rag.db import connect  # noqa: E402
from rag.evaluate import built_models, describe_model, with_retries  # noqa: E402

EVAL_DIR = config.ROOT / "eval"
DOCS_DIR = config.ROOT / "docs"
RETRIEVE_DEPTH = 10


def load_probes(conn) -> list[dict]:
    known = {r[0] for r in conn.execute("SELECT doc_id FROM documents")}
    probes, problems = [], []
    for path in sorted(EVAL_DIR.glob("probes_*.yaml")):
        data = yaml.safe_load(path.read_text()) or {}
        for p in data.get("probes", []):
            p = {**p, "author": data.get("author", ""), "file": path.name,
                 "expected_doc_ids": list(p.get("expected_doc_ids") or [])}
            for doc_id in p["expected_doc_ids"]:
                if doc_id not in known:
                    problems.append(f"{path.name} {p.get('p_id')}: unknown doc_id {doc_id}")
            probes.append(p)
    ids = [p["p_id"] for p in probes]
    problems += [f"duplicate p_id {i}" for i in sorted({i for i in ids if ids.count(i) > 1})]
    if problems:
        raise SystemExit("probe files have problems:\n  " + "\n  ".join(problems))
    return probes


def first_ranks(doc_ids: list[str], expected: list[str]) -> dict[str, int | None]:
    return {d: (doc_ids.index(d) + 1 if d in doc_ids else None) for d in expected}


def run_probe(probe: dict, searcher, k: int, llm) -> dict:
    deep = searcher.search(probe["question"], RETRIEVE_DEPTH, "hnsw")
    result = generate.answer_question(probe["question"], searcher, k, "hnsw", llm=llm)
    expected = probe["expected_doc_ids"]
    cited = list(dict.fromkeys(c["doc_id"] for c in result["cited"]))
    refused = generate.NO_ANSWER in (result["answer"] or "")
    if expected:
        as_expected = (not refused) and bool(set(expected) & set(cited))
    else:
        as_expected = refused
    return {
        "p_id": probe["p_id"], "category": probe["category"], "question": probe["question"],
        "model": searcher.model_short, "k": k, "expected_doc_ids": expected,
        "expected_rank_top10": first_ranks([h["doc_id"] for h in deep], expected),
        "top10": [{"rank": h["rank"], "score": round(float(h["score"]), 3),
                   "doc_id": h["doc_id"], "title": h["title"], "unit_type": h["unit_type"],
                   "chunk_id": h["chunk_id"]} for h in deep],
        "answer": result["answer"], "cited_doc_ids": cited,
        "invalid_citations": result["invalid_citations"], "refused": refused,
        "behaved_as_expected": as_expected,
    }


def _rank_cell(ranks: dict) -> str:
    if not ranks:
        return "n/a (not in corpus)"
    return ", ".join(f"{d.removeprefix('atlas:')}: {r if r else 'miss'}" for d, r in ranks.items())


def report(rows: list[dict], probes: list[dict], k: int, answer_model: str) -> str:
    out = ["# Failure-analysis probes", "",
           f"- corpus: ATLAS {config.ATLAS_RELEASE}; chunk config `{config.CHUNK_CONFIG}`; "
           f"HNSW; top {k} chunks go to the generator",
           f"- answers model: {answer_model}",
           f"- probes: {len(probes)}, written by team members to make the pipeline fail "
           "(eval/probes_*.yaml); not part of the evaluation metrics",
           "- expected rank: rank of the first chunk from each expected document in the top "
           f"{RETRIEVE_DEPTH} (miss = not there; ranks above {k} never reach the generator)",
           "- as expected (automatic, first pass only): no expected documents -> refused; "
           "otherwise answered and cited an expected document",
           "- produced by `python scripts/failure_probes.py`; do not edit by hand", "",
           "## Summary", "",
           "| probe | category | model | expected rank | top-1 score | refused | cited | as expected |",
           "|---|---|---|---|---|---|---|---|"]
    for r in rows:
        cited = ", ".join(d.removeprefix("atlas:") for d in r["cited_doc_ids"]) or "-"
        out.append(f"| {r['p_id']} | {r['category']} | {r['model']} | "
                   f"{_rank_cell(r['expected_rank_top10'])} | {r['top10'][0]['score']:.3f} | "
                   f"{'yes' if r['refused'] else 'no'} | {cited} | "
                   f"{'yes' if r['behaved_as_expected'] else '**no**'} |")
    out.append("")
    for p in probes:
        out += [f"## {p['p_id']}: {p['category']}", "", f"> {p['question']}", "",
                "Expected documents: " + (", ".join(p["expected_doc_ids"]) or
                                         "none (the answer is not in the corpus)"), ""]
        for r in (r for r in rows if r["p_id"] == p["p_id"]):
            out += [f"### {r['model']}", "", "| rank | score | document | chunk type |",
                    "|---|---|---|---|"]
            exp = set(r["expected_doc_ids"])
            for h in r["top10"]:
                mark = " **(expected)**" if h["doc_id"] in exp else ""
                out.append(f"| {h['rank']} | {h['score']:.3f} | {h['doc_id']} {h['title']}{mark} "
                           f"| {h['unit_type']} |")
            answer = (r["answer"] or "").replace("\n", "\n> ")
            out += ["", "Answer:", "", f"> {answer}", ""]
            if r["invalid_citations"]:
                out += [f"Invalid citations: {r['invalid_citations']}", ""]
    return "\n".join(out)


def main() -> None:
    ap = argparse.ArgumentParser(description="Run failure-analysis probes.")
    ap.add_argument("--model", action="append", help="embedding model (repeatable; "
                    "default: every model with a built index)")
    ap.add_argument("-k", type=int, default=generate.DEFAULT_K)
    args = ap.parse_args()

    settings = generate.llm_settings()
    if settings is None or not settings["model"]:
        raise SystemExit("set LLM_BASE_URL and LLM_MODEL (README, 'Local model')")
    conn = connect()
    probes = load_probes(conn)
    if not probes:
        raise SystemExit("no probes found in eval/probes_*.yaml")

    from rag.search import Searcher   # imported here: it loads torch and faiss

    llm = with_retries(generate.call_llm)
    rows = []
    for model in args.model or built_models():
        searcher = Searcher(model, conn=conn)
        for p in probes:
            rows.append(run_probe(p, searcher, args.k, llm))
            print(f"  {model} {p['p_id']}")

    DOCS_DIR.mkdir(exist_ok=True)
    (DOCS_DIR / "failure_probes.jsonl").write_text(
        "".join(json.dumps(r) + "\n" for r in rows))
    (DOCS_DIR / "failure_probes.md").write_text(
        report(rows, probes, args.k, describe_model(settings)) + "\n")
    print("wrote docs/failure_probes.md and docs/failure_probes.jsonl")


if __name__ == "__main__":
    main()
