"""Unit tests for rag/evaluate.py.

AI-assisted: written with Claude Code (Anthropic); reviewed by the team.

These need no built database and no embedding model. They use a temporary
database, a fake searcher and a fake LLM. The questions below are placeholders
for testing the loader and the arithmetic; they are not evaluation questions.

Run:  .venv/bin/python -m pytest -q tests/test_evaluate.py
"""

from __future__ import annotations

import json

import pytest

from rag import evaluate as ev
from rag import generate
from rag.db import connect

DOCS = ["atlas:AML.T9001", "atlas:AML.T9002", "atlas:AML.T9003"]


@pytest.fixture
def conn(tmp_path):
    """An empty database with the real schema and three placeholder documents."""
    conn = connect(tmp_path / "test.db")
    conn.executemany(
        "INSERT INTO documents (doc_id, source, source_version, object_type, title, "
        "ingested_at, license, description, attributes) VALUES (?,?,?,?,?,?,?,?,?)",
        [(d, "test", "2026.10", "technique", f"Doc {i}", "2026-01-01T00:00:00+00:00",
          "Apache-2.0", "placeholder", "{}") for i, d in enumerate(DOCS)])
    conn.commit()
    return conn


def write_yaml(folder, name, author, questions):
    lines = [f"author: {author}", "questions:"]
    for q in questions:
        lines += [f"  - q_id: {q['q_id']}", f"    q_type: {q.get('q_type', 'attack')}",
                  f"    question: {q.get('question', 'placeholder question')}",
                  f"    relevant_doc_ids: [{', '.join(q['docs'])}]"]
    path = folder / name
    path.write_text("\n".join(lines) + "\n")
    return path


# ---------------------------------------------------------------- metrics

def test_lecture_example_hit_and_mrr():
    """First relevant source at rank 1, rank 3 and outside the top 3."""
    ks = (3,)
    scores = [ev.score_question(["a", "x", "y"], {"a"}, ks),
              ev.score_question(["x", "y", "b"], {"b"}, ks),
              ev.score_question(["x", "y", "z"], {"c"}, ks)]
    agg = ev.aggregate(scores, ks)
    assert agg["hit"][3] == pytest.approx(2 / 3)
    assert agg["mrr"] == pytest.approx((1 + 1 / 3 + 0) / 3)
    assert [s["first_rank"] for s in scores] == [1, 3, None]


def test_several_chunks_from_one_document_count_once():
    ranked = ["a", "a", "b"]          # two chunks of document a, then one of b
    score = ev.score_question(ranked, {"a", "b"}, (1, 2, 3))
    assert score["recall"] == {1: 0.5, 2: 0.5, 3: 1.0}
    assert score["hit"] == {1: 1.0, 2: 1.0, 3: 1.0}
    assert score["rr"] == 1.0


def test_relevant_document_below_the_largest_k_is_a_miss():
    score = ev.score_question(["x", "y", "a"], {"a"}, (1, 2))
    assert score["first_rank"] is None and score["rr"] == 0.0
    assert score["recall"] == {1: 0.0, 2: 0.0}


def test_recall_is_a_share_of_the_labeled_documents():
    assert ev.doc_recall_at_k(["a", "x", "b", "c"], {"a", "b", "c", "d"}, 3) == 0.5


# ---------------------------------------------------------------- question files

def test_parse_yaml_applies_file_author_and_per_question_override(tmp_path):
    path = tmp_path / "questions_someone.yaml"
    path.write_text("author: File Author\nquestions:\n"
                    "  - q_id: s-01\n    q_type: defense\n    question: placeholder one\n"
                    "    relevant_doc_ids: [atlas:AML.T9001]\n"
                    "  - q_id: s-02\n    q_type: attack\n    question: placeholder two\n"
                    "    author: Other Author\n    relevant_doc_ids: [atlas:AML.T9002, atlas:AML.T9003]\n")
    first, second = ev.parse_question_file(path)
    assert first["author"] == "File Author" and first["q_type"] == "defense"
    assert second["author"] == "Other Author"
    assert second["relevant_doc_ids"] == ["atlas:AML.T9002", "atlas:AML.T9003"]
    assert first["file"] == "questions_someone.yaml"


def test_partner_file_is_forced_to_partner_type_and_jsonl_is_accepted(tmp_path):
    path = tmp_path / "questions_partner.jsonl"
    path.write_text(json.dumps({"q_id": "p1", "question": "placeholder", "author": "Partner Team",
                                "relevant_doc_ids": ["atlas:AML.T9001"], "q_type": "attack"}) + "\n\n")
    (question,) = ev.parse_question_file(path)
    assert question["q_type"] == "partner" and question["author"] == "Partner Team"
    assert ev.validate([question], set(DOCS)) == []


def test_malformed_files_name_the_file(tmp_path):
    bad = tmp_path / "questions_bad.yaml"
    bad.write_text("- just\n- a list\n")
    with pytest.raises(ValueError, match="questions_bad.yaml"):
        ev.parse_question_file(bad)
    bad_jsonl = tmp_path / "questions_bad.jsonl"
    bad_jsonl.write_text('{"q_id": "x"\n')
    with pytest.raises(ValueError, match="line 1"):
        ev.parse_question_file(bad_jsonl)


def test_validate_reports_every_problem():
    def q(**over):
        base = {"q_id": "a-01", "question": "placeholder", "author": "A", "q_type": "attack",
                "relevant_doc_ids": ["atlas:AML.T9001"], "file": "questions_a.yaml"}
        return {**base, **over}
    known = set(DOCS)
    assert ev.validate([q()], known) == []
    errors = ev.validate([
        q(), q(),                                              # duplicate q_id
        q(q_id="a-02", relevant_doc_ids=["AML.T9002"]),        # missing atlas: prefix
        q(q_id="a-03", relevant_doc_ids=["atlas:AML.T0000"]),  # unknown document
        q(q_id="a-04", q_type="partner"),                      # partner type outside the partner file
        q(q_id="a-05", q_type="other"),
        q(q_id="a-06", author=" "),
        q(q_id="a-07", question=None),
        q(q_id="a-08", relevant_doc_ids=[]),
        q(q_id="a-09", relevant_doc_ids=["atlas:AML.T9001", "atlas:AML.T9001"]),
        q(q_id=7),
    ], known)
    text = "\n".join(errors)
    assert len(errors) == 10
    assert "a-01: q_id is also used in questions_a.yaml" in text
    assert "did you mean atlas:AML.T9002?" in text
    assert "'atlas:AML.T0000' is not a doc_id" in text
    assert "q_type 'other'" in text and "author is missing" in text
    assert "question text is missing" in text and "non-empty list" in text
    assert "lists a document twice" in text and "not text" in text
    assert "a-04: q_type 'partner' is only for eval/questions_partner.yaml" in text


# ---------------------------------------------------------------- loading into the database

def test_load_mirrors_the_files_and_reload_replaces(conn, tmp_path):
    write_yaml(tmp_path, "questions_a.yaml", "Author A",
               [{"q_id": "a-01", "docs": [DOCS[0]]}, {"q_id": "a-02", "docs": [DOCS[1], DOCS[2]]}])
    write_yaml(tmp_path, "questions_partner.yaml", "Partner Team", [{"q_id": "p-01", "docs": [DOCS[2]]}])
    (tmp_path / "README.md").write_text("not a question file")

    assert len(ev.load_questions(conn, tmp_path)) == 3
    rows = {r["q_id"]: dict(r) for r in conn.execute("SELECT * FROM eval_questions")}
    assert json.loads(rows["a-02"]["relevant_doc_ids"]) == [DOCS[1], DOCS[2]]
    assert rows["a-01"]["author"] == "Author A" and rows["p-01"]["q_type"] == "partner"
    assert conn.execute("SELECT COUNT(*) FROM eval_relevance").fetchone()[0] == 4
    assert conn.execute("PRAGMA foreign_key_check").fetchall() == []

    own = ev.read_questions(conn)
    assert [q["q_id"] for q in own] == ["a-01", "a-02"]          # partner held out by default
    assert own[1]["relevant"] == [DOCS[1], DOCS[2]]
    assert len(ev.read_questions(conn, with_partner=True)) == 3

    write_yaml(tmp_path, "questions_a.yaml", "Author A", [{"q_id": "a-01", "docs": [DOCS[1]]}])
    ev.load_questions(conn, tmp_path)                             # a-02 was removed from the file
    assert conn.execute("SELECT COUNT(*) FROM eval_questions").fetchone()[0] == 2
    assert ev.read_questions(conn)[0]["relevant"] == [DOCS[1]]


def test_invalid_file_loads_nothing_and_keeps_existing_rows(conn, tmp_path):
    write_yaml(tmp_path, "questions_a.yaml", "Author A", [{"q_id": "a-01", "docs": [DOCS[0]]}])
    ev.load_questions(conn, tmp_path)
    write_yaml(tmp_path, "questions_b.yaml", "Author B", [{"q_id": "b-01", "docs": ["atlas:AML.T0000"]}])
    with pytest.raises(SystemExit, match="nothing was loaded"):
        ev.load_questions(conn, tmp_path)
    assert [r[0] for r in conn.execute("SELECT q_id FROM eval_questions")] == ["a-01"]


def test_load_needs_question_files_and_read_needs_questions(conn, tmp_path):
    with pytest.raises(SystemExit, match="no question files"):
        ev.load_questions(conn, tmp_path)
    with pytest.raises(SystemExit, match="no evaluation questions loaded"):
        ev.read_questions(conn)


# ---------------------------------------------------------------- retrieval run and report

def chunk_hit(rank, doc_id):
    return {"rank": rank, "score": 1 - rank / 10, "doc_id": doc_id, "text": f"text of {doc_id}",
            "chunk_id": f"{doc_id}@2026.10#struct-v1:{rank:04d}", "title": doc_id,
            "object_type": "technique", "url": "https://example.invalid", "unit_type": "overview"}


class FakeSearcher:
    """Returns a fixed ranking of documents for each question text."""
    model_short = "fake"

    def __init__(self, rankings):
        self.rankings = rankings

    def search(self, query, k, mode):
        return [chunk_hit(i, d) for i, d in enumerate(self.rankings[query][:k], start=1)]


QUESTIONS = [
    {"q_id": "a-01", "question": "q one", "author": "A", "q_type": "attack", "relevant": [DOCS[0]]},
    {"q_id": "a-02", "question": "q two", "author": "A", "q_type": "defense", "relevant": [DOCS[1], DOCS[2]]},
    {"q_id": "p-01", "question": "q three", "author": "P", "q_type": "partner", "relevant": [DOCS[2]]},
]
RANKINGS = {"q one": [DOCS[0], DOCS[0], DOCS[1]],       # hit at rank 1
            "q two": [DOCS[0], DOCS[1], DOCS[0]],       # one of two labeled docs, at rank 2
            "q three": [DOCS[0], DOCS[1], DOCS[1]]}     # miss


def test_run_retrieval_and_report():
    rows = ev.run_retrieval(FakeSearcher(RANKINGS), QUESTIONS, "hnsw", (1, 3))
    assert [r["first_rank"] for r in rows] == [1, 2, None]
    assert rows[1]["recall"] == {1: 0.0, 3: 0.5}
    report = ev.retrieval_report({"fake / hnsw": rows}, (1, 3))
    assert "## Own questions (n=2)" in report and "## Partner questions" in report
    # own: recall@1 = (1+0)/2, recall@3 = (1+0.5)/2, hit@1 = 0.5, hit@3 = 1, MRR@3 = (1+0.5)/2
    assert "| fake / hnsw | 0.500 | 0.750 | 0.500 | 1.000 | 0.750 |" in report
    assert "| fake / hnsw | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 |" in report   # partner
    assert "| p-01 | partner | 1 | miss (not in top 3) |" in report
    assert "only 2 own questions" in report
    for line in report.splitlines():                     # every table row has its header's width
        if line.startswith("| fake / hnsw"):
            assert line.count("|") == 7


# ---------------------------------------------------------------- answers and judge

def test_parse_judge_accepts_only_the_expected_shape():
    good = 'Here you go: {"answers_question": 2, "supported": 1, "notes": "one claim uncited"}'
    assert ev.parse_judge(good) == {"answers_question": 2, "supported": 1, "notes": "one claim uncited"}
    assert ev.parse_judge("no json here") is None
    assert ev.parse_judge('{"answers_question": 3, "supported": 1}') is None
    assert ev.parse_judge('{"answers_question": true, "supported": 1}') is None
    assert ev.parse_judge('{"answers_question": 2}') is None
    assert ev.parse_judge("{not json}") is None


def fake_llm(messages):
    """Plays both roles: the judge (recognised by its system prompt) and the generator."""
    if messages[0]["content"] == ev.JUDGE_SYSTEM:
        return '{"answers_question": 2, "supported": 1, "notes": "ok"}'
    question = messages[1]["content"].split("Question: ")[1].split("\n")[0]
    return {"q one": "Claim [1].", "q two": "Claim [1]. More [9].", "q three": generate.NO_ANSWER}[question]


def test_run_answers_checks_citations_against_labels(capsys):
    rows = ev.run_answers(FakeSearcher(RANKINGS), QUESTIONS, k=3, mode="hnsw", llm=fake_llm)
    one, two, three = rows
    assert one["cited_doc_ids"] == [DOCS[0]] and one["cited_relevant"] and one["retrieved_relevant"]
    assert two["invalid_citations"] == [9]
    assert two["retrieved_relevant"] and not two["cited_relevant"]   # cited [1] = DOCS[0], not labeled
    assert three["no_answer"] and not three["has_citation"] and not three["retrieved_relevant"]
    assert all(r["judge"] == {"answers_question": 2, "supported": 1, "notes": "ok"} for r in rows)

    report = ev.answers_report(rows, "fake_hnsw_k3", judged=True)
    assert "| own | 2 | 2.00 | 1.00 | 1.00 | 0.50 | 1.00 | 0.50 | 0.00 |" in report
    assert "| partner | 1 | 2.00 | 1.00 | 0.00 | 0.00 | 0.00 | 0.00 | 1.00 |" in report
    assert "| a-01 | own | 2 | 1 | yes | ok |" in report

    sheet = ev.spotcheck_sheet(rows, "fake_hnsw_k3", sample=2, seed=0)
    assert sheet == ev.spotcheck_sheet(rows, "fake_hnsw_k3", sample=2, seed=0)   # seeded
    assert sheet.count("human grader:") == 2
    assert json.loads(json.dumps(rows)) == rows           # rows are plain JSON


def test_run_answers_without_judge_and_unparsed_judge():
    rows = ev.run_answers(FakeSearcher(RANKINGS), QUESTIONS[:1], k=3, mode="hnsw",
                          llm=fake_llm, judge=False)
    assert rows[0]["judge"] is None
    assert "| own | 1 | - | - |" in ev.answers_report(rows, "t", judged=False)
    rows = ev.run_answers(FakeSearcher(RANKINGS), QUESTIONS[:1], k=3, mode="hnsw",
                          llm=lambda m: "Claim [1]. not json")
    assert rows[0]["judge"] is None
    assert "could not be parsed for 1 answers" in ev.answers_report(rows, "t", judged=True)


def test_with_retries_retries_then_gives_up():
    calls = []

    def flaky(messages):
        calls.append(1)
        if len(calls) < 3:
            raise RuntimeError("dropped")
        return "ok"
    assert ev.with_retries(flaky, attempts=3, wait_s=0)([]) == "ok" and len(calls) == 3
    with pytest.raises(RuntimeError):
        ev.with_retries(lambda m: (_ for _ in ()).throw(RuntimeError("down")), attempts=2, wait_s=0)([])


def test_separate_judge_model_grades_the_answers():
    """With judge_llm given, answers come from `llm` and every grade from `judge_llm`."""
    answer_calls, judge_calls = [], []

    def answerer(messages):
        assert messages[0]["content"] != ev.JUDGE_SYSTEM, "the answer model was asked to judge"
        answer_calls.append(1)
        return fake_llm(messages)

    def judge(messages):
        assert messages[0]["content"] == ev.JUDGE_SYSTEM, "the judge was asked to answer"
        judge_calls.append(1)
        return '{"answers_question": 1, "supported": 2, "notes": "judge"}'

    rows = ev.run_answers(FakeSearcher(RANKINGS), QUESTIONS, k=3, mode="hnsw",
                          llm=answerer, judge_llm=judge)
    assert len(answer_calls) == len(judge_calls) == len(QUESTIONS)
    assert all(r["judge"]["notes"] == "judge" for r in rows)

    report = ev.answers_report(rows, "t", judged=True,
                               models={"answers": "`qwen`", "judge": "`llama` (digest abc)"})
    assert "- answers model: `qwen`" in report and "- judge model: `llama` (digest abc)" in report


def test_judge_settings_swap_only_the_model(monkeypatch):
    monkeypatch.setenv("LLM_BASE_URL", "http://localhost:11434/v1")
    monkeypatch.setenv("LLM_API_KEY", "k")
    monkeypatch.setenv("LLM_MODEL", "qwen")
    assert ev.judge_settings("llama") == {"base_url": "http://localhost:11434/v1",
                                          "api_key": "k", "model": "llama"}
    assert ev.judge_settings(None)["model"] == "qwen"
    monkeypatch.delenv("LLM_BASE_URL")
    assert ev.judge_settings("llama") is None


def test_model_digest_reads_ollama_tags_and_fails_quietly(monkeypatch):
    seen = []

    class Response:
        def __enter__(self):
            return self

        def __exit__(self, *exc):
            return False

        def read(self):
            return json.dumps({"models": [{"name": "llama3.1:8b", "digest": "46e0c10c039e1234"}]}).encode()

    def fake_urlopen(url, timeout):
        seen.append(url)
        return Response()

    monkeypatch.setattr(ev.urllib.request, "urlopen", fake_urlopen)
    for base in ("http://localhost:11434/v1", "http://localhost:11434/v1/chat/completions",
                 "http://localhost:11434/"):
        assert ev.model_digest(base, "llama3.1:8b") == "46e0c10c039e"
    assert set(seen) == {"http://localhost:11434/api/tags"}
    assert ev.model_digest("http://localhost:11434/v1", "not-pulled") is None

    def down(url, timeout):
        raise ev.urllib.error.URLError("refused")
    monkeypatch.setattr(ev.urllib.request, "urlopen", down)
    assert ev.model_digest("http://localhost:11434/v1", "llama3.1:8b") is None
