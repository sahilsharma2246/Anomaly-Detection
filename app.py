"""
app.py
──────
Flask web application for the AI-based anomaly detection system.
Routes:
  GET  /           → Home page
  GET  /detect     → Run detection on default dataset, show results
  POST /upload     → Accept user-uploaded CSV, run detection, show results
  GET  /api/chart  → JSON endpoint for Chart.js graph data
"""

import os
import json
import numpy as np
import pandas as pd
from flask import Flask, render_template, request, redirect, url_for, jsonify, session
from werkzeug.utils import secure_filename

from preprocess import preprocess, FEATURE_COLS, load_data, scale_features
from model import run_detection

# ── Flask setup ────────────────────────────────────────────────────────────────
app = Flask(__name__)
app.secret_key = "anomaly_detection_secret_2024"   # needed for session

UPLOAD_FOLDER   = os.path.join("dataset", "uploads")
DEFAULT_DATASET = os.path.join("dataset", "sensor_data.csv")
ALLOWED_EXT     = {"csv"}

os.makedirs(UPLOAD_FOLDER, exist_ok=True)


# ── Helpers ────────────────────────────────────────────────────────────────────
def allowed_file(filename):
    return "." in filename and filename.rsplit(".", 1)[1].lower() in ALLOWED_EXT


def run_pipeline(filepath: str, contamination: float = 0.08):
    """
    Full pipeline: load → preprocess → detect → return results dict.
    """
    df, X_scaled, scaler = preprocess(filepath)
    predictions, scores  = run_detection(X_scaled, contamination)

    # Attach results back to the dataframe
    df["anomaly_label"] = predictions   #  1 = Normal, -1 = Anomaly
    df["anomaly_score"] = np.round(scores, 4)
    df["status"]        = df["anomaly_label"].apply(
        lambda x: "Anomaly" if x == -1 else "Normal"
    )

    total      = len(df)
    n_anomaly  = int((df["anomaly_label"] == -1).sum())
    n_normal   = total - n_anomaly
    anomaly_pct = round((n_anomaly / total) * 100, 1)

    # Build chart-ready lists
    chart = {
        "labels":      df.index.tolist(),
        "temperature": df["temperature"].tolist(),
        "pressure":    df["pressure"].tolist(),
        "vibration":   df["vibration"].tolist(),
        "anomaly_idx": df[df["anomaly_label"] == -1].index.tolist(),
    }

    return {
        "df":          df,
        "chart":       chart,
        "total":       total,
        "n_anomaly":   n_anomaly,
        "n_normal":    n_normal,
        "anomaly_pct": anomaly_pct,
    }


# ── Routes ─────────────────────────────────────────────────────────────────────
@app.route("/")
def home():
    return render_template("index.html")


@app.route("/detect")
def detect():
    """Run detection on the default built-in dataset."""
    contamination = float(request.args.get("contamination", 0.08))
    result = run_pipeline(DEFAULT_DATASET, contamination)

    # Convert DataFrame to list of dicts for the template
    all_rows      = result["df"].to_dict(orient="records")
    anomaly_rows  = result["df"][result["df"]["anomaly_label"] == -1].to_dict(orient="records")

    # Store chart data in session for the /api/chart endpoint
    session["chart"] = result["chart"]

    return render_template(
        "results.html",
        all_rows      = all_rows,
        anomaly_rows  = anomaly_rows,
        total         = result["total"],
        n_anomaly     = result["n_anomaly"],
        n_normal      = result["n_normal"],
        anomaly_pct   = result["anomaly_pct"],
        contamination = contamination,
        source        = "Default Dataset (sensor_data.csv)",
    )


@app.route("/upload", methods=["GET", "POST"])
def upload():
    """Accept a user-uploaded CSV and run detection on it."""
    if request.method == "GET":
        return render_template("upload.html")

    # POST — handle file upload
    if "file" not in request.files:
        return render_template("upload.html", error="No file selected.")

    file = request.files["file"]
    if file.filename == "":
        return render_template("upload.html", error="No file selected.")

    if not allowed_file(file.filename):
        return render_template("upload.html", error="Only CSV files are allowed.")

    filename = secure_filename(file.filename)
    filepath = os.path.join(UPLOAD_FOLDER, filename)
    file.save(filepath)

    # Validate that required columns exist
    try:
        df_check = pd.read_csv(filepath)
        missing  = [c for c in FEATURE_COLS if c not in df_check.columns]
        if missing:
            return render_template(
                "upload.html",
                error=f"CSV is missing required columns: {', '.join(missing)}. "
                      f"Required: temperature, pressure, vibration"
            )
    except Exception as e:
        return render_template("upload.html", error=f"Could not read CSV: {str(e)}")

    contamination = float(request.form.get("contamination", 0.08))
    result = run_pipeline(filepath, contamination)

    all_rows     = result["df"].to_dict(orient="records")
    anomaly_rows = result["df"][result["df"]["anomaly_label"] == -1].to_dict(orient="records")
    session["chart"] = result["chart"]

    return render_template(
        "results.html",
        all_rows      = all_rows,
        anomaly_rows  = anomaly_rows,
        total         = result["total"],
        n_anomaly     = result["n_anomaly"],
        n_normal      = result["n_normal"],
        anomaly_pct   = result["anomaly_pct"],
        contamination = contamination,
        source        = f"Uploaded: {filename}",
    )


@app.route("/api/chart")
def api_chart():
    """Return chart data as JSON for Chart.js."""
    chart = session.get("chart", {})
    return jsonify(chart)


# ── Run ────────────────────────────────────────────────────────────────────────
if __name__ == "__main__":
    print("\n  ✦ Anomaly Detection System running at http://127.0.0.1:5000\n")
    app.run(debug=True, host="127.0.0.1", port=5000)
