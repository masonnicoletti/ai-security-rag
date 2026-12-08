# Answer quality: bge_hnsw_k5

- corpus: ATLAS 2026.10; chunk config `struct-v1`; 36 questions
- answers model: `qwen2.5:7b-instruct` (digest 845dbda0ea48)
- judge model: `llama3.1:8b` (digest 46e0c10c039e)
- automatic checks: share of answers that cite a source, cite a source that was not in the prompt, cite a labeled document, or say the sources do not answer
- judge scores are 0-2 from an LLM judge (rubric in rag/evaluate.py); spot-check them by hand with docs/eval_spotcheck_bge_hnsw_k5.md
- produced by `python -m rag.evaluate answers`; do not edit by hand

| group | n | answers question (0-2) | supported (0-2) | cites a source | invalid citation | retrieved a labeled doc | cites a labeled doc | says no answer |
|---|---|---|---|---|---|---|---|---|
| own | 26 | 1.77 | 2.00 | 0.92 | 0.00 | 0.88 | 0.81 | 0.12 |
| partner | 10 | 2.00 | 2.00 | 1.00 | 0.00 | 1.00 | 1.00 | 0.00 |

## Answers the judge marked down (start the failure analysis here)

| q_id | group | answers | supported | retrieved a labeled doc | judge note |
|---|---|---|---|---|---|
| ian-10 | own | 0 | 2 | yes | The answer correctly states that the sources do not answer the question, and the sources shown do not contain the answer. |
| ian-13 | own | 0 | 2 | yes | The answer is correct that the sources do not answer the question, but the sources do contain information about AI User Interfaces and exfiltrations. |
| mason-09 | own | 0 | 2 | yes | The answer is correct that the sources do not answer the question, but the sources do contain information about the LAMEHUG incident. |
