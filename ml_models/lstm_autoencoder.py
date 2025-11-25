# ml_models/lstm_autoencoder.py
import os
import numpy as np
from tensorflow.keras.models import Model, load_model
from tensorflow.keras.layers import Input, LSTM, RepeatVector, TimeDistributed, Dense
from tensorflow.keras.callbacks import EarlyStopping
from .train_utils import save_lstm_model, load_lstm_model

def build_lstm_autoencoder(timesteps, n_features, latent_dim=16):
    inputs = Input(shape=(timesteps, n_features))
    # encoder
    x = LSTM(64, activation='relu', return_sequences=True)(inputs)
    x = LSTM(32, activation='relu')(x)
    encoded = Dense(latent_dim, activation='relu')(x)
    # decoder
    x = RepeatVector(timesteps)(encoded)
    x = LSTM(32, activation='relu', return_sequences=True)(x)
    x = LSTM(64, activation='relu', return_sequences=True)(x)
    outputs = TimeDistributed(Dense(n_features))(x)
    model = Model(inputs, outputs)
    model.compile(optimizer='adam', loss='mse')
    return model

def train_lstm_autoencoder(X_train_seq, epochs=10, batch_size=32):
    # X_train_seq shape: (n_samples, timesteps, n_features)
    timesteps = X_train_seq.shape[1]
    n_features = X_train_seq.shape[2]
    model = build_lstm_autoencoder(timesteps, n_features)
    es = EarlyStopping(monitor='loss', patience=3, restore_best_weights=True)
    model.fit(X_train_seq, X_train_seq, epochs=epochs, batch_size=batch_size, callbacks=[es], verbose=1)
    # compute reconstruction errors on training set to set threshold
    recon = model.predict(X_train_seq)
    mse = np.mean(np.mean(np.square(recon - X_train_seq), axis=2), axis=1)  # mse per sample
    thresh = float(np.mean(mse) + 3 * np.std(mse))
    save_lstm_model(model, thresh)
    return model, thresh

def lstm_reconstruction_error(model, X_seq):
    recon = model.predict(X_seq)
    mse = np.mean(np.mean(np.square(recon - X_seq), axis=2), axis=1)
    return mse
