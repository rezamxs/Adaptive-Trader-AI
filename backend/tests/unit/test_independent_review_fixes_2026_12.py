"""Regression tests for the 2026-12 independent code review fixes."""
import io
import json
import logging
import zipfile
from datetime import datetime, timedelta, timezone
from logging.handlers import RotatingFileHandler
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import MagicMock

import numpy as np
import pandas as pd
import pytest
from fastapi.testclient import TestClient
from pydantic import ValidationError
from sqlalchemy import create_engine, inspect as sa_inspect
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

import backend.app.models  # noqa: F401
from backend.app.core.config import Settings, settings
from backend.app.db.base import Base, utc_now_naive
from backend.app.main import app


@pytest.fixture
def review_db(tmp_path, monkeypatch):
    monkeypatch.setattr(settings, "DATA_RAW_DIR", tmp_path / "raw")
    monkeypatch.setattr(settings, "DATA_PROCESSED_DIR", tmp_path / "processed")
    monkeypatch.setattr(settings, "ARTIFACTS_MODELS_DIR", tmp_path / "models")
    monkeypatch.setattr(settings, "ARTIFACTS_REPORTS_DIR", tmp_path / "reports")
    engine = create_engine(
        "sqlite://",
        poolclass=StaticPool,
        connect_args={"check_same_thread": False},
    )
    Base.metadata.create_all(engine)
    factory = sessionmaker(bind=engine)
    session = factory()
    yield session, tmp_path, engine
    session.close()
    engine.dispose()


# ---------------------------------------------------------------------------
# 1. File logging attaches after console-only import & emits valid JSON
# ---------------------------------------------------------------------------

def test_setup_logging_attaches_rotating_file_handler_after_console_only_logger(tmp_path):
    from backend.app.core.logging import _console_only_logger, setup_logging

    name = "review_2026_12_logging_test"
    lg = logging.getLogger(name)
    for h in list(lg.handlers):
        lg.removeHandler(h)
        h.close()

    try:
        # Simulate module-import state: console handler already attached.
        _console_only_logger(log_level="INFO", logger_name=name)
        assert len(lg.handlers) == 1
        assert not any(isinstance(h, RotatingFileHandler) for h in lg.handlers)

        # Startup call MUST still attach RotatingFileHandler and update level.
        setup_logging(log_level="DEBUG", log_dir=str(tmp_path), logger_name=name)
        file_handlers = [h for h in lg.handlers if isinstance(h, RotatingFileHandler)]
        assert len(file_handlers) == 1
        assert lg.level == logging.DEBUG

        # Message with quotes and newlines must serialize to valid single-line JSON.
        lg.debug('quote "test" and\nnewline پیام')
        for h in lg.handlers:
            h.flush()

        log_lines = (tmp_path / "app.log").read_text(encoding="utf-8").strip().splitlines()
        assert len(log_lines) == 1
        parsed = json.loads(log_lines[0])
        assert parsed["level"] == "DEBUG"
        assert 'quote "test" and\nnewline پیام' == parsed["message"]
    finally:
        for h in list(lg.handlers):
            lg.removeHandler(h)
            h.close()


# ---------------------------------------------------------------------------
# 2. Config fields & validation (heartbeat timeout, schedule hour, env_file)
# ---------------------------------------------------------------------------

def test_config_exposes_worker_heartbeat_and_validates_schedule_hour():
    cfg = Settings(WORKER_CYCLE_HEARTBEAT_TIMEOUT_SECONDS=45.0, TRAINING_SCHEDULE_HOUR_UTC=23, _env_file=None)
    assert cfg.WORKER_CYCLE_HEARTBEAT_TIMEOUT_SECONDS == pytest.approx(45.0)
    assert cfg.TRAINING_SCHEDULE_HOUR_UTC == 23

    with pytest.raises(ValidationError):
        Settings(TRAINING_SCHEDULE_HOUR_UTC=24, _env_file=None)
    with pytest.raises(ValidationError):
        Settings(TRAINING_SCHEDULE_HOUR_UTC=-1, _env_file=None)
    with pytest.raises(ValidationError):
        Settings(WORKER_CYCLE_HEARTBEAT_TIMEOUT_SECONDS=float("nan"), _env_file=None)
    with pytest.raises(ValidationError):
        Settings(WORKER_CYCLE_HEARTBEAT_TIMEOUT_SECONDS=-5.0, _env_file=None)

    env_file = Path(str(Settings.model_config["env_file"]))
    assert env_file.is_absolute(), "env_file must be repo-root-anchored, not CWD-relative"


# ---------------------------------------------------------------------------
# 3. CORS uses explicit methods and headers with allow_credentials=True
# ---------------------------------------------------------------------------

def test_cors_middleware_avoids_wildcards_with_credentials():
    cors_mw = next(mw for mw in app.user_middleware if mw.cls.__name__ == "CORSMiddleware")
    assert cors_mw.kwargs.get("allow_credentials") is True
    assert "*" not in cors_mw.kwargs.get("allow_methods", [])
    assert "*" not in cors_mw.kwargs.get("allow_headers", [])
    assert "X-API-TOKEN" in cors_mw.kwargs.get("allow_headers", [])


# ---------------------------------------------------------------------------
# 4. Shared provider refcount release on connect() exception & status fields
# ---------------------------------------------------------------------------

def test_system_status_and_training_release_provider_when_connect_raises(isolated_app_db, monkeypatch):
    from backend.app.services.market_data import provider_manager
    from backend.app.services.ml.training import train_candidate_from_market

    boom_provider = MagicMock()
    boom_provider.is_connected.return_value = False
    boom_provider.connect.side_effect = RuntimeError("terminal IPC crash")

    monkeypatch.setattr(provider_manager, "_shared_provider", boom_provider)
    monkeypatch.setattr(provider_manager, "_active_users", 0)

    # 1) /system/status path
    client = TestClient(app, raise_server_exceptions=False)
    resp = client.get("/api/v1/system/status", headers={"X-API-TOKEN": settings.API_TOKEN})
    assert resp.status_code == 500
    assert provider_manager._active_users == 0

    # 2) train_candidate_from_market path
    with isolated_app_db() as db:
        with pytest.raises(RuntimeError, match="terminal IPC crash"):
            train_candidate_from_market(db, "XAUUSD", "M1", 200, 15, "logistic_regression")
    assert provider_manager._active_users == 0


def test_training_rejects_none_symbol_point_as_data_error(review_db, monkeypatch):
    from backend.app.services.market_data import provider_manager
    from backend.app.services.ml.training import TrainingDataError, train_candidate_from_market

    session, _, _ = review_db
    stub = MagicMock()
    stub.connect.return_value = True
    stub.get_historical_dataframe.return_value = pd.DataFrame()
    stub.get_symbol_info.return_value = SimpleNamespace(spread=15, point=None)
    monkeypatch.setattr(provider_manager, "_shared_provider", stub)

    with pytest.raises(TrainingDataError, match="invalid point/spread"):
        train_candidate_from_market(session, "XAUUSD", "M1", 200, 15, "logistic_regression")


def test_system_status_exposes_risk_limits_and_training_scheduler(isolated_app_db, monkeypatch):
    from backend.app.services.market_data import provider_manager

    stub = MagicMock()
    stub.is_connected.return_value = False
    stub.connect.return_value = False
    monkeypatch.setattr(provider_manager, "_shared_provider", stub)

    client = TestClient(app, raise_server_exceptions=False)
    resp = client.get("/api/v1/system/status", headers={"X-API-TOKEN": settings.API_TOKEN})
    assert resp.status_code == 200
    body = resp.json()
    assert body["risk_limits"]["max_daily_loss_percent"] == settings.MAX_DAILY_LOSS_PERCENT
    assert "training_scheduler" in body


# ---------------------------------------------------------------------------
# 5. Upload extension allowlist, cumulative decompression bomb, & lazy BM25
# ---------------------------------------------------------------------------

def test_upload_rejects_disallowed_extensions_and_blank_filename(isolated_app_db):
    client = TestClient(app, raise_server_exceptions=False)
    headers = {"X-API-TOKEN": settings.API_TOKEN}

    resp_exe = client.post(
        "/api/v1/documents/upload",
        files={"file": ("malware.exe", b"MZ\x90\x00", "application/octet-stream")},
        data={"description": "bad"},
        headers=headers,
    )
    assert resp_exe.status_code == 400
    assert "Unsupported file extension" in resp_exe.json()["detail"]

    resp_no_ext = client.post(
        "/api/v1/documents/upload",
        files={"file": ("README", b"some content", "text/plain")},
        data={"description": "no ext"},
        headers=headers,
    )
    assert resp_no_ext.status_code == 400


def test_manager_rejects_empty_filename(review_db):
    from backend.app.services.knowledge.manager import KnowledgeManager

    session, _, _ = review_db
    with pytest.raises(ValueError, match="non-empty"):
        KnowledgeManager(session).ingest_document(None, b"Rule: buy")


def test_zip_and_xlsx_cumulative_decompression_bomb_rejected(monkeypatch):
    from backend.app.services.knowledge import parsers

    # Set a tight cumulative limit (1 KB) while per-member limit stays larger (4 KB)
    monkeypatch.setattr(parsers, "_MAX_MEMBER_BYTES", 4096)
    monkeypatch.setattr(parsers, "_MAX_TOTAL_DECOMPRESSED_BYTES", 1024)

    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        for i in range(4):
            zf.writestr(f"part_{i}.txt", "A" * 400)  # each < 4096, total 1600 > 1024

    with pytest.raises(ValueError, match="total decompressed size"):
        parsers.DocumentParser.parse_zip(buf.getvalue())

    with pytest.raises(ValueError, match="total decompressed size"):
        parsers.DocumentParser.parse_excel(buf.getvalue())


def test_ingest_invalidates_bm25_lazily_and_search_still_finds_new_doc(review_db):
    from backend.app.services.knowledge.manager import KnowledgeManager

    session, _, _ = review_db
    km = KnowledgeManager(session, auto_refresh_retriever=False)
    doc, _ = km.ingest_document(
        "orderflow_fixture.txt",
        "جلسه ۱: بررسی جذب سفارشات (Absorption) و دلتا در تایم‌فریم M15 روی XAUUSD.".encode("utf-8"),
        "fixture",
    )
    assert doc.processing_status == "completed"
    # With auto_refresh_retriever=False (upload/inbox path), ingest must NOT eagerly build BM25
    assert km.retriever._corpus_cached is False

    # Searching lazily builds the index and retrieves the new document
    res = km.query_knowledge_grounded("مفهوم absorption و دلتا چیست؟")
    assert res["evidence_found"] is True
    assert res["primary_source"] == "orderflow_fixture.txt"

    miss = km.query_knowledge_grounded("معادلات کوانتومی فضانوردی چیست؟")
    assert miss["evidence_found"] is False
    assert miss["status"] == "NOT_FOUND"


# ---------------------------------------------------------------------------
# 6. Atomic ML artifact update rollback, single active model index, dataset race
# ---------------------------------------------------------------------------

def test_attach_walk_forward_restores_artifact_bytes_on_db_commit_failure(review_db, monkeypatch):
    from backend.app.models.ml_model import MLModelRecord
    from backend.app.services.dataset.pipeline import DatasetPipeline
    from backend.app.services.market_data.base import TimeFrame
    from backend.app.services.market_data.mock_provider import MockMarketDataProvider
    from backend.app.services.ml.registry import ModelRegistry
    from backend.app.services.ml.trainer import ModelTrainer

    session, _, _ = review_db
    df = MockMarketDataProvider().get_historical_dataframe("EURUSD", TimeFrame.M15, count=300)
    ds = DatasetPipeline(db=session).build_dataset(df, "EURUSD", "M15", horizon_bars=10)
    res = ModelTrainer(db=session).train_candidate(ds, algorithm="logistic_regression")

    record = session.query(MLModelRecord).filter_by(model_id=res["model_id"]).one()
    artifact_path = Path(record.artifact_path)
    original_bytes = artifact_path.read_bytes()
    original_sha = record.artifact_sha256

    reg = ModelRegistry(session)
    monkeypatch.setattr(session, "commit", MagicMock(side_effect=RuntimeError("simulated DB lock")))

    with pytest.raises(RuntimeError, match="simulated DB lock"):
        reg._commit_with_atomic_artifact_update(
            record, artifact_path, {"tampered_in_flight": True}
        )

    assert artifact_path.read_bytes() == original_bytes, "artifact bytes must be restored on DB rollback"
    assert reg._sha256_file(artifact_path) == original_sha


def test_single_active_model_partial_unique_index(review_db):
    from backend.app.models.ml_model import MLModelRecord

    session, _, engine = review_db
    idx_names = {idx["name"] for idx in sa_inspect(engine).get_indexes("ml_models")}
    assert "ux_ml_models_single_active" in idx_names

    def _mk(mid, status):
        return MLModelRecord(
            model_id=mid, dataset_version_tag="ds_1", algorithm="baseline",
            hyperparameters={}, features_used=["f1"], target_name="t",
            train_metrics={}, validation_metrics={}, test_metrics={},
            calibration_metrics={}, walk_forward_metrics={},
            status=status, artifact_path=f"/tmp/{mid}.joblib",
        )

    # Multiple candidates/archived allowed
    session.add_all([_mk("m_c1", "candidate"), _mk("m_c2", "candidate"), _mk("m_a1", "active")])
    session.commit()

    # Second simultaneous active model must be rejected by the DB
    session.add(_mk("m_a2", "active"))
    with pytest.raises(IntegrityError):
        session.commit()
    session.rollback()


def test_dataset_pipeline_handles_concurrent_version_tag_integrity_error(review_db, monkeypatch):
    from backend.app.services.dataset.pipeline import DatasetPipeline
    from backend.app.services.market_data.base import TimeFrame
    from backend.app.services.market_data.mock_provider import MockMarketDataProvider

    session, _, _ = review_db
    df = MockMarketDataProvider().get_historical_dataframe("EURUSD", TimeFrame.M15, count=200)

    real_commit = session.commit
    state = {"raised": False}

    def _racing_commit():
        if not state["raised"]:
            state["raised"] = True
            raise IntegrityError("INSERT", {}, Exception("UNIQUE constraint failed: dataset_versions.version_tag"))
        return real_commit()

    monkeypatch.setattr(session, "commit", _racing_commit)
    res = DatasetPipeline(db=session).build_dataset(df, "EURUSD", "M15", horizon_bars=10)
    assert res["version_tag"]
    assert state["raised"] is True


# ---------------------------------------------------------------------------
# 7. Flat-market RSI == 50.0 & Calibration curve includes prob == 1.0
# ---------------------------------------------------------------------------

def test_compute_rsi_on_flat_and_monotonic_prices():
    from backend.app.services.dataset.features import FeatureEngineer

    idx = pd.date_range("2026-01-01", periods=30, freq="15min", tz="UTC")
    flat_df = pd.DataFrame(
        {"open": 2000.0, "high": 2000.0, "low": 2000.0, "close": 2000.0},
        index=idx,
    )
    out_flat = FeatureEngineer.compute_rsi(flat_df, period=14)
    assert out_flat["rsi_14"].iloc[-1] == pytest.approx(50.0)
    assert np.isnan(out_flat["rsi_14"].iloc[0])

    rising = np.linspace(2000.0, 2030.0, 30)
    up_df = pd.DataFrame(
        {"open": rising, "high": rising, "low": rising, "close": rising},
        index=idx,
    )
    out_up = FeatureEngineer.compute_rsi(up_df, period=14)
    assert out_up["rsi_14"].iloc[-1] == pytest.approx(100.0)


def test_calibration_curve_includes_exact_probability_one():
    from backend.app.services.ml.evaluator import ModelEvaluator

    y_true = np.array([0, 0, 1, 1, 1])
    y_prob = np.array([0.0, 0.2, 0.8, 1.0, 1.0])
    bins = ModelEvaluator.calculate_calibration_curve(y_true, y_prob, n_bins=5)
    assert sum(b["sample_count"] for b in bins) == len(y_true)


# ---------------------------------------------------------------------------
# 8. Retention archive skips unfinalized demo_orders (PENDING/EXECUTION_UNKNOWN)
# ---------------------------------------------------------------------------

def test_retention_archive_excludes_unfinalized_demo_orders(review_db):
    from backend.app.models.order import DemoOrder
    from backend.app.services.worker.market_worker import prune_operational_records

    session, _, _ = review_db
    old = utc_now_naive() - timedelta(days=45)
    for oid, status in [("o_pend", "PENDING"), ("o_unk", "EXECUTION_UNKNOWN"), ("o_fill", "FILLED")]:
        session.add(DemoOrder(
            order_id=oid, signal_id=f"s_{oid}", idempotency_key=f"k_{oid}",
            symbol="XAUUSD", order_type="BUY", volume=0.01, requested_price=2000.0,
            stop_loss=1990.0, take_profit=2020.0, status=status, created_at=old,
        ))
    session.commit()

    deleted = prune_operational_records(session, demo_order_days=30)
    assert deleted["demo_orders"] == 1

    archive_file = (
        Path(settings.ARTIFACTS_REPORTS_DIR) / "archive" / "demo_orders"
        / f"{old.strftime('%Y-%m')}.json"
    )
    archived = json.loads(archive_file.read_text(encoding="utf-8"))
    assert archived["archived_count"] == 1
    assert archived["by_status"] == {"FILLED": 1}


# ---------------------------------------------------------------------------
# 9. Risk weekend rejection, PositionSizer fail-closed, Executor immediate fill,
#    & BacktestRequest finite float validation
# ---------------------------------------------------------------------------

def test_risk_engine_blocks_saturday_and_sunday_session(review_db):
    from backend.app.services.market_data.base import AccountDetails, Quote, SymbolInfo
    from backend.app.services.risk.risk_engine import RiskEngine

    session, _, _ = review_db
    risk = RiskEngine(session)
    account = AccountDetails("****1", "Demo", "USD", 100, 10000.0, 10000.0, 0.0, 10000.0, 0, True)
    sym = SymbolInfo("EURUSD", 5, 0.00001, 10, 0.00001, 1.0, 0.01, 100.0, 0.01, 100000.0, "EUR", "USD", "EUR")
    quote = Quote("EURUSD", datetime.now(timezone.utc), 1.1000, 1.1001, 10, False)

    saturday_5am_utc = datetime(2026, 12, 26, 5, 0, tzinfo=timezone.utc)  # Saturday
    ok, _, reason = risk.assess_signal(
        "EURUSD", "BUY", 1.1001, 1.0950, 1.1100, account, sym, quote,
        open_trades_count=0, daily_loss_percent=0.0,
        current_time_utc=saturday_5am_utc, enforce_session_filter=True,
    )
    assert ok is False
    assert "REJECTED_WEEKEND_MARKET_CLOSED" in reason


def test_position_sizer_fails_closed_on_zero_or_nonfinite_volume_limits():
    from backend.app.services.market_data.base import SymbolInfo
    from backend.app.services.risk.position_sizer import PositionSizer

    bad_zero = SymbolInfo("EURUSD", 5, 0.00001, 10, 0.00001, 1.0, 0.0, 100.0, 0.0, 100000.0, "EUR", "USD", "EUR")
    ok, lots, _ = PositionSizer.calculate_and_verify_lots(10000.0, 1.1000, 1.0950, bad_zero)
    assert ok is False and lots == 0.0

    bad_inf = SymbolInfo("EURUSD", 5, 0.00001, 10, 0.00001, 1.0, 0.01, float("inf"), 0.01, 100000.0, "EUR", "USD", "EUR")
    ok2, lots2, _ = PositionSizer.calculate_and_verify_lots(10000.0, 1.1000, 1.0950, bad_inf)
    assert ok2 is False and lots2 == 0.0


def test_demo_executor_mark_unknown_returns_success_when_immediate_reconcile_confirms_fill(review_db, monkeypatch):
    from backend.app.models.order import DemoOrder
    from backend.app.services.execution.demo_executor import DemoTradingExecutor

    session, _, _ = review_db
    order = DemoOrder(
        order_id="ord_rec_now", signal_id="sig_rec_now", idempotency_key="idem_rec_now",
        symbol="XAUUSD", order_type="BUY", volume=0.01, requested_price=2000.0,
        stop_loss=1990.0, take_profit=2020.0, status="PENDING",
    )
    session.add(order)
    session.commit()

    executor = DemoTradingExecutor(session, MagicMock())

    def _confirm_fill(rec):
        rec.status = "FILLED"
        rec.mt5_ticket = 424242

    monkeypatch.setattr(executor, "_reconcile_unknown_order", _confirm_fill)
    ok, returned, msg = executor._mark_unknown_outcome(order, "timeout")
    assert ok is False
    assert returned.status == "FILLED"
    assert "424242" in msg
    assert "confirmed FILLED" in msg
    assert "UNKNOWN" not in msg


def test_backtest_request_rejects_non_finite_floats_and_empty_symbol():
    from backend.app.api.v1.endpoints.backtest import RunBacktestRequest

    with pytest.raises(ValidationError):
        RunBacktestRequest(initial_balance=float("inf"))
    with pytest.raises(ValidationError):
        RunBacktestRequest(commission_per_lot=float("nan"))
    with pytest.raises(ValidationError):
        RunBacktestRequest(symbol="")


# ---------------------------------------------------------------------------
# 10. Dashboard UI contract (5.0% risk limit, XAUUSD, A11y, null balance guard)
# ---------------------------------------------------------------------------

def test_dashboard_html_and_null_balance_resilience():
    from backend.tests.unit.test_dashboard_stage2 import _run_dashboard

    html = Path("frontend/index.html").read_text(encoding="utf-8")
    assert 'name="description"' in html
    assert 'role="tablist"' in html
    assert '<option value="XAUUSD">XAUUSD</option>' in html
    assert 'id="cfg-daily-loss">5.0%<' in html
    assert 'minmax(min(100%, 450px), 1fr)' in html

    results = _run_dashboard(r"""
    const data = __statusData(false);
    data.mt5.balance = null;
    data.mt5.equity = undefined;
    data.risk_limits = {
      default_risk_per_trade_percent: 1.0,
      max_daily_loss_percent: 5.0,
      max_open_trades: 3,
      max_allowed_spread_points: 35,
    };
    __state.queue.push(__respond(200, data));
    await loadSystemStatus();
    results.balanceText = __el("val-account-balance").innerText;
    results.dailyLossText = __el("cfg-daily-loss").innerText;
    results.backendBadge = __el("badge-backend").innerText;
    """)
    assert results["balanceText"].startswith("$-")
    assert results["dailyLossText"] == "5.0%"
    assert "قطع ارتباط" not in results["backendBadge"]
