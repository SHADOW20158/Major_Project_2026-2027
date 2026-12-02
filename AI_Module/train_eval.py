"""
train_eval.py
AI module for the Healthcare CDSS: trains and evaluates a symptom-text classifier.

  E1  Accuracy of the primary model (TF-IDF + Logistic Regression)
  E2  Comparison with Naive Bayes and Linear SVM (same split, same features)

It writes every number, table and figure the paper needs into a "results" folder, plus the
trained model (model.joblib) that the backend can load.

HOW TO RUN (easiest: Google Colab, because nothing has to be installed on your laptop)
  Colab cell 1:   !pip install -q datasets scikit-learn pandas matplotlib joblib
  Colab cell 2:   paste this whole file and run it (it downloads the dataset itself)
  Colab cell 3:   !zip -r results.zip results model.joblib data
                  from google.colab import files; files.download("results.zip")

HOW TO RUN LOCALLY (if scikit-learn installs on your Python)
  Put symptoms.csv (columns: text,label) in AI_Module/data/ , then from the AI_Module folder:
      python train_eval.py

Paste results/results_summary.md into the paper assistant.
"""

import json
import os
import platform
import time
from datetime import datetime
from pathlib import Path

import joblib
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import sklearn
from sklearn.base import clone
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (accuracy_score, classification_report, confusion_matrix,
                             f1_score, precision_recall_fscore_support)
from sklearn.model_selection import StratifiedKFold, cross_validate, train_test_split
from sklearn.naive_bayes import MultinomialNB
from sklearn.pipeline import make_pipeline
from sklearn.svm import LinearSVC

HERE = Path(__file__).resolve().parent if "__file__" in globals() else Path.cwd()
DATA_FILE = HERE / "data" / "symptoms.csv"
OUT = HERE / "results"
MODEL_FILE = HERE / "model.joblib"
SEED = 42
TOP_K = 3

OUT.mkdir(exist_ok=True)


# ----------------------------------------------------------------------------
# 1. Load the data
# ----------------------------------------------------------------------------
def load_data():
    if DATA_FILE.exists():
        df = pd.read_csv(DATA_FILE)
        source = f"local file {DATA_FILE.name}"
    else:
        try:
            from datasets import load_dataset
        except ImportError:
            raise SystemExit("Install the dataset library first:  pip install datasets")
        ds = load_dataset("gretelai/symptom_to_diagnosis")
        df = pd.concat([ds[s].to_pandas() for s in ds.keys()], ignore_index=True)
        DATA_FILE.parent.mkdir(exist_ok=True)
        df = df.rename(columns={"input_text": "text", "output_text": "label"})
        df.to_csv(DATA_FILE, index=False)
        source = "Hugging Face dataset gretelai/symptom_to_diagnosis (all splits combined)"
    df = df.rename(columns={"input_text": "text", "output_text": "label"})
    if not {"text", "label"} <= set(df.columns):
        raise SystemExit(f"Expected columns 'text' and 'label', found: {list(df.columns)}")
    return df[["text", "label"]].dropna().reset_index(drop=True), source


raw, source = load_data()
rows_raw = len(raw)

# Exact duplicate texts would leak between train and test and inflate accuracy, so they are removed.
dup_texts = int(raw.duplicated(subset="text").sum())
conflicting = int((raw.groupby("text")["label"].nunique() > 1).sum())
df = raw.drop_duplicates(subset="text", keep="first").reset_index(drop=True)

counts = df["label"].value_counts()
words = df["text"].str.split().str.len()
dataset_stats = {
    "source": source,
    "rows_raw": rows_raw,
    "exact_duplicate_texts_removed": dup_texts,
    "texts_with_conflicting_labels": conflicting,
    "rows_used": len(df),
    "classes": int(df["label"].nunique()),
    "class_size_min": int(counts.min()),
    "class_size_max": int(counts.max()),
    "class_size_mean": round(float(counts.mean()), 1),
    "words_per_text_mean": round(float(words.mean()), 1),
    "words_per_text_median": float(words.median()),
    "words_per_text_min": int(words.min()),
    "words_per_text_max": int(words.max()),
}
(OUT / "dataset_stats.json").write_text(json.dumps(dataset_stats, indent=2), encoding="utf-8")
counts.rename_axis("label").reset_index(name="rows").to_csv(OUT / "class_counts.csv", index=False)
print("Dataset:", json.dumps(dataset_stats, indent=2))

# ----------------------------------------------------------------------------
# 2. Split (80/20, stratified, seed 42)
# ----------------------------------------------------------------------------
idx = np.arange(len(df))
train_idx, test_idx = train_test_split(idx, test_size=0.2, random_state=SEED, stratify=df["label"])
X_train, y_train = df.loc[train_idx, "text"], df.loc[train_idx, "label"]
X_test, y_test = df.loc[test_idx, "text"], df.loc[test_idx, "label"]
pd.DataFrame({"row_index": np.concatenate([train_idx, test_idx]),
              "split": ["train"] * len(train_idx) + ["test"] * len(test_idx)}).to_csv(OUT / "split_indices.csv", index=False)
print(f"Train rows: {len(train_idx)} | Test rows: {len(test_idx)}")


# ----------------------------------------------------------------------------
# 3. Models (same TF-IDF features for all three)
# ----------------------------------------------------------------------------
def vectorizer():
    return TfidfVectorizer(ngram_range=(1, 2), stop_words="english", sublinear_tf=True)


models = {
    "Logistic Regression": make_pipeline(vectorizer(), LogisticRegression(max_iter=1000)),
    "Naive Bayes": make_pipeline(vectorizer(), MultinomialNB()),
    "Linear SVM": make_pipeline(vectorizer(), LinearSVC()),
}


def class_scores(model, texts):
    last = model[-1]
    X = model[:-1].transform(texts)
    scores = last.predict_proba(X) if hasattr(last, "predict_proba") else last.decision_function(X)
    return scores, last.classes_


def topk_accuracy(scores, classes, y_true, k=TOP_K):
    top = np.argsort(-scores, axis=1)[:, :k]
    return float(np.mean([y in classes[row] for y, row in zip(y_true, top)]))


# ----------------------------------------------------------------------------
# 4. Train and evaluate (E1, E2)
# ----------------------------------------------------------------------------
n_splits = int(min(5, counts.min()))
cv = StratifiedKFold(n_splits=n_splits, shuffle=True, random_state=SEED)
results = []
fitted = {}
sample_texts = list(X_test.iloc[: min(200, len(X_test))])

for name, model in models.items():
    t0 = time.perf_counter()
    model.fit(X_train, y_train)
    train_s = time.perf_counter() - t0
    fitted[name] = model

    pred = model.predict(X_test)
    prec, rec, f1, _ = precision_recall_fscore_support(y_test, pred, average="macro", zero_division=0)
    scores, classes = class_scores(model, X_test)

    # single-request inference latency
    times = []
    for t in sample_texts:
        s = time.perf_counter()
        model.predict([t])
        times.append((time.perf_counter() - s) * 1000)

    cvr = cross_validate(clone(model), df["text"], df["label"], cv=cv,
                         scoring={"acc": "accuracy", "f1": "f1_macro"})
    results.append({
        "model": name,
        "accuracy": round(accuracy_score(y_test, pred), 4),
        "macro_precision": round(prec, 4),
        "macro_recall": round(rec, 4),
        "macro_f1": round(f1, 4),
        "weighted_f1": round(f1_score(y_test, pred, average="weighted", zero_division=0), 4),
        f"top{TOP_K}_accuracy": round(topk_accuracy(scores, classes, y_test.values), 4),
        "train_time_s": round(train_s, 4),
        "inference_ms_mean": round(float(np.mean(times)), 3),
        "inference_ms_p95": round(float(np.percentile(times, 95)), 3),
        f"cv{n_splits}_accuracy_mean": round(float(cvr["test_acc"].mean()), 4),
        f"cv{n_splits}_accuracy_std": round(float(cvr["test_acc"].std()), 4),
        f"cv{n_splits}_macro_f1_mean": round(float(cvr["test_f1"].mean()), 4),
        f"cv{n_splits}_macro_f1_std": round(float(cvr["test_f1"].std()), 4),
    })
    print(f"{name}: accuracy {results[-1]['accuracy']} | macro-F1 {results[-1]['macro_f1']}")

res_df = pd.DataFrame(results)
res_df.to_csv(OUT / "metrics_models.csv", index=False)

# ----------------------------------------------------------------------------
# 5. Primary model details: per-class table, confusion matrix, examples
# ----------------------------------------------------------------------------
lr = fitted["Logistic Regression"]
pred_lr = lr.predict(X_test)
labels = list(lr.classes_)
report = pd.DataFrame(classification_report(y_test, pred_lr, labels=labels, output_dict=True, zero_division=0)).T
report.to_csv(OUT / "per_class_logistic_regression.csv")

cm = confusion_matrix(y_test, pred_lr, labels=labels)
pd.DataFrame(cm, index=labels, columns=labels).to_csv(OUT / "confusion_matrix_logistic_regression.csv")

side = max(6.5, 0.42 * len(labels) + 3)
fig, ax = plt.subplots(figsize=(side, side * 0.9))
ax.imshow(cm, cmap="Blues")
ax.set_xticks(range(len(labels)))
ax.set_yticks(range(len(labels)))
ax.set_xticklabels(labels, rotation=90, fontsize=7)
ax.set_yticklabels(labels, fontsize=7)
ax.set_xlabel("Predicted condition")
ax.set_ylabel("Actual condition")
ax.set_title("Confusion matrix: TF-IDF + Logistic Regression (test split)")
if len(labels) <= 30:
    for i in range(len(labels)):
        for j in range(len(labels)):
            if cm[i, j]:
                ax.text(j, i, cm[i, j], ha="center", va="center", fontsize=6,
                        color="white" if cm[i, j] > cm.max() / 2 else "black")
fig.tight_layout()
fig.savefig(OUT / "confusion_matrix_logistic_regression.png", dpi=200)
plt.close(fig)

fig, ax = plt.subplots(figsize=(6.5, 3.6))
x = np.arange(len(res_df))
ax.bar(x - 0.2, res_df["accuracy"], 0.4, label="Accuracy")
ax.bar(x + 0.2, res_df["macro_f1"], 0.4, label="Macro F1")
ax.set_xticks(x)
ax.set_xticklabels(res_df["model"])
ax.set_ylim(0, 1.05)
ax.set_ylabel("Score")
ax.set_title("Model comparison on the held-out test split")
ax.legend(loc="lower right")
fig.tight_layout()
fig.savefig(OUT / "model_comparison.png", dpi=200)
plt.close(fig)

# Illustrative examples (invented sentences, NOT taken from the dataset)
EXAMPLES = [
    "I have a high fever with chills and sweating, along with a severe headache and body aches",
    "My skin has an itchy red rash with small blisters on my arms and legs",
    "I feel burning pain in my upper stomach after eating and I often have acid in my throat",
]
vec = lr.named_steps["tfidfvectorizer"]
clf = lr.named_steps["logisticregression"]
terms = vec.get_feature_names_out()
example_rows = []
for text in EXAMPLES:
    feats = vec.transform([text])
    proba = clf.predict_proba(feats)[0]
    order = np.argsort(-proba)[:TOP_K]
    contrib = feats.toarray()[0] * clf.coef_[order[0]]
    key = [str(terms[i]) for i in np.argsort(-contrib)[:5] if contrib[i] > 0]
    example_rows.append({"text": text,
                         "top_predictions": [{"condition": str(clf.classes_[i]), "confidence": round(float(proba[i]), 3)} for i in order],
                         "key_terms": key})
(OUT / "examples.json").write_text(json.dumps(example_rows, indent=2), encoding="utf-8")

joblib.dump(lr, MODEL_FILE)

# ----------------------------------------------------------------------------
# 6. Environment + summary file for the paper assistant
# ----------------------------------------------------------------------------
env = {
    "generated": datetime.now().strftime("%Y-%m-%d %H:%M"),
    "python": platform.python_version(),
    "scikit_learn": sklearn.__version__,
    "pandas": pd.__version__,
    "numpy": np.__version__,
    "platform": f"{platform.system()} {platform.release()} ({platform.machine()})",
    "logical_cpus": os.cpu_count(),
    "random_seed": SEED,
}
(OUT / "environment.json").write_text(json.dumps(env, indent=2), encoding="utf-8")

L = []
L.append("# AI module results (E1, E2)")
L.append(f"Generated: {env['generated']} by train_eval.py | Python {env['python']}, scikit-learn {env['scikit_learn']} | {env['platform']}, {env['logical_cpus']} logical CPUs")
L.append("")
L.append("## Dataset")
for k, v in dataset_stats.items():
    L.append(f"- {k}: {v}")
L.append(f"- split: {len(train_idx)} train / {len(test_idx)} test (80/20, stratified, random_state={SEED}); split indices saved in split_indices.csv")
L.append("- features: TF-IDF, unigrams+bigrams, English stop words, sublinear TF (identical for all models)")
L.append("")
L.append("## E1 / E2 Model results on the held-out test split")
L.append("| Model | Accuracy | Macro P | Macro R | Macro F1 | Top-3 acc | Train time (s) | Inference mean (ms) | Inference p95 (ms) |")
L.append("|---|---|---|---|---|---|---|---|---|")
for r in results:
    L.append(f"| {r['model']} | {r['accuracy']} | {r['macro_precision']} | {r['macro_recall']} | {r['macro_f1']} | {r[f'top{TOP_K}_accuracy']} | {r['train_time_s']} | {r['inference_ms_mean']} | {r['inference_ms_p95']} |")
L.append("")
L.append(f"## {n_splits}-fold stratified cross-validation (whole dataset)")
L.append("| Model | Accuracy mean +/- std | Macro F1 mean +/- std |")
L.append("|---|---|---|")
for r in results:
    L.append(f"| {r['model']} | {r[f'cv{n_splits}_accuracy_mean']} +/- {r[f'cv{n_splits}_accuracy_std']} | {r[f'cv{n_splits}_macro_f1_mean']} +/- {r[f'cv{n_splits}_macro_f1_std']} |")
L.append("")
L.append("## Logistic Regression: weakest classes on the test split (by F1)")
per_class = report.loc[labels].sort_values("f1-score").head(5)
L.append("| Class | Precision | Recall | F1 | Support |")
L.append("|---|---|---|---|---|")
for cls, row in per_class.iterrows():
    L.append(f"| {cls} | {row['precision']:.3f} | {row['recall']:.3f} | {row['f1-score']:.3f} | {int(row['support'])} |")
L.append("")
L.append("## Illustrative predictions (invented sentences, not from the dataset)")
for ex in example_rows:
    preds = "; ".join(f"{p['condition']} ({p['confidence']})" for p in ex["top_predictions"])
    L.append(f"- \"{ex['text']}\" -> {preds} | key terms: {', '.join(ex['key_terms']) or 'none'}")
L.append("")
L.append("## Files")
L.append("metrics_models.csv, per_class_logistic_regression.csv, confusion_matrix_logistic_regression.png/.csv, model_comparison.png, dataset_stats.json, class_counts.csv, split_indices.csv, examples.json, environment.json; model saved to model.joblib")
L.append("")
L.append("## Caveats to state in the paper")
L.append("- Public, text-only, LLM-adapted dataset: high scores do not imply clinical performance.")
L.append("- Exact duplicate texts were removed before splitting to avoid train/test leakage.")
L.append("- Confidence values are model scores, not calibrated clinical probabilities.")
(OUT / "results_summary.md").write_text("\n".join(L), encoding="utf-8")

print("\nDone. Open results/results_summary.md and paste it into the paper assistant.")
