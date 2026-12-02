import json
from pathlib import Path
import joblib
import pandas as pd
from ml.train_model import train_and_save

ROOT_DIR = Path(__file__).resolve().parent.parent
MODEL_PATH = ROOT_DIR / "ml" / "diorite_model.joblib"
META_PATH = ROOT_DIR / "ml" / "model_metadata.json"


class DioriteMLService:
    def __init__(self):
        self.pipeline = None
        self.metadata = {}
        self._load_or_train()

    def _load_or_train(self):
        try:
            if MODEL_PATH.exists() and META_PATH.exists():
                self.pipeline = joblib.load(MODEL_PATH)
                with open(META_PATH, "r", encoding="utf-8") as f:
                    self.metadata = json.load(f)
                # Quick smoke-test prediction to catch scikit-learn version mismatch
                self.predict_profit(100000.0, 100000.0, 200000.0, "New York")
                return
        except Exception:
            pass

        self.pipeline, self.metadata = train_and_save()

    def predict_profit(
        self,
        rd_spend: float,
        administration: float,
        marketing_spend: float,
        state: str,
    ) -> float:
        df = pd.DataFrame(
            [
                {
                    "R&D Spend": float(rd_spend),
                    "Administration": float(administration),
                    "Marketing Spend": float(marketing_spend),
                    "State": state,
                }
            ]
        )
        result = float(self.pipeline.predict(df)[0])
        return round(result, 2)


ml_service = DioriteMLService()
