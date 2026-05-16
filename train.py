"""
earthquake_intensity_classifier_no_argparse.py

Single file pipeline to train a classifier that maps a single sensor column
named `field1` to earthquake intensity classes: Low, Medium, High.

Behavior
If PREDICT_VALUE is None the script will load /mnt/data/feeds.csv, train a model,
evaluate it, save the model and scaler, and write a confusion matrix image.
If PREDICT_VALUE is a float the script will load the saved model and scaler and
print a single prediction for that value.

Adjust the DATA_PATH, MODEL_OUT, SCALER_OUT, and PREDICT_VALUE variables below.
"""

import os
import joblib
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt

from sklearn.model_selection import train_test_split
from sklearn.preprocessing import StandardScaler
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import classification_report, confusion_matrix, accuracy_score

# ----------------- configuration -----------------

DATA_PATH = "feeds.csv"  # path to the CSV produced earlier
MODEL_OUT = "earthquake_intensity_model.joblib"
SCALER_OUT = "earthquake_scaler.joblib"
CONFUSION_OUT = "confusion_matrix.png"

# Set this variable to a float value to run a single prediction using saved model and scaler
PREDICT_VALUE = None  # e.g. 0.12 or None to perform training

RND = 42

# Intensity thresholds
THRESH_LOW = -0.5
THRESH_HIGH = 0.5

CLASS_NAMES = {0: "Low", 1: "Medium", 2: "High"}

# ----------------- helpers -----------------

def categorize_intensity(x: float, low: float = THRESH_LOW, high: float = THRESH_HIGH) -> int:
    if x < low:
        return 0
    if x > high:
        return 2
    return 1

def load_and_prepare(df_path: str) -> pd.DataFrame:
    if not os.path.exists(df_path):
        raise FileNotFoundError(f"CSV file not found at {df_path}")

    df = pd.read_csv(df_path)

    if 'field1' not in df.columns:
        raise ValueError("Input CSV must contain a column named 'field1'")

    df = df[['field1']].copy()
    df = df.dropna(subset=['field1']).reset_index(drop=True)
    df['field1'] = pd.to_numeric(df['field1'], errors='coerce')
    df = df.dropna(subset=['field1']).reset_index(drop=True)
    df['intensity'] = df['field1'].apply(categorize_intensity)

    return df

def train_and_evaluate(X: np.ndarray, y: np.ndarray, save_model_path: str, save_scaler_path: str, save_confusion_path: str):
    # decide stratify only if every class has at least 2 samples
    unique, counts = np.unique(y, return_counts=True)
    stratify_arg = y if (np.all(counts >= 2) and len(unique) > 1) else None

    X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.2, random_state=RND, stratify=stratify_arg)

    scaler = StandardScaler()
    X_train_s = scaler.fit_transform(X_train)
    X_test_s = scaler.transform(X_test)

    clf = RandomForestClassifier(n_estimators=200, random_state=RND, class_weight='balanced')
    clf.fit(X_train_s, y_train)

    y_pred = clf.predict(X_test_s)
    acc = accuracy_score(y_test, y_pred)
    report = classification_report(y_test, y_pred, target_names=[CLASS_NAMES[i] for i in sorted(CLASS_NAMES.keys())])
    cm = confusion_matrix(y_test, y_pred)

    print("Evaluation results")
    print("==================")
    print(f"Test accuracy: {acc:.4f}")
    print("\nClassification report:\n")
    print(report)
    print("Confusion matrix:\n")
    print(cm)

    # save model and scaler
    joblib.dump(clf, save_model_path)
    print(f"Saved model to {save_model_path}")
    joblib.dump(scaler, save_scaler_path)
    print(f"Saved scaler to {save_scaler_path}")

    # plot confusion matrix
    try:
        fig, ax = plt.subplots(figsize=(5, 4))
        im = ax.imshow(cm, interpolation='nearest')
        ax.set_title("Confusion matrix")
        ax.set_xlabel("Predicted")
        ax.set_ylabel("True")
        ax.set_xticks(np.arange(len(CLASS_NAMES)))
        ax.set_yticks(np.arange(len(CLASS_NAMES)))
        ax.set_xticklabels([CLASS_NAMES[i] for i in sorted(CLASS_NAMES.keys())])
        ax.set_yticklabels([CLASS_NAMES[i] for i in sorted(CLASS_NAMES.keys())])

        for i in range(cm.shape[0]):
            for j in range(cm.shape[1]):
                ax.text(j, i, format(cm[i, j], 'd'), ha="center", va="center")

        fig.tight_layout()
        fig.savefig(save_confusion_path)
        print(f"Saved confusion matrix plot to {save_confusion_path}")
    except Exception as e:
        print("Could not save confusion matrix plot. Error:", e)

    return clf, scaler

def predict_single(value: float, model_path: str, scaler_path: str = None):
    if not os.path.exists(model_path):
        raise FileNotFoundError("Saved model file not found. Train the model first or provide correct path.")

    clf = joblib.load(model_path)

    if scaler_path and os.path.exists(scaler_path):
        scaler = joblib.load(scaler_path)
        X = scaler.transform(np.array([[value]]))
    else:
        X = np.array([[value]])

    pred_label = int(clf.predict(X)[0])
    probs = None
    try:
        probs_arr = clf.predict_proba(X)[0]
        probs = {CLASS_NAMES[i]: float(probs_arr[i]) for i in range(len(probs_arr))}
    except Exception:
        probs = {CLASS_NAMES[i]: None for i in sorted(CLASS_NAMES.keys())}

    return {"value": float(value), "predicted_label": CLASS_NAMES[pred_label], "probabilities": probs}

# ----------------- main flow -----------------

if __name__ == "__main__":
    if PREDICT_VALUE is not None:
        # run single prediction
        try:
            result = predict_single(PREDICT_VALUE, MODEL_OUT, SCALER_OUT)
            print("Prediction result")
            print("=================")
            print(result)
        except Exception as e:
            print("Prediction failed. Error:", e)
    else:
        # train flow
        try:
            print("Loading and preparing data from", DATA_PATH)
            df = load_and_prepare(DATA_PATH)
        except Exception as e:
            raise SystemExit(f"Failed to load data. Error: {e}")

        print(f"Dataset contains {len(df)} rows after cleaning")
        counts = df['intensity'].value_counts().to_dict()
        print("Class distribution:", {CLASS_NAMES[k]: counts.get(k, 0) for k in sorted(CLASS_NAMES.keys())})

        X = df[['field1']].values
        y = df['intensity'].values

        # if model exists overwrite it by default
        try:
            clf, scaler = train_and_evaluate(X, y, MODEL_OUT, SCALER_OUT, CONFUSION_OUT)
            print("Training complete")
        except Exception as e:
            raise SystemExit(f"Training failed. Error: {e}")
