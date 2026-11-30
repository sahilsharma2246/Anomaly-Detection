
import os
import numpy as np
import pandas as pd

from flask import Flask, render_template, request, jsonify
from werkzeug.utils import secure_filename

from preprocess import preprocess, FEATURE_COLS
from model import run_detection


# Flask Setup
app = Flask(__name__)
app.secret_key = "anomaly_detection_secret_2024"

UPLOAD_FOLDER = os.path.join("dataset", "uploads")
DEFAULT_DATASET = os.path.join("dataset", "sensor_data.csv")
ALLOWED_EXT = {"csv"}

os.makedirs(UPLOAD_FOLDER, exist_ok=True)

# Store latest chart data
latest_chart_data = {}


# Validate CSV filename
def allowed_file(filename):
    return (
        "." in filename
        and filename.rsplit(".", 1)[1].lower() in ALLOWED_EXT
    )


# Validate contamination percentage
def validate_contamination(value):
    try:
        value = float(value)

        if not 0 < value <= 50:
            raise ValueError

        return value / 100

    except (ValueError, TypeError):
        raise ValueError(
            "Contamination must be between 1% and 50%."
        )


# Main ML pipeline
def run_pipeline(filepath, contamination=0.08):

    df, X_scaled, scaler = preprocess(filepath)

    predictions, scores = run_detection(
        X_scaled,
        contamination
    )

    df["anomaly_label"] = predictions
    df["anomaly_score"] = np.round(scores, 4)

    df["status"] = df["anomaly_label"].apply(
        lambda x: "Anomaly" if x == -1 else "Normal"
    )

    # Calculate statistics
    total = len(df)

    if total == 0:
        raise ValueError("No valid sensor readings found.")

    n_anomaly = int(
        (df["anomaly_label"] == -1).sum()
    )

    n_normal = total - n_anomaly

    anomaly_pct = round(
        (n_anomaly / total) * 100, 1
    )

    # Prepare chart data
    chart = {
        "labels": df.index.tolist(),

        "temperature": df["temperature"].astype(float).tolist(),

        "pressure": df["pressure"].astype(float).tolist(),

        "vibration": df["vibration"].astype(float).tolist(),

        "anomaly_idx": df.loc[
            df["anomaly_label"] == -1
        ].index.tolist()
    }

    # Verify chart arrays
    for column in FEATURE_COLS:
        if len(chart[column]) != total:
            raise ValueError(
                f"Invalid chart data for {column}"
            )

    print("\n--- CHART DATA DEBUG ---")
    print("Total readings:", total)
    print("Temperature:", len(chart["temperature"]))
    print("Pressure:", len(chart["pressure"]))
    print("Vibration:", len(chart["vibration"]))
    print("Anomalies:", len(chart["anomaly_idx"]))
    print("------------------------\n")

    return {
        "df": df,
        "chart": chart,
        "total": total,
        "n_anomaly": n_anomaly,
        "n_normal": n_normal,
        "anomaly_pct": anomaly_pct
    }


# Home page
@app.route("/")
def home():
    return render_template("index.html")


# Detect using default dataset
@app.route("/detect")
def detect():

    global latest_chart_data

    try:
        contamination = validate_contamination(
            request.args.get("contamination", 8)
        )

        result = run_pipeline(
            DEFAULT_DATASET,
            contamination
        )

        latest_chart_data = result["chart"]

        all_rows = result["df"].to_dict(
            orient="records"
        )

        anomaly_rows = result["df"][
            result["df"]["anomaly_label"] == -1
        ].to_dict(orient="records")

        return render_template(
            "results.html",
            all_rows=all_rows,
            anomaly_rows=anomaly_rows,
            total=result["total"],
            n_anomaly=result["n_anomaly"],
            n_normal=result["n_normal"],
            anomaly_pct=result["anomaly_pct"],
            contamination=contamination,
            source="Default Dataset (sensor_data.csv)"
        )

    except Exception as e:
        app.logger.exception("Detection failed")

        return render_template(
            "index.html",
            error=str(e)
        ), 400


# Upload CSV
@app.route("/upload", methods=["GET", "POST"])
def upload():

    global latest_chart_data

    if request.method == "GET":
        return render_template("upload.html")

    if "file" not in request.files:
        return render_template(
            "upload.html",
            error="No file selected."
        )

    file = request.files["file"]

    if file.filename == "":
        return render_template(
            "upload.html",
            error="No file selected."
        )

    if not allowed_file(file.filename):
        return render_template(
            "upload.html",
            error="Only CSV files are allowed."
        )

    filename = secure_filename(file.filename)

    if not filename:
        return render_template(
            "upload.html",
            error="Invalid filename."
        )

    filepath = os.path.join(
        UPLOAD_FOLDER,
        filename
    )

    try:
        file.save(filepath)

        # Validate CSV columns
        df_check = pd.read_csv(filepath)

        df_check.columns = (
            df_check.columns.str.strip().str.lower()
        )

        missing = [
            col for col in FEATURE_COLS
            if col not in df_check.columns
        ]

        if missing:
            raise ValueError(
                f"Missing required columns: {', '.join(missing)}"
            )

        if df_check.empty:
            raise ValueError("Uploaded CSV is empty.")

        contamination = validate_contamination(
            request.form.get("contamination", 8)
        )

        result = run_pipeline(
            filepath,
            contamination
        )

        latest_chart_data = result["chart"]

        all_rows = result["df"].to_dict(
            orient="records"
        )

        anomaly_rows = result["df"][
            result["df"]["anomaly_label"] == -1
        ].to_dict(orient="records")

        return render_template(
            "results.html",
            all_rows=all_rows,
            anomaly_rows=anomaly_rows,
            total=result["total"],
            n_anomaly=result["n_anomaly"],
            n_normal=result["n_normal"],
            anomaly_pct=result["anomaly_pct"],
            contamination=contamination,
            source=f"Uploaded: {filename}"
        )

    except Exception as e:
        app.logger.exception("CSV upload failed")

        return render_template(
            "upload.html",
            error=f"Could not process CSV: {str(e)}"
        ), 400


# Chart API
@app.route("/api/chart")
def api_chart():

    if not latest_chart_data:
        return jsonify({
            "error": "No chart data available.",
            "labels": [],
            "temperature": [],
            "pressure": [],
            "vibration": [],
            "anomaly_idx": []
        }), 404

    return jsonify(latest_chart_data)


# Run Flask application
if __name__ == "__main__":

    print(
        "\n Anomaly Detection System running at "
        "http://127.0.0.1:5000\n"
    )

    app.run(
        debug=True,
        host="127.0.0.1",
        port=5000
    )
