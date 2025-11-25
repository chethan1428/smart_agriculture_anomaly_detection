# ml_models/train_utils.py
import os
import joblib
import numpy as np
from sklearn.preprocessing import StandardScaler
from tensorflow.keras.models import load_model

os.makedirs("models", exist_ok=True)

SCALER_PATH = os.path.join("models", "scaler.joblib")
IF_PATH = os.path.join("models", "if_model.joblib")
LSTM_PATH = os.path.join("models", "lstm_model.h5")
LSTM_THRESH_PATH = os.path.join("models", "lstm_threshold.txt")

def save_scaler(scaler):
    joblib.dump(scaler, SCALER_PATH)

def load_scaler():
    if os.path.exists(SCALER_PATH):
        return joblib.load(SCALER_PATH)
    return None

def save_if_model(model):
    joblib.dump(model, IF_PATH)

def load_if_model():
    if os.path.exists(IF_PATH):
        return joblib.load(IF_PATH)
    return None

def save_lstm_model(model, threshold):
    model.save(LSTM_PATH)
    with open(LSTM_THRESH_PATH, "w") as f:
        f.write(str(threshold))

def load_lstm_model():
    if os.path.exists(LSTM_PATH) and os.path.exists(LSTM_THRESH_PATH):
        model = load_model(LSTM_PATH)
        with open(LSTM_THRESH_PATH) as f:
            thresh = float(f.read().strip())
        return model, thresh
    return None, None

def prepare_features(df, feature_cols):
    X = df[feature_cols].values.astype(float)
    return X
