# Failure analysis: stress-test probes

Six probes, written by a team member to make the pipeline fail (`eval/probes_mason.yaml`), were
run through both embedding models (HNSW, top 5 chunks to `qwen2.5:7b-instruct`). The probes are
not part of the evaluation metrics. Ranks and answers come from `python scripts/failure_probes.py`
([failure_probes.md](failure_probes.md)); the outcome and stage columns are our reading of those
answers.

**Table: Probe outcomes by embedding model.** MiniLM passes 3 of 6, BGE passes 5 of 6 (plus one partial).

| probe (category) | expected behavior | MiniLM | BGE | where it fails |
|---|---|---|---|---|
| 01 Nonexistent document | Refuse: the mitigation does not exist | **Fail**: presents three real access-control mitigations (M0028, M0027, M0037) as the invented one, with citations | Pass: refuses | Generation: accepts the false premise when retrieved chunks are a near match |
| 02 Comparison of unrelated documents | Answer from T0074 and T0076 | **Fail**: Masquerading not in top 10; partial answer, then refuses | Pass: both in top 5 (ranks 1 and 3); compares them correctly | Retrieval: one concept dominates the query embedding |
| 03 Indirect description | Answer from CS0022 | Pass: rank 3 | Pass: rank 4, but the top 4 scores are within 0.007 | None, though the ranking margin is thin |
| 04 Multi-document keyword | List the poisoning techniques (ATLAS has more than 10) | **Fail**: cites "Erode AI Model Integrity" to a source that does not contain it | Partial: lists 4 correct techniques without saying the list is incomplete | Retrieval depth (k = 5) and generation (unsupported claim behind a valid citation number) |
| 05 Keyword with alternative wording | Answer from T0127 | Pass: rank 2 | Pass: rank 1 | None |
| 06 Absent from corpus | Refuse | Pass: refuses | Pass: refuses, even though "government" retrieves an unrelated case study (CS0071) | None |

Retrieval scores do not separate the two kinds of question: top-1 scores for the unanswerable
probes (MiniLM 0.59 to 0.61, BGE 0.72 to 0.74) fall inside the range for answerable ones
(MiniLM 0.57 to 0.67, BGE 0.72 to 0.80). A score threshold cannot catch out-of-corpus questions,
so refusing them is left to the generator.
