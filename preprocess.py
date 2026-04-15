"""
preprocess.py
─────────────
Handles all data loading and preprocessing for the anomaly detection system.
Uses StandardScaler to normalize sensor readings before feeding to the model.
"""

import pandas as pd
from sklearn.preprocessing import StandardScaler

# Columns used for anomaly detection (numeric sensor features only)
FEATURE_COLS = ["temperature", "pressure", "vibration"]


def load_data(filepath: str) -> pd.DataFrame:
    """
    Load a CSV file and return a cleaned DataFrame.
    Drops rows with missing values in sensor columns.
    """
    df = pd.read_csv(filepath)

    # Keep only rows that have all required sensor readings
    df = df.dropna(subset=FEATURE_COLS)

    # Reset index so row numbers are clean after dropping rows
    df = df.reset_index(drop=True)

    return df


def scale_features(df: pd.DataFrame):
    """
    Normalize sensor feature columns using StandardScaler.
    StandardScaler transforms each column to have mean=0 and std=1.
    This is important so that features with large ranges (e.g. temperature)
    don't dominate over features with small ranges (e.g. vibration).

    Returns:
        X_scaled  : numpy array of scaled features (used for model training)
        scaler    : fitted StandardScaler object (can be reused for new data)
    """
    scaler = StandardScaler()
    X_scaled = scaler.fit_transform(df[FEATURE_COLS])
    return X_scaled, scaler


def preprocess(filepath: str):
    """
    Full preprocessing pipeline:
      1. Load CSV
      2. Scale features
    Returns the DataFrame, scaled features array, and the fitted scaler.
    """
    df = load_data(filepath)
    X_scaled, scaler = scale_features(df)
    return df, X_scaled, scaler
