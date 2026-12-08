# Spot check: minilm_hnsw_k5

8 of 26 answers, sampled with seed 0. For each one, read the answer against the cited sources (chunk text: `python -m rag.generate "<question>" --echo`), fill in your own 0-2 scores using the judge rubric in rag/evaluate.py, and note any disagreement with the judge. Report the agreement rate.

## ian-02 (own, id-lookup)

**Question:** What technique could I filter for that tells me about targeted cloaking?

**Answer:** AI Targeted Cloaking (AML.T0134) is the technique you should filter for regarding targeted cloaking. [1]

- labeled documents: atlas:AML.T0134
- cited documents: atlas:AML.T0134
- judge: answers 2, supported 2 (The answer accurately identifies the technique for targeted cloaking and cites the correct source.)
- human grader: ______  answers (0-2): __  supported (0-2): __  agree with judge? __
- notes: 

## ian-09 (own, attack)

**Question:** Why would I worry about an attacker poisoning my RAG systems?

**Answer:** You should worry about an attacker poisoning your RAG systems because it can lead to the contamination of retrieval results with malicious content. This contamination can result in the inclusion of false or misleading information, as well as prompt injections with malicious instructions, in future reply-generation requests [3][5]. Such attacks can compromise the integrity and reliability of the information provided by the RAG system, potentially leading to reputational harm and other adverse effects [4].

- labeled documents: atlas:AML.T0070, atlas:AML.T0071
- cited documents: atlas:AML.T0070, atlas:AML.CS0024, atlas:AML.T0048.001
- judge: answers 2, supported 2 (The answer fully addresses the question and provides accurate information supported by the sources.)
- human grader: ______  answers (0-2): __  supported (0-2): __  agree with judge? __
- notes: 

## ian-13 (own, defense)

**Question:** Where, if any, does atlas recommend a way to defend against exfiltrations in AI User interfaces?

**Answer:** [2][4] The ATLAS sources recommend several mitigations for defending against exfiltrations in AI User Interfaces, including Generative AI Guardrails (AML.M0020) and AI Telemetry Logging and Monitoring (AML.M0024).

- labeled documents: atlas:AML.T0136
- cited documents: atlas:AML.T0136, atlas:AML.T0086
- judge: answers 2, supported 2 (The answer accurately identifies the sources that recommend mitigations for defending against exfiltrations in AI User Interfaces.)
- human grader: ______  answers (0-2): __  supported (0-2): __  agree with judge? __
- notes: 

## ian-14 (own, threat-model)

**Question:** What could go wrong with not securing your system prompt from an attack?

**Answer:** Not securing your system prompt could allow an adversary to craft malicious prompts that cause the AI system to act in unintended ways, potentially leading to data exfiltration, privilege escalation, or defense evasion [2][3][4][5]. These malicious prompts could be used to gain a foothold in the system or to target an unwitting user [3]. The effects of such prompt injections can persist throughout an interactive session with the AI system, and could result in the AI agent being triggered to perform actions that compromise the system's security [3][4][5].

- labeled documents: atlas:AML.T0069, atlas:AML.T0069.001, atlas:AML.T0069.002, atlas:AML.T0085.003
- cited documents: atlas:AML.T0051, atlas:AML.T0051.002, atlas:AML.CS0063
- judge: answers 2, supported 2 (The answer fully answers the question and every factual claim is supported by the sources it cites.)
- human grader: ______  answers (0-2): __  supported (0-2): __  agree with judge? __
- notes: 

## mason-02 (own, attack)

**Question:** What tactic involves attempting to steal artifacts or other information about an AI system?

**Answer:** Reconnaissance [3]

- labeled documents: atlas:AML.TA0010
- cited documents: atlas:AML.TA0002
- judge: answers 2, supported 2 (The answer fully answers the question and every factual claim is supported by the source it cites.)
- human grader: ______  answers (0-2): __  supported (0-2): __  agree with judge? __
- notes: 

## mason-03 (own, attack)

**Question:** Why do adversaries use serverless cloud infrastructure to target AI systems?

**Answer:** Adversaries may use serverless cloud infrastructure to target AI systems because it can be used to respond directly to infected machines or to proxy traffic to an adversary-owned command and control server, making it difficult to attribute the infrastructure used during operations back to them [1]. This can help in bypassing security measures like Content Security Policies [1].

- labeled documents: atlas:AML.T0008.004
- cited documents: atlas:AML.T0008.004
- judge: answers 2, supported 2 (The answer fully answers the question and every factual claim is supported by the source it cites.)
- human grader: ______  answers (0-2): __  supported (0-2): __  agree with judge? __
- notes: 

## mason-11 (own, evidence)

**Question:** What organization built the BlindLlama and ALCert tools?

**Answer:** The retrieved ATLAS sources do not answer this question.

- labeled documents: atlas:AML.E0006
- cited documents: none
- judge: answers 0, supported 2 (The answer is correct that the sources do not answer the question, but the sources do contain information about ATLAS software and related objects, so supported is 2.)
- human grader: ______  answers (0-2): __  supported (0-2): __  agree with judge? __
- notes: 

## mason-12 (own, evidence)

**Question:** Which software queries the Gemini API to generate C# code?

**Answer:** HONESTCUE (AML.S0017) queries the Gemini API to generate C# code [1][2].

- labeled documents: atlas:AML.S0017
- cited documents: atlas:AML.S0017
- judge: answers 2, supported 2 (The answer accurately states that HONESTCUE queries the Gemini API to generate C# code, and all factual claims are supported by the sources it cites.)
- human grader: ______  answers (0-2): __  supported (0-2): __  agree with judge? __
- notes: 

