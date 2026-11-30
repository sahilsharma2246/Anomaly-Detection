
import pandas as pd
from sklearn.preprocessing import StandardScaler

FEATURE_COLS = ["temperature", "pressure", "vibration"]


def load_data(filepath: str) -> pd.DataFrame:
    df = pd.read_csv(filepath)

    # Clean column names
    df.columns = df.columns.str.strip().str.lower()

    # Check required columns
    missing = [col for col in FEATURE_COLS if col not in df.columns]

    if missing:
        raise ValueError(
            f"Missing columns: {', '.join(missing)}"
        )

    # Convert sensor columns to numeric
    for col in FEATURE_COLS:
        df[col] = pd.to_numeric(df[col], errors="coerce")

    # Remove missing or invalid readings
    df = df.dropna(subset=FEATURE_COLS)

    # Reset index
    df = df.reset_index(drop=True)

    if df.empty:
        raise ValueError("No valid sensor readings found in CSV.")

    return df


def scale_features(df: pd.DataFrame):
    scaler = StandardScaler()
    X_scaled = scaler.fit_transform(df[FEATURE_COLS])

    return X_scaled, scaler


def preprocess(filepath: str):
    df = load_data(filepath)
    X_scaled, scaler = scale_features(df)

    return df, X_scaled, scaler
