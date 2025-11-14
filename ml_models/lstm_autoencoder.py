import numpy as np
import pandas as pd
from tensorflow.keras import Sequential
from tensorflow.keras.layers import LSTM, RepeatVector, TimeDistributed, Dense
from train_utils import load_and_preprocess

CSV = "../data/sensor_data.csv"
TIMESTEPS = 10
EPOCHS = 10
BATCH = 32

df, Xs, _ = load_and_preprocess(CSV)

# build sequences
X_seq = np.array([Xs[i:i+TIMESTEPS] for i in range(len(Xs)-TIMESTEPS)])
print("LSTM Input Shape:", X_seq.shape)

# LSTM Autoencoder
model = Sequential([
    LSTM(64, activation='relu', input_shape=(TIMESTEPS, X_seq.shape[2])),
    RepeatVector(TIMESTEPS),
    LSTM(64, activation='relu', return_sequences=True),
    TimeDistributed(Dense(X_seq.shape[2]))
])
model.compile(optimizer='adam', loss='mse')
model.fit(X_seq, X_seq, epochs=EPOCHS, batch_size=BATCH, validation_split=0.1, verbose=1)

# Reconstruction error & threshold
recon = model.predict(X_seq)
mse = np.mean(np.power(X_seq - recon, 2), axis=(1,2))
thr = np.percentile(mse, 95)
print("Threshold:", thr)

anomalies = (mse > thr).astype(int)
df_out = df.iloc[TIMESTEPS:].copy()
df_out['anomaly_lstm'] = ["Anomaly" if a == 1 else "Normal" for a in anomalies]
df_out.to_csv("../data/lstm_results.csv", index=False)
print("Saved:", "../data/lstm_results.csv")
