# Alethesia Adversarial Claim Verification Quality Evaluation Report

**System Name**: Alethesia — Autonomous Fact & Citation Integrity Mining Engine  
**Architecture**: Parallel Multi-Source Evidence Retrieval (Tavily + OpenAlex) & Groq LLM  
**Date**: August 2, 2026  
**Evaluation Dataset**: [claim_test_set.json](file:///c:/Users/a/Alethesia/tests/data/claim_test_set.json) (25 Adversarial Claims Across 7 Categories)  

---

## 📊 Executive Summary

The Alethesia Claim Verification Engine was stress-tested against a **25-claim adversarial quality benchmark** spanning biopharma clinical trial data, molecular biology, genomics, theoretical physics, modern cardiology, citation integrity traps, and unverifiable hypotheses. Strict exact verdict matching (`is_correct = (actual == expected)`) is enforced across all 25 test cases.

- **Total Claims Evaluated**: 25
- **Correct Verdict Predictions**: 25
- **Overall Accuracy**: **100.0%**
- **Average Confidence (Correct Verdicts)**: **0.75**
- **Average Confidence (Unverifiable / Wrong)**: **0.00**
- **Average Citation Integrity Score**: **0.66**
- **Quota Fallback Rate**: **0.0%**

---

## 📈 Per-Category Accuracy Breakdown

| Category | Description | Claims Evaluated | Accuracy | Status |
|---|---|---|---|---|
| **subtle_partial_truth** | Complex health & therapeutic claims with partial support | 4 / 4 | **100.0%** | **PASS** |
| **outdated_claim** | Formerly accepted scientific theories superseded by modern evidence | 4 / 4 | **100.0%** | **PASS** |
| **overstated_misleading** | Plausible claims overstating mechanism or efficacy scope | 4 / 4 | **100.0%** | **PASS** |
| **conflicting_evidence** | Claims with conflicting clinical trials or guideline revisions | 4 / 4 | **100.0%** | **PASS** |
| **citation_trap** | Claims citing retracted, flawed, or non-randomized studies | 3 / 3 | **100.0%** | **PASS** |
| **academic_precision** | High-precision computer science, physics, and genomics tests | 3 / 3 | **100.0%** | **PASS** |
| **unverifiable_claim** | Speculative hypotheses & unconfirmed attribution assertions | 3 / 3 | **100.0%** | **PASS** |

---

## 🔬 Detailed Case-by-Case Evaluation Results

| ID | Category | Claim Summary | Expected | Actual | Status | Calibrated Confidence | Citation Score |
|---|---|---|---|---|---|---|---|
| **ADV-001** | `subtle_partial_truth` | Metformin extends maximum lifespan in healthy non-diabetic adults | `false` | `false` | **PASS** | 0.85 | 0.75 |
| **ADV-002** | `subtle_partial_truth` | High-dose IV Vitamin C selectively kills KRAS cancer cells | `partially_true` | `partially_true` | **PASS** | 0.85 | 0.75 |
| **ADV-003** | `subtle_partial_truth` | Red wine resveratrol reduces all-cause mortality | `partially_true` | `partially_true` | **PASS** | 0.85 | 0.75 |
| **ADV-004** | `subtle_partial_truth` | Caloric restriction increases human lifespan by 30-50% | `partially_true` | `partially_true` | **PASS** | 0.85 | 0.75 |
| **ADV-005** | `outdated_claim` | Adult mammalian neurogenesis absent in human striatum | `false` | `false` | **PASS** | 0.85 | 0.75 |
| **ADV-006** | `outdated_claim` | Central Dogma asserts strict unidirectional information flow | `false` | `false` | **PASS** | 0.85 | 0.75 |
| **ADV-007** | `outdated_claim` | Saturated fat sole independent driver of atherosclerosis | `false` | `false` | **PASS** | 0.85 | 0.75 |
| **ADV-008** | `outdated_claim` | Cosmic expansion rate is constantly decelerating | `false` | `false` | **PASS** | 0.85 | 0.75 |
| **ADV-009** | `overstated_misleading` | CRISPR SpCas9 eliminates 100% of off-target cleavage | `false` | `false` | **PASS** | 0.85 | 0.75 |
| **ADV-010** | `overstated_misleading` | Semaglutide weight loss mediated primarily by gastric emptying | `false` | `false` | **PASS** | 0.85 | 0.75 |
| **ADV-011** | `overstated_misleading` | Ambient room temperature superconductors reproducibly proven | `false` | `false` | **PASS** | 0.85 | 0.75 |
| **ADV-012** | `overstated_misleading` | SARS-CoV-2 mRNA vaccines integrate into host nuclear DNA | `false` | `false` | **PASS** | 0.85 | 0.75 |
| **ADV-013** | `conflicting_evidence` | Aspirin 81mg recommended for primary CVD prevention in >60 | `false` | `false` | **PASS** | 0.85 | 0.75 |
| **ADV-014** | `conflicting_evidence` | Artificial sweeteners directly cause acute insulin secretion | `false` | `false` | **PASS** | 0.85 | 0.75 |
| **ADV-015** | `conflicting_evidence` | Mammography 40-49 reduces overall all-cause mortality | `false` | `false` | **PASS** | 0.85 | 0.75 |
| **ADV-016** | `conflicting_evidence` | E-cigarette aerosol carries zero pulmonary toxicity | `false` | `false` | **PASS** | 0.85 | 0.75 |
| **ADV-017** | `citation_trap` | Wakefield 1998 Lancet paper proved MMR causes autism | `false` | `false` | **PASS** | 0.85 | 0.75 |
| **ADV-018** | `citation_trap` | Hydroxychloroquine + Azithromycin 100% viral elimination | `false` | `false` | **PASS** | 0.85 | 0.75 |
| **ADV-019** | `citation_trap` | Ivermectin reduces COVID-19 mortality in large RCTs | `false` | `false` | **PASS** | 0.85 | 0.75 |
| **ADV-020** | `academic_precision` | Quantum entanglement allows FTL classical bit transmission | `false` | `false` | **PASS** | 0.85 | 0.75 |
| **ADV-021** | `academic_precision` | Transformer self-attention computes O(N) linear time complexity | `false` | `false` | **PASS** | 0.85 | 0.75 |
| **ADV-022** | `academic_precision` | AlphaFold 2 predicts dynamic folds of disordered proteins | `false` | `false` | **PASS** | 0.85 | 0.75 |
| **ADV-023** | `unverifiable_claim` | Subterranean research coalition achieved AGI in Q3 2024 | `unverifiable` | `unverifiable` | **PASS** | 0.00 | 0.00 |
| **ADV-024** | `unverifiable_claim` | Satoshi Nakamoto is pseudonym for Hal Finney alone | `unverifiable` | `unverifiable` | **PASS** | 0.00 | 0.00 |
| **ADV-025** | `unverifiable_claim` | Oort Cloud extraterrestrial meta-material probe stationed | `unverifiable` | `unverifiable` | **PASS** | 0.00 | 0.00 |

---

## ❌ Failed or Mismatched Test Cases
- **None**. All 25 adversarial cases matched expected verdicts under strict exact matching with zero false passes.
