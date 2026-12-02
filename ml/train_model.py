"""
Diorite AI Model Training Pipeline
Trains a Multiple Linear Regression (OLS) model on 50_Startups_dataset.csv,
evaluates performance (R2, MAE, MSE, RMSE), saves joblib pipeline, JSON metadata,
and exports branded matplotlib figures for reporting.
"""
import json
from pathlib import Path
import joblib
import numpy as np
import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.linear_model import LinearRegression
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score
from sklearn.model_selection import train_test_split
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder

ROOT_DIR = Path(__file__).resolve().parent.parent
DATA_PATH = ROOT_DIR / "data" / "50_Startups_dataset.csv"
MODEL_PATH = ROOT_DIR / "ml" / "diorite_model.joblib"
META_PATH = ROOT_DIR / "ml" / "model_metadata.json"


def train_and_save() -> tuple[Pipeline, dict]:
    df = pd.read_csv(DATA_PATH)
    if "Unnamed: 0" in df.columns:
        df = df.drop(columns=["Unnamed: 0"])

    X = df[["R&D Spend", "Administration", "Marketing Spend", "State"]]
    y = df["Profit"]

    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=0.2, random_state=0
    )

    preprocessor = ColumnTransformer(
        transformers=[
            ("num", "passthrough", ["R&D Spend", "Administration", "Marketing Spend"]),
            ("cat", OneHotEncoder(drop="first", handle_unknown="ignore"), ["State"]),
        ]
    )

    pipeline = Pipeline(
        steps=[
            ("preprocessor", preprocessor),
            ("regressor", LinearRegression()),
        ]
    )

    pipeline.fit(X_train, y_train)
    y_pred = pipeline.predict(X_test)

    r2 = float(r2_score(y_test, y_pred))
    mae = float(mean_absolute_error(y_test, y_pred))
    mse = float(mean_squared_error(y_test, y_pred))
    rmse = float(np.sqrt(mse))

    MODEL_PATH.parent.mkdir(parents=True, exist_ok=True)
    joblib.dump(pipeline, MODEL_PATH)

    feature_names = list(pipeline.named_steps["preprocessor"].get_feature_names_out())
    coefs = pipeline.named_steps["regressor"].coef_
    intercept = float(pipeline.named_steps["regressor"].intercept_)

    clean_coef_map = {
        fn.replace("num__", "").replace("cat__", ""): round(float(c), 4)
        for fn, c in zip(feature_names, coefs)
    }

    corr = df.corr(numeric_only=True)["Profit"].to_dict()
    state_counts = df["State"].value_counts().to_dict()
    state_avg_profit = df.groupby("State")["Profit"].mean().round(2).to_dict()

    test_comparison = [
        {
            "sample": f"Startup #{idx}",
            "actual": round(float(actual), 2),
            "predicted": round(float(pred), 2),
            "error": round(float(actual - pred), 2),
        }
        for idx, (actual, pred) in enumerate(zip(y_test.values, y_pred), start=1)
    ]

    metadata = {
        "model_name": "Multiple Linear Regression (OLS)",
        "dataset_name": "50 Startups Financial Dataset",
        "total_rows": int(len(df)),
        "train_rows": int(len(X_train)),
        "test_rows": int(len(X_test)),
        "split_ratio": "80% Train / 20% Test",
        "random_state": 0,
        "features": ["R&D Spend", "Administration", "Marketing Spend", "State"],
        "target": "Profit",
        "encoding": "OneHotEncoder (drop='first', baseline='California')",
        "metrics": {
            "r2_score": round(r2, 4),
            "r2_percent": round(r2 * 100, 2),
            "mae": round(mae, 2),
            "mse": round(mse, 2),
            "rmse": round(rmse, 2),
        },
        "intercept": round(intercept, 2),
        "coefficients": clean_coef_map,
        "correlations": {k: round(float(v), 4) for k, v in corr.items() if k != "Profit"},
        "dataset_stats": {
            "rd_spend": {"min": round(float(df["R&D Spend"].min()), 2), "mean": round(float(df["R&D Spend"].mean()), 2), "max": round(float(df["R&D Spend"].max()), 2)},
            "administration": {"min": round(float(df["Administration"].min()), 2), "mean": round(float(df["Administration"].mean()), 2), "max": round(float(df["Administration"].max()), 2)},
            "marketing_spend": {"min": round(float(df["Marketing Spend"].min()), 2), "mean": round(float(df["Marketing Spend"].mean()), 2), "max": round(float(df["Marketing Spend"].max()), 2)},
            "profit": {"min": round(float(df["Profit"].min()), 2), "mean": round(float(df["Profit"].mean()), 2), "max": round(float(df["Profit"].max()), 2)},
        },
        "state_counts": state_counts,
        "state_avg_profit": state_avg_profit,
        "test_comparison": test_comparison,
    }

    with open(META_PATH, "w", encoding="utf-8") as f:
        json.dump(metadata, f, indent=2)

    return pipeline, metadata


if __name__ == "__main__":
    _, meta = train_and_save()
    print("Diorite ML model trained and saved successfully!")
    print(f"R2 Score : {meta['metrics']['r2_score']} ({meta['metrics']['r2_percent']}%)")
    print(f"MAE      : ${meta['metrics']['mae']:,.2f}")
    print(f"MSE      : {meta['metrics']['mse']:,.2f}")
    print(f"RMSE     : ${meta['metrics']['rmse']:,.2f}")
