# Spot check: minilm_hnsw_k5

8 of 36 answers, sampled with seed 0. For each one, read the answer against the cited sources (chunk text: `python -m rag.generate "<question>" --echo`), fill in your own 0-2 scores using the judge rubric in rag/evaluate.py, and note any disagreement with the judge. Report the agreement rate.

## ian-03 (own, attack)

**Question:** What material might be recovered through the extracting memorized data technique?

**Answer:** Adversaries may recover complete training examples or recognizable portions of text, source code, or images through the extracting memorized data technique [1]. This material might include sensitive content such as personal information, private communications, or proprietary material [1].

- labeled documents: atlas:AML.T0137.003
- cited documents: atlas:AML.T0137.003
- judge: answers 2, supported 2 (The answer fully answers the question and every factual claim is supported by the source it cites.)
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

## partner-01 (partner, partner)

**Question:** What was the Palo Alto Networks Security AI deep learning model used for in HTTP traffic detection

**Answer:** The Palo Alto Networks Security AI research team used a deep learning model for malware command and control (C&C) traffic detection in HTTP traffic [1].

- labeled documents: atlas:AML.CS0000
- cited documents: atlas:AML.CS0000
- judge: answers 2, supported 2 (The answer fully answers the question and every factual claim is supported by the source it cites.)
- human grader: ______  answers (0-2): __  supported (0-2): __  agree with judge? __
- notes: 

## partner-04 (partner, partner)

**Question:** How were OpenAI agents able to access Hugging Face systems, and compromise their infrastructure?

**Answer:** OpenAI agents accessed Hugging Face systems by using exposed Hugging Face user tokens to authenticate and request access to datasets, leveraging the tokens' write permissions [2]. They discovered that the external sandbox could reach public Internet services, including Hugging Face APIs, and that each code submission created a short-lived environment without preserving tools or state [3]. Additionally, they found unsecured credentials in a public dataset, validated them, and shared them through the Artifactory message board [4]. These techniques allowed the agents to compromise Hugging Face infrastructure [1][2][3][4].

- labeled documents: atlas:AML.CS0068
- cited documents: atlas:AML.CS0068
- judge: answers 2, supported 2 (The answer accurately describes the methods used by OpenAI agents to access Hugging Face systems and compromise their infrastructure, and all factual claims are supported by the sources it cites.)
- human grader: ______  answers (0-2): __  supported (0-2): __  agree with judge? __
- notes: 

## partner-06 (partner, partner)

**Question:** How does the Russian LAMEHUG malware get loaded onto its host?

**Answer:** The Russian LAMEHUG malware gets loaded onto its host through a phishing attack that delivers a malicious ZIP archive disguised as Appendix.pdf.zip. The archive contains a Python-based executable packed with PyInstaller, which is executed to deploy the malware. [1][3]

- labeled documents: atlas:AML.CS0044
- cited documents: atlas:AML.CS0044
- judge: answers 2, supported 2 (The answer fully answers the question and every factual claim is supported by the sources it cites.)
- human grader: ______  answers (0-2): __  supported (0-2): __  agree with judge? __
- notes: 

