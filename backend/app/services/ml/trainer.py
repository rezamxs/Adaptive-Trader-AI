"""Model Training and Artifact Serialization."""
import hashlib
import os
import uuid
import joblib
from typing import Any, Dict, Optional
import numpy as np
from sqlalchemy.orm import Session

from backend.app.core.config import settings
from backend.app.core.logging import logger
from backend.app.core.metrics_integrity import metric_digest
from backend.app.models.ml_model import MLModelRecord
from backend.app.services.ml.models import (
    IStrategyModel,
    BaselineModel,
    LogisticRegressionStrategyModel,
    RandomForestStrategyModel,
)
from backend.app.services.ml.evaluator import ModelEvaluator


class ModelTrainer:
    """Trains, evaluates, and registers models as candidate artifacts."""

    def __init__(self, db: Optional[Session] = None):
        self.db = db

    def train_candidate(
        self,
        dataset_result: Dict[str, Any],
        algorithm: str = "logistic_regression",
        hyperparameters: Optional[Dict[str, Any]] = None,
        target_name: str = "target_tp_before_sl"
    ) -> Dict[str, Any]:
        """Trains a new candidate model, calculates metrics, saves artifacts."""
        hyperparameters = hyperparameters or {}
        
        # Instantiate model
        if algorithm == "logistic_regression":
            model: IStrategyModel = LogisticRegressionStrategyModel(**hyperparameters)
        elif algorithm == "random_forest":
            model = RandomForestStrategyModel(**hyperparameters)
        elif algorithm == "baseline":
            model = BaselineModel(**hyperparameters)
        else:
            raise ValueError(f"Unsupported algorithm '{algorithm}'. Choose 'logistic_regression', 'random_forest', or 'baseline'.")

        X_train, y_train = dataset_result["train_data"]
        X_val, y_val = dataset_result["val_data"]
        X_test, y_test = dataset_result["test_data"]
        feature_names = dataset_result["feature_names"]
        scaler = dataset_result.get("scaler")
        dataset_version_tag = dataset_result["version_tag"]

        # Do not train a binary classifier on a one-class training partition.
        train_classes = np.unique(np.asarray(y_train))
        if len(train_classes) != 2 or set(train_classes.tolist()) != {0, 1}:
            raise ValueError(
                "Training partition must contain both target classes 0 and 1; "
                f"found {train_classes.tolist()}."
            )

        # Prevent numerical failures from infinities that survived upstream transforms.
        for partition_name, partition in (
            ("train", X_train), ("validation", X_val), ("test", X_test)
        ):
            if not np.isfinite(np.asarray(partition, dtype=float)).all():
                raise ValueError(f"{partition_name.capitalize()} features contain non-finite values.")

        # 1. Fit Model
        model.fit(X_train, y_train)

        # 2. Evaluate on Train partition
        train_pred = model.predict(X_train)
        train_prob = model.predict_proba(X_train)
        train_metrics = ModelEvaluator.evaluate(y_train, train_pred, train_prob)

        # 3. Evaluate on held-out temporal validation partition. This partition is
        # distinct from train and test and is required for model-governance review.
        val_pred = model.predict(X_val) if len(X_val) > 0 else np.array([])
        val_prob = model.predict_proba(X_val) if len(X_val) > 0 else np.array([])
        validation_metrics = (
            ModelEvaluator.evaluate(y_val, val_pred, val_prob) if len(X_val) > 0 else {}
        )
        validation_metrics["sample_count"] = int(len(y_val))

        # 4. Evaluate on Independent Out-of-Time Test partition
        test_pred = model.predict(X_test) if len(X_test) > 0 else np.array([])
        test_prob = model.predict_proba(X_test) if len(X_test) > 0 else np.array([])
        test_metrics = ModelEvaluator.evaluate(y_test, test_pred, test_prob) if len(X_test) > 0 else {}

        test_metrics["sample_count"] = int(len(y_test))

        # 5. Compute Calibration Metrics on Test Set
        prob_pos_test = test_prob[:, 1] if test_prob.ndim == 2 else test_prob
        calibration_curve = ModelEvaluator.calculate_calibration_curve(y_test, prob_pos_test) if len(y_test) > 0 else []

        # 6. Serialize Artifact
        model_id = f"model_{algorithm[:6]}_{uuid.uuid4().hex[:8]}"
        artifact_dir = settings.ARTIFACTS_MODELS_DIR
        artifact_dir.mkdir(parents=True, exist_ok=True)
        artifact_path = artifact_dir / f"{model_id}.joblib"

        # H1: attest the metric payload before it is persisted anywhere.
        # Buglist item 34: train_metrics are part of the attested payload.
        metrics_digest = metric_digest(
            model_id, validation_metrics, test_metrics,
            walk_forward_metrics={}, train_metrics=train_metrics,
        )

        live_threshold = float(settings.LIVE_MODEL_PROB_THRESHOLD)
        artifact_payload = {
            "model_id": model_id,
            "algorithm": algorithm,
            "model": model,
            "scaler": scaler,
            "feature_names": feature_names,
            "hyperparameters": hyperparameters,
            "dataset_version_tag": dataset_version_tag,
            "validation_metrics": validation_metrics,
            "test_metrics": test_metrics,
            "metrics_digest": metrics_digest,
            # Buglist item 33: the live-inference threshold travels INSIDE the
            # attested artifact (byte-digest covered), so the value inference
            # actually uses is provably the one this model was registered with.
            # The evidence payloads (MLWF_THRESHOLD=0.5) are evaluated at the
            # fixed default — this field is the separate LIVE policy value.
            "live_prob_threshold": live_threshold,
            "evidence_threshold_note": (
                "promotion evidence (validation/test/ml_walk_forward) is "
                "evaluated at the fixed 0.5 model default"
            ),
        }
        tmp_artifact_path = artifact_dir / f".{model_id}.{uuid.uuid4().hex[:8]}.tmp"
        try:
            joblib.dump(artifact_payload, tmp_artifact_path)
            os.replace(tmp_artifact_path, artifact_path)
        except Exception:
            if tmp_artifact_path.exists():
                try:
                    tmp_artifact_path.unlink()
                except OSError:
                    pass
            raise

        # Minor-17: attest the artifact FILE BYTES at the only moment the file
        # is written — every later joblib.load verifies against this digest
        # BEFORE unpickling (pre-load, because joblib.load executes code).
        artifact_sha256 = hashlib.sha256(artifact_path.read_bytes()).hexdigest()

        # 6. Record Candidate in Database (Strictly as "candidate")
        if self.db:
            record = MLModelRecord(
                model_id=model_id,
                dataset_version_tag=dataset_version_tag,
                algorithm=algorithm,
                hyperparameters=hyperparameters,
                features_used=feature_names,
                target_name=target_name,
                train_metrics=train_metrics,
                validation_metrics=validation_metrics,
                test_metrics=test_metrics,
                calibration_metrics={"bins": calibration_curve},
                walk_forward_metrics={},
                status="candidate",  # NEVER automatically active
                artifact_path=str(artifact_path),
                metrics_digest=metrics_digest,
                artifact_sha256=artifact_sha256,
                live_prob_threshold=live_threshold,
            )
            self.db.add(record)
            try:
                self.db.commit()
            except Exception:
                self.db.rollback()
                if artifact_path.exists():
                    try:
                        artifact_path.unlink()
                    except OSError:
                        pass
                raise
            logger.info(f"Registered new model {model_id} as CANDIDATE in database.")

        return {
            "model_id": model_id,
            "status": "candidate",
            "artifact_path": str(artifact_path),
            "train_metrics": train_metrics,
            "validation_metrics": validation_metrics,
            "test_metrics": test_metrics,
            "calibration_curve": calibration_curve,
            "features_used": feature_names,
            "model_instance": model,
        }
