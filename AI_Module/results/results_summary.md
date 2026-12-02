# AI module results (E1, E2)
Generated: 2026-12-02 02:35 by train_eval.py | Python 3.14.4, scikit-learn 1.9.1 | Windows 11 (AMD64), 12 logical CPUs

## Dataset
- source: local file symptoms.csv
- rows_raw: 1065
- exact_duplicate_texts_removed: 5
- texts_with_conflicting_labels: 0
- rows_used: 1060
- classes: 22
- class_size_min: 37
- class_size_max: 50
- class_size_mean: 48.2
- words_per_text_mean: 28.9
- words_per_text_median: 28.0
- words_per_text_min: 7
- words_per_text_max: 59
- split: 848 train / 212 test (80/20, stratified, random_state=42); split indices saved in split_indices.csv
- features: TF-IDF, unigrams+bigrams, English stop words, sublinear TF (identical for all models)

## E1 / E2 Model results on the held-out test split
| Model | Accuracy | Macro P | Macro R | Macro F1 | Top-3 acc | Train time (s) | Inference mean (ms) | Inference p95 (ms) |
|---|---|---|---|---|---|---|---|---|
| Logistic Regression | 0.934 | 0.9458 | 0.9348 | 0.9306 | 1.0 | 0.5913 | 1.823 | 2.366 |
| Naive Bayes | 0.8868 | 0.9049 | 0.8862 | 0.8801 | 0.967 | 0.0806 | 1.965 | 2.709 |
| Linear SVM | 0.9528 | 0.9552 | 0.953 | 0.9519 | 0.9906 | 0.1179 | 1.41 | 2.118 |

## 5-fold stratified cross-validation (whole dataset)
| Model | Accuracy mean +/- std | Macro F1 mean +/- std |
|---|---|---|
| Logistic Regression | 0.9283 +/- 0.0216 | 0.9275 +/- 0.0223 |
| Naive Bayes | 0.8962 +/- 0.0108 | 0.8931 +/- 0.0119 |
| Linear SVM | 0.9519 +/- 0.0135 | 0.9524 +/- 0.0134 |

## Logistic Regression: weakest classes on the test split (by F1)
| Class | Precision | Recall | F1 | Support |
|---|---|---|---|---|
| drug reaction | 1.000 | 0.400 | 0.571 | 10 |
| chicken pox | 1.000 | 0.700 | 0.824 | 10 |
| psoriasis | 0.714 | 1.000 | 0.833 | 10 |
| typhoid | 0.800 | 0.889 | 0.842 | 9 |
| dengue | 0.818 | 0.900 | 0.857 | 10 |

## Illustrative predictions (invented sentences, not from the dataset)
- "I have a high fever with chills and sweating, along with a severe headache and body aches" -> malaria (0.278); dengue (0.146); typhoid (0.054) | key terms: chills, sweating, fever chills, headache, high fever
- "My skin has an itchy red rash with small blisters on my arms and legs" -> psoriasis (0.237); chicken pox (0.121); fungal infection (0.094) | key terms: skin, skin itchy, arms, small, itchy
- "I feel burning pain in my upper stomach after eating and I often have acid in my throat" -> peptic ulcer disease (0.186); gastroesophageal reflux disease (0.159); allergy (0.058) | key terms: stomach, upper, burning, burning pain, eating

## Files
metrics_models.csv, per_class_logistic_regression.csv, confusion_matrix_logistic_regression.png/.csv, model_comparison.png, dataset_stats.json, class_counts.csv, split_indices.csv, examples.json, environment.json; model saved to model.joblib

## Caveats to state in the paper
- Public, text-only, LLM-adapted dataset: high scores do not imply clinical performance.
- Exact duplicate texts were removed before splitting to avoid train/test leakage.
- Confidence values are model scores, not calibrated clinical probabilities.