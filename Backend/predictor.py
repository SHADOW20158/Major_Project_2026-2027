from pathlib import Path

import joblib

# Location of the trained model created by AI_Module/train_eval.py
MODEL_FILE = Path(__file__).resolve().parent.parent / "AI_Module" / "model.joblib"

# Shown with every prediction, since this is decision support only
DISCLAIMER = (
    "Preliminary decision-support output, not a medical diagnosis. "
    "It must be reviewed by a qualified clinician."
)

_model = None


# Loads the model once and reuses it for later requests.
def _load():
    global _model
    if _model is None:
        _model = joblib.load(MODEL_FILE)
    return _model


# Predicts likely conditions for a symptom description.
# Returns the top predictions with confidence and the words that drove the result.
def predict_condition(text: str, top_k: int = 3) -> dict:
    model = _load()
    vectorizer = model.named_steps["tfidfvectorizer"]
    classifier = model.named_steps["logisticregression"]

    features = vectorizer.transform([text])
    probabilities = classifier.predict_proba(features)[0]

    # The top_k most likely conditions
    order = probabilities.argsort()[::-1][:top_k]
    top = [
        {"condition": str(classifier.classes_[i]), "confidence": round(float(probabilities[i]), 3)}
        for i in order
    ]

    # Explanation: the words that pushed hardest toward the top prediction
    best = order[0]
    contributions = features.toarray()[0] * classifier.coef_[best]
    words = vectorizer.get_feature_names_out()
    key_idx = contributions.argsort()[::-1][:5]
    keywords = [str(words[i]) for i in key_idx if contributions[i] > 0]

    return {
        "top_predictions": top,
        "key_symptom_terms": keywords,
        "disclaimer": DISCLAIMER,
    }