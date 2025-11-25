# ml_models/isolation_forest.py
import os, joblib
import numpy as np
from sklearn.ensemble import IsolationForest
from .train_utils import save_if_model, load_if_model

def train_if(X_train, contamination=0.01):
    clf = IsolationForest(contamination=contamination, random_state=42)
    clf.fit(X_train)
    save_if_model(clf)
    return clf

def load_if():
    return load_if_model()
