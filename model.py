"""
model.py
────────
Isolation Forest anomaly detection model.

How Isolation Forest works (for viva):
  - It randomly selects a feature and a split value.
  - Anomalies are isolated quickly (fewer splits needed).
  - Normal points require more splits to isolate.
  - The algorithm returns:
       1  → Normal data point
      -1  → Anomaly
"""

from sklearn.ensemble import IsolationForest


def train_model(X_scaled, contamination: float = 0.08):
    """
    Train an Isolation Forest model on the scaled sensor data.

    Parameters:
        X_scaled     : numpy array of scaled features from StandardScaler
        contamination: expected proportion of anomalies in the dataset (0–0.5)
                       0.08 means we expect ~8% of readings to be anomalies

    Returns:
        model        : trained IsolationForest object
    """
    model = IsolationForest(
        n_estimators=100,       # number of isolation trees (more = more stable)
        contamination=contamination,
        random_state=42,        # seed for reproducibility
        max_samples="auto"
    )
    model.fit(X_scaled)
    return model


def predict_anomalies(model, X_scaled):
    """
    Use the trained model to predict which rows are anomalies.

    Returns:
        predictions : numpy array where  1 = Normal, -1 = Anomaly
        scores      : raw anomaly scores (more negative = more anomalous)
    """
    predictions = model.predict(X_scaled)   #  1 or -1
    scores      = model.decision_function(X_scaled)  # continuous score
    return predictions, scores


def run_detection(X_scaled, contamination: float = 0.08):
    """
    Convenience function: train + predict in one call.
    Returns predictions array and scores array.
    """
    model = train_model(X_scaled, contamination)
    predictions, scores = predict_anomalies(model, X_scaled)
    return predictions, scores
