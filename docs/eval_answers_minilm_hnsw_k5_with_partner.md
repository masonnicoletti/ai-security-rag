# Answer quality: minilm_hnsw_k5

- corpus: ATLAS 2026.10; chunk config `struct-v1`; 36 questions
- answers model: `qwen2.5:7b-instruct` (digest 845dbda0ea48)
- judge model: `llama3.1:8b` (digest 46e0c10c039e)
- automatic checks: share of answers that cite a source, cite a source that was not in the prompt, cite a labeled document, or say the sources do not answer
- judge scores are 0-2 from an LLM judge (rubric in rag/evaluate.py); spot-check them by hand with docs/eval_spotcheck_minilm_hnsw_k5.md
- produced by `python -m rag.evaluate answers`; do not edit by hand

| group | n | answers question (0-2) | supported (0-2) | cites a source | invalid citation | retrieved a labeled doc | cites a labeled doc | says no answer |
|---|---|---|---|---|---|---|---|---|
| own | 26 | 1.77 | 2.00 | 0.92 | 0.00 | 0.81 | 0.81 | 0.12 |
| partner | 10 | 1.60 | 2.00 | 0.80 | 0.00 | 1.00 | 0.80 | 0.20 |

## Answers the judge marked down (start the failure analysis here)

| q_id | group | answers | supported | retrieved a labeled doc | judge note |
|---|---|---|---|---|---|
| ian-10 | own | 0 | 2 | yes | The answer is correct that the sources do not answer the question, but it would be more accurate to say that the sources do not provide examples of tools or services that can be impersonated, rather than saying they do not answer the question. |
| mason-09 | own | 0 | 2 | no | The answer is correct that the sources do not answer the question, and the sources provided do not mention any countries involved in the LAMEHUG incident. |
| mason-11 | own | 0 | 2 | no | The answer is correct that the sources do not answer the question, but the sources do contain information about ATLAS software and related objects, so supported is 2. |
| partner-05 | partner | 0 | 2 | yes | The answer says the sources do not answer the question, which is true based on the provided sources. |
| partner-07 | partner | 0 | 2 | yes | The sources do not answer the question, but the answer is correct. |
