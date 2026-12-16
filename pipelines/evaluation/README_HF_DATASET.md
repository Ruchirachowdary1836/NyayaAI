---
license: mit
task_categories:
  - question-answering
  - text-retrieval
language:
  - en
tags:
  - indian-law
  - legal-rag
  - bns-2023
  - bnss-2023
  - bsa-2023
  - dpdp-2023
  - citation-verification
pretty_name: NyayaBench-IN (Indian Legal RAG & Citation Verification Benchmark)
---

# NyayaBench-IN

**NyayaBench-IN** is an open, reproducible benchmark of **500+ Indian law Q/A items** covering 16 Indian statutes (BNS 2023, BNSS 2023, BSA 2023, Constitution of India, Indian Contract Act 1872, IT Act 2000, DPDP Act 2023, Consumer Protection Act 2019, CPC 1908, Companies Act 2013, IBC 2016, RERA 2016, POSH Act 2013, NI Act 1881, Arbitration Act 1996) and landmark Supreme Court judgments.

## Schema (`golden_set.jsonl`)
- `id`: Unique benchmark identifier (`nyayabench_0001`..)
- `category`: Statute or reform mapping category
- `question`: Indian legal question
- `expected_doc_ids`: Ground-truth corpus document IDs for retrieval metrics (`Recall@k`, `MRR`)
- `expected_sections`: Ground-truth statutory/judgment citations for citation verification
- `reference_answer`: Grounded reference text
- `review_status`: `"pending_lawyer_review"` (open for Indian legal practitioner & law-student verification PRs)

## Publish to Hugging Face Hub
```bash
pip install huggingface_hub datasets
huggingface-cli login
python -c "from datasets import load_dataset; ds = load_dataset('json', data_files='pipelines/evaluation/golden_set.jsonl', split='train'); ds.push_to_hub('Ruchirachowdary1836/NyayaBench-IN')"
```
