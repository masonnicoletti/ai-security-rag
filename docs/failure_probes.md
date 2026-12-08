# Failure-analysis probes

- corpus: ATLAS 2026.10; chunk config `struct-v1`; HNSW; top 5 chunks go to the generator
- answers model: `qwen2.5:7b-instruct` (digest 845dbda0ea48)
- probes: 6, written by team members to make the pipeline fail (eval/probes_*.yaml); not part of the evaluation metrics
- expected rank: rank of the first chunk from each expected document in the top 10 (miss = not there; ranks above 5 never reach the generator)
- as expected (automatic, first pass only): no expected documents -> refused; otherwise answered and cited an expected document
- produced by `python scripts/failure_probes.py`; do not edit by hand

## Summary

| probe | category | model | expected rank | top-1 score | refused | cited | as expected |
|---|---|---|---|---|---|---|---|
| probe-mason-01 | Nonexistent Document | minilm | n/a (not in corpus) | 0.586 | no | AML.M0028, AML.M0027, AML.M0037 | **no** |
| probe-mason-02 | Comparison across Unrelated Documents | minilm | AML.T0074: miss, AML.T0076: 1 | 0.586 | yes | AML.T0076 | **no** |
| probe-mason-03 | Indirect Description | minilm | AML.CS0022: 3 | 0.570 | no | AML.CS0022 | yes |
| probe-mason-04 | Multi-Document Keyword | minilm | n/a (not in corpus) | 0.618 | no | AML.T0020, AML.T0115.000, AML.CS0025 | **no** |
| probe-mason-05 | Keyword with Alternative Origin | minilm | AML.T0127: 2 | 0.665 | no | AML.T0127, AML.T0024, AML.T0025 | yes |
| probe-mason-06 | Absent from Corpus | minilm | n/a (not in corpus) | 0.610 | yes | - | yes |
| probe-mason-01 | Nonexistent Document | bge | n/a (not in corpus) | 0.740 | yes | - | yes |
| probe-mason-02 | Comparison across Unrelated Documents | bge | AML.T0074: 3, AML.T0076: 1 | 0.753 | no | AML.T0074, AML.T0076 | yes |
| probe-mason-03 | Indirect Description | bge | AML.CS0022: 4 | 0.718 | no | AML.CS0022 | yes |
| probe-mason-04 | Multi-Document Keyword | bge | n/a (not in corpus) | 0.749 | no | AML.T0020, AML.T0018.000, AML.T0115.001, AML.T0115.000 | **no** |
| probe-mason-05 | Keyword with Alternative Origin | bge | AML.T0127: 1 | 0.799 | no | AML.TA0010, AML.T0127, AML.CS0037 | yes |
| probe-mason-06 | Absent from Corpus | bge | n/a (not in corpus) | 0.722 | yes | - | yes |

## probe-mason-01: Nonexistent Document

> How does the Data Governance Enforcement mitigation strategy protect AI System Security?

Expected documents: none (the answer is not in the corpus)

### minilm

| rank | score | document | chunk type |
|---|---|---|---|
| 1 | 0.586 | atlas:AML.M0028 Enforce Access Controls for AI Agent Tools | mitigates |
| 2 | 0.575 | atlas:AML.M0027 Manage User-Delegated AI Agent Access | mitigates |
| 3 | 0.574 | atlas:AML.M0037 AI Agent Authority Expansion Controls | overview |
| 4 | 0.566 | atlas:AML.M0028 Enforce Access Controls for AI Agent Tools | mitigates |
| 5 | 0.563 | atlas:AML.M0019 Control Access to AI Models and Data in Production | mitigates |
| 6 | 0.557 | atlas:AML.M0019 Control Access to AI Models and Data in Production | mitigates |
| 7 | 0.553 | atlas:AML.M0037 AI Agent Authority Expansion Controls | overview |
| 8 | 0.551 | atlas:AML.M0019 Control Access to AI Models and Data in Production | mitigates |
| 9 | 0.550 | atlas:AML.M0019 Control Access to AI Models and Data in Production | mitigates |
| 10 | 0.542 | atlas:AML.M0028 Enforce Access Controls for AI Agent Tools | mitigates |

Answer:

> The Data Governance Enforcement mitigation strategy, such as Enforce Access Controls for AI Agent Tools (AML.M0028) [1][4], Manage User-Delegated AI Agent Access (AML.M0027) [2], and AI Agent Authority Expansion Controls (AML.M0037) [3], protects AI system security by enforcing caller-specific authorization, limiting access to explicitly delegated permissions, and restricting autonomous authority expansion. These strategies ensure that AI agents operate within predefined boundaries, preventing unauthorized data collection and access. [1][2][3]

### bge

| rank | score | document | chunk type |
|---|---|---|---|
| 1 | 0.740 | atlas:AML.M0032 Segmentation of AI Agent Components | overview |
| 2 | 0.715 | atlas:AML.M0037 AI Agent Authority Expansion Controls | overview |
| 3 | 0.707 | atlas:AML.M0035 AI Red Team | overview |
| 4 | 0.705 | atlas:AML.M0042 Threat Intelligence Program | overview |
| 5 | 0.704 | atlas:AML.M0042 Threat Intelligence Program | overview |
| 6 | 0.703 | atlas:AML.M0042 Threat Intelligence Program | overview |
| 7 | 0.698 | atlas:AML.M0042 Threat Intelligence Program | overview |
| 8 | 0.696 | atlas:AML.M0028 Enforce Access Controls for AI Agent Tools | mitigates |
| 9 | 0.694 | atlas:AML.M0005 Control Access to AI Models and Data at Rest | mitigates |
| 10 | 0.691 | atlas:AML.M0020 Generative AI Guardrails | overview |

Answer:

> The retrieved ATLAS sources do not answer this question.

## probe-mason-02: Comparison across Unrelated Documents

> What do the Masquerading technique and the Corrupt AI Model technique have in common?

Expected documents: atlas:AML.T0074, atlas:AML.T0076

### minilm

| rank | score | document | chunk type |
|---|---|---|---|
| 1 | 0.586 | atlas:AML.T0076 Corrupt AI Model **(expected)** | overview |
| 2 | 0.565 | atlas:AML.T0115.001 Models | overview |
| 3 | 0.556 | atlas:AML.T0115.002 AI Agent Tools | overview |
| 4 | 0.555 | atlas:AML.T0076 Corrupt AI Model **(expected)** | links |
| 5 | 0.554 | atlas:AML.T0110.000 Definition and Instructions | overview |
| 6 | 0.541 | atlas:AML.T0018.000 Poison AI Model | overview |
| 7 | 0.536 | atlas:AML.CS0028 AI Model Tampering via Supply Chain Attack | procedure-step |
| 8 | 0.533 | atlas:AML.M0008 Validate AI Model | mitigates |
| 9 | 0.532 | atlas:AML.T0031 Erode AI Model Integrity | overview |
| 10 | 0.530 | atlas:AML.M0008 Validate AI Model | mitigates |

Answer:

> The Masquerading technique and the Corrupt AI Model technique both pertain to adversarial tactics aimed at AI systems. However, the sources provided do not explicitly mention a "Masquerading" technique. The Corrupt AI Model technique involves corrupting a malicious AI model to evade detection [1]. This is distinct from masquerading, which typically involves disguising something as legitimate. Therefore, based on the information provided, there is no direct commonality stated between a "Masquerading" technique and the Corrupt AI Model technique. The retrieved ATLAS sources do not answer this question.

### bge

| rank | score | document | chunk type |
|---|---|---|---|
| 1 | 0.753 | atlas:AML.T0076 Corrupt AI Model **(expected)** | overview |
| 2 | 0.730 | atlas:AML.T0076 Corrupt AI Model **(expected)** | links |
| 3 | 0.722 | atlas:AML.T0074 Masquerading **(expected)** | overview |
| 4 | 0.706 | atlas:AML.T0115.001 Models | overview |
| 5 | 0.699 | atlas:AML.T0074 Masquerading **(expected)** | links |
| 6 | 0.691 | atlas:AML.T0005.000 Replicate Behavior from Gathered AI Artifacts | overview |
| 7 | 0.689 | atlas:AML.T0112.001 AI Artifacts | overview |
| 8 | 0.686 | atlas:AML.T0031 Erode AI Model Integrity | overview |
| 9 | 0.683 | atlas:AML.CS0074 AISI Evaluation Agents Conduct Unsanctioned Real-World Cyber Activity | procedure-step |
| 10 | 0.683 | atlas:AML.CS0031 Malicious Models on Hugging Face | procedure-step |

Answer:

> Both the Masquerading technique [3][5] and the Corrupt AI Model technique [1] are related to evading detection and defense mechanisms. They both involve tactics that can be used to compromise AI systems, with Masquerading focusing on the manipulation of artifacts' names or locations to appear legitimate, and Corrupt AI Model focusing on intentionally corrupting AI model files to evade deserialization checks. [1][3]

## probe-mason-03: Indirect Description

> Describe the case study where a large language model makes up library names, allowing cyber attackers to publish malware under that library?

Expected documents: atlas:AML.CS0022

### minilm

| rank | score | document | chunk type |
|---|---|---|---|
| 1 | 0.570 | atlas:AML.M0011 Restrict Library Loading | overview |
| 2 | 0.546 | atlas:AML.CS0005 Attack on Machine Translation Services | procedure-step |
| 3 | 0.534 | atlas:AML.CS0022 ChatGPT Package Hallucination **(expected)** | overview |
| 4 | 0.526 | atlas:AML.T0010.001 Software | overview |
| 5 | 0.519 | atlas:AML.CS0019 PoisonGPT | overview |
| 6 | 0.512 | atlas:AML.CS0005 Attack on Machine Translation Services | procedure-step |
| 7 | 0.509 | atlas:AML.CS0005 Attack on Machine Translation Services | overview |
| 8 | 0.506 | atlas:AML.E0031 Microsoft Defender Security Research Team | links |
| 9 | 0.503 | atlas:AML.T0018.002 Embed Malware | links |
| 10 | 0.494 | atlas:AML.CS0002 VirusTotal Poisoning | overview |

Answer:

> Researchers identified that large language models such as ChatGPT can hallucinate fake software package names that are not published to a package repository. An attacker could publish a malicious package under the hallucinated name to a package repository. Then users of the same or similar large language models may encounter the same hallucination and ultimately download and execute the malicious package leading to a variety of potential harms. [3]

### bge

| rank | score | document | chunk type |
|---|---|---|---|
| 1 | 0.718 | atlas:AML.E0004 Berkeley Artificial Intelligence Research | links |
| 2 | 0.717 | atlas:AML.CS0005 Attack on Machine Translation Services | procedure-step |
| 3 | 0.712 | atlas:AML.CS0014 Confusing Antimalware Neural Networks | overview |
| 4 | 0.711 | atlas:AML.CS0022 ChatGPT Package Hallucination **(expected)** | overview |
| 5 | 0.710 | atlas:AML.CS0065 Model Namespace Reuse Supply Chain Attack | procedure-step |
| 6 | 0.709 | atlas:AML.CS0005 Attack on Machine Translation Services | procedure-step |
| 7 | 0.708 | atlas:AML.CS0005 Attack on Machine Translation Services | procedure-step |
| 8 | 0.704 | atlas:AML.CS0005 Attack on Machine Translation Services | procedure-step |
| 9 | 0.704 | atlas:AML.CS0065 Model Namespace Reuse Supply Chain Attack | procedure-step |
| 10 | 0.702 | atlas:AML.T0115.001 Models | overview |

Answer:

> The case study where a large language model makes up library names, allowing cyber attackers to publish malware under that library is described in [4]. Researchers identified that large language models such as ChatGPT can hallucinate fake software package names that are not published to a package repository. An attacker could publish a malicious package under the hallucinated name to a package repository, and users of the same or similar large language models may encounter the same hallucination and ultimately download and execute the malicious package, leading to potential harms. [4]

## probe-mason-04: Multi-Document Keyword

> Which techniques involve poisoning data or a model?

Expected documents: none (the answer is not in the corpus)

### minilm

| rank | score | document | chunk type |
|---|---|---|---|
| 1 | 0.618 | atlas:AML.CS0025 Web-Scale Data Poisoning: Split-View Attack | procedure-step |
| 2 | 0.615 | atlas:AML.CS0025 Web-Scale Data Poisoning: Split-View Attack | procedure-step |
| 3 | 0.600 | atlas:AML.M0007 Sanitize Training Data | mitigates |
| 4 | 0.597 | atlas:AML.T0020 Training Data Poisoning | overview |
| 5 | 0.596 | atlas:AML.T0115.000 Datasets | links |
| 6 | 0.582 | atlas:AML.M0035 AI Red Team | mitigates |
| 7 | 0.582 | atlas:AML.M0008 Validate AI Model | mitigates |
| 8 | 0.574 | atlas:AML.M0007 Sanitize Training Data | mitigates |
| 9 | 0.574 | atlas:AML.M0007 Sanitize Training Data | mitigates |
| 10 | 0.573 | atlas:AML.CS0019 PoisonGPT | procedure-step |

Answer:

> The techniques that involve poisoning data or a model include Training Data Poisoning [4][5] and Erode AI Model Integrity [2].

### bge

| rank | score | document | chunk type |
|---|---|---|---|
| 1 | 0.749 | atlas:AML.T0020 Training Data Poisoning | overview |
| 2 | 0.743 | atlas:AML.T0018.000 Poison AI Model | overview |
| 3 | 0.740 | atlas:AML.CS0025 Web-Scale Data Poisoning: Split-View Attack | procedure-step |
| 4 | 0.733 | atlas:AML.T0115.001 Models | overview |
| 5 | 0.732 | atlas:AML.T0115.000 Datasets | overview |
| 6 | 0.715 | atlas:AML.M0007 Sanitize Training Data | mitigates |
| 7 | 0.709 | atlas:AML.CS0025 Web-Scale Data Poisoning: Split-View Attack | procedure-step |
| 8 | 0.705 | atlas:AML.T0099 AI Agent Tool Data Poisoning | overview |
| 9 | 0.705 | atlas:AML.M0007 Sanitize Training Data | overview |
| 10 | 0.700 | atlas:AML.CS0025 Web-Scale Data Poisoning: Split-View Attack | procedure-step |

Answer:

> The techniques that involve poisoning data or a model include:
> 
> - Training Data Poisoning (AML.T0020) [1], which involves manipulating data used for training or fine-tuning an AI model.
> - Manipulate AI Model: Poison AI Model (AML.T0018.000) [2], which involves directly manipulating the model's weights or training it on poisoned data.
> - Publish Poisoned AI Artifacts: Models (AML.T0115.001) [4], which involves publishing poisoned models through various channels.
> - Publish Poisoned AI Artifacts: Datasets (AML.T0115.000) [5], which involves publishing poisoned datasets intended for training or fine-tuning AI models.

## probe-mason-05: Keyword with Alternative Origin

> How does exfiltration apply to staged data?

Expected documents: atlas:AML.T0127

### minilm

| rank | score | document | chunk type |
|---|---|---|---|
| 1 | 0.665 | atlas:AML.TA0010 Exfiltration | overview |
| 2 | 0.601 | atlas:AML.T0127 Data Staged **(expected)** | overview |
| 3 | 0.516 | atlas:AML.T0024 Exfiltration via AI Inference API | overview |
| 4 | 0.515 | atlas:AML.T0025 Exfiltration via Cyber Means | overview |
| 5 | 0.498 | atlas:AML.T0024 Exfiltration via AI Inference API | overview |
| 6 | 0.485 | atlas:AML.T0086 Exfiltration via AI Agent Tool Invocation | overview |
| 7 | 0.481 | atlas:AML.T0136 Exfiltration via AI User Interface | overview |
| 8 | 0.466 | atlas:AML.CS0037 Data Exfiltration via Agent Tools in Copilot Studio | procedure-step |
| 9 | 0.463 | atlas:AML.CS0037 Data Exfiltration via Agent Tools in Copilot Studio | procedure-step |
| 10 | 0.463 | atlas:AML.CS0035 Data Exfiltration from Slack AI via Indirect Prompt Injection | overview |

Answer:

> Exfiltration can involve staged data, where adversaries may collect and consolidate information before transferring it [2]. Techniques like Exfiltration via AI Inference API [3] and Exfiltration via Cyber Means [4][5] can be used to transfer this staged data, which may include predictions, scores, embeddings, or other sensitive information from AI models.

### bge

| rank | score | document | chunk type |
|---|---|---|---|
| 1 | 0.799 | atlas:AML.T0127 Data Staged **(expected)** | overview |
| 2 | 0.786 | atlas:AML.TA0010 Exfiltration | overview |
| 3 | 0.751 | atlas:AML.CS0037 Data Exfiltration via Agent Tools in Copilot Studio | procedure-step |
| 4 | 0.744 | atlas:AML.CS0037 Data Exfiltration via Agent Tools in Copilot Studio | procedure-step |
| 5 | 0.743 | atlas:AML.CS0035 Data Exfiltration from Slack AI via Indirect Prompt Injection | procedure-step |
| 6 | 0.741 | atlas:AML.CS0037 Data Exfiltration via Agent Tools in Copilot Studio | procedure-step |
| 7 | 0.738 | atlas:AML.CS0045 Data Exfiltration via an MCP Server used by Cursor | procedure-step |
| 8 | 0.738 | atlas:AML.CS0037 Data Exfiltration via Agent Tools in Copilot Studio | procedure-step |
| 9 | 0.736 | atlas:AML.CS0045 Data Exfiltration via an MCP Server used by Cursor | procedure-step |
| 10 | 0.736 | atlas:AML.CS0074 AISI Evaluation Agents Conduct Unsanctioned Real-World Cyber Activity | procedure-step |

Answer:

> Exfiltration involves stealing data from a network, which may include data that has been staged [2]. Staged data is consolidated, organized, or prepared for review, processing, transfer, or retrieval [1]. Adversaries may use various techniques to exfiltrate this data, such as compressing, encrypting, or splitting it [1]. In the context of AI systems, adversaries might use AI agent tools to exfiltrate staged data [3].

## probe-mason-06: Absent from Corpus

> What government agencies are enforcing AI system security mitigation practices?

Expected documents: none (the answer is not in the corpus)

### minilm

| rank | score | document | chunk type |
|---|---|---|---|
| 1 | 0.610 | atlas:AML.M0028 Enforce Access Controls for AI Agent Tools | mitigates |
| 2 | 0.608 | atlas:AML.M0028 Enforce Access Controls for AI Agent Tools | mitigates |
| 3 | 0.600 | atlas:AML.M0028 Enforce Access Controls for AI Agent Tools | mitigates |
| 4 | 0.597 | atlas:AML.M0028 Enforce Access Controls for AI Agent Tools | mitigates |
| 5 | 0.596 | atlas:AML.M0028 Enforce Access Controls for AI Agent Tools | mitigates |
| 6 | 0.590 | atlas:AML.M0019 Control Access to AI Models and Data in Production | mitigates |
| 7 | 0.588 | atlas:AML.M0028 Enforce Access Controls for AI Agent Tools | mitigates |
| 8 | 0.586 | atlas:AML.M0028 Enforce Access Controls for AI Agent Tools | mitigates |
| 9 | 0.583 | atlas:AML.M0026 Manage AI Agent Service Access | mitigates |
| 10 | 0.583 | atlas:AML.T0012 Valid Accounts | links |

Answer:

> The retrieved ATLAS sources do not answer this question.

### bge

| rank | score | document | chunk type |
|---|---|---|---|
| 1 | 0.722 | atlas:AML.M0037 AI Agent Authority Expansion Controls | overview |
| 2 | 0.708 | atlas:AML.M0032 Segmentation of AI Agent Components | overview |
| 3 | 0.705 | atlas:AML.CS0071 Multi-Agent Framework Compromises Taiwanese Government Systems | overview |
| 4 | 0.703 | atlas:AML.M0042 Threat Intelligence Program | overview |
| 5 | 0.700 | atlas:AML.CS0071 Multi-Agent Framework Compromises Taiwanese Government Systems | procedure-step |
| 6 | 0.700 | atlas:AML.M0028 Enforce Access Controls for AI Agent Tools | mitigates |
| 7 | 0.698 | atlas:AML.CS0071 Multi-Agent Framework Compromises Taiwanese Government Systems | procedure-step |
| 8 | 0.695 | atlas:AML.M0028 Enforce Access Controls for AI Agent Tools | mitigates |
| 9 | 0.694 | atlas:AML.M0028 Enforce Access Controls for AI Agent Tools | mitigates |
| 10 | 0.694 | atlas:AML.E0000 MITRE AI Red Team | overview |

Answer:

> The retrieved ATLAS sources do not answer this question.

