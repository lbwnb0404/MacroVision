"""SQLite 持久化缓存 — Phase 9: 数据缓存 + 预测结果缓存
启动时直接从 SQLite 读取(<10ms)，后台定时刷新
"""
import hashlib
import json
from datetime import datetime
from pathlib import Path

import pandas as pd
from loguru import logger

DB_DIR = Path(__file__).resolve().parent.parent.parent / "data"
DB_PATH = DB_DIR / "macrovision_cache.db"

# ── 建表 SQL ──
_CREATE_TABLES = """
CREATE TABLE IF NOT EXISTS data_cache (
    indicator_id TEXT PRIMARY KEY,
    data_json    TEXT,
    row_count    INTEGER DEFAULT 0,
    updated_at   TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);
CREATE TABLE IF NOT EXISTS forecast_cache (
    id           TEXT PRIMARY KEY,
    indicator_id TEXT NOT NULL,
    periods      INTEGER NOT NULL,
    params_hash  TEXT,
    result_json  TEXT,
    updated_at   TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);
CREATE INDEX IF NOT EXISTS idx_forecast_indicator ON forecast_cache(indicator_id);
"""

def _get_conn():
    """获取数据库连接（线程安全，每次创建新连接）"""
    import sqlite3
    conn = sqlite3.connect(str(DB_PATH))
    conn.execute("PRAGMA journal_mode=WAL")
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    """初始化数据库表结构（幂等）"""
    conn = _get_conn()
    try:
        conn.executescript(_CREATE_TABLES)
        conn.commit()
        logger.debug(f"SQLite 缓存就绪: {DB_PATH}")
    except Exception as exc:
        logger.error(f"初始化缓存数据库失败: {exc}")
    finally:
        conn.close()

# ── 数据缓存读写 ──

def read_data_cache(indicator_id: str) -> pd.DataFrame | None:
    """从 SQLite 读取指标缓存数据

    Returns:
        (date, value) DataFrame 或 None（缓存缺失）
    """
    conn = _get_conn()
    try:
        row = conn.execute(
            "SELECT data_json, updated_at FROM data_cache WHERE indicator_id = ?",
            (indicator_id,)
        ).fetchone()
        if row is None:
            return None
        df = pd.DataFrame(json.loads(row["data_json"])["data"],
                         columns=json.loads(row["data_json"])["columns"])
        df["date"] = pd.to_datetime(df["date"])
        logger.debug(f"缓存命中: {indicator_id} ({len(df)} 行)")
        return df
    except Exception as exc:
        logger.warning(f"读缓存失败 {indicator_id}: {exc}")
        return None
    finally:
        conn.close()

def write_data_cache(indicator_id: str, df: pd.DataFrame):
    """写入指标数据到 SQLite 缓存"""
    if df.empty:
        return
    conn = _get_conn()
    try:
        data_json = df.to_json(orient="split", date_format="iso")
        conn.execute(
            "INSERT OR REPLACE INTO data_cache (indicator_id, data_json, row_count, updated_at) VALUES (?, ?, ?, ?)",
            (indicator_id, data_json, len(df), datetime.now().isoformat())
        )
        conn.commit()
        logger.debug(f"缓存写入: {indicator_id} ({len(df)} 行)")
    except Exception as exc:
        logger.warning(f"写缓存失败 {indicator_id}: {exc}")
    finally:
        conn.close()

def delete_data_cache(indicator_id: str):
    """删除某个指标的缓存（用于强制刷新）"""
    conn = _get_conn()
    try:
        conn.execute("DELETE FROM data_cache WHERE indicator_id = ?", (indicator_id,))
        conn.commit()
    finally:
        conn.close()

def cache_age(indicator_id: str) -> int | None:
    """返回指标缓存距今秒数，无缓存返回 None"""
    conn = _get_conn()
    try:
        row = conn.execute(
            "SELECT updated_at FROM data_cache WHERE indicator_id = ?",
            (indicator_id,)
        ).fetchone()
        if row is None:
            return None
        updated = datetime.fromisoformat(row["updated_at"])
        return int((datetime.now() - updated).total_seconds())
    except Exception:
        return None
    finally:
        conn.close()

def all_cache_ages() -> dict[str, int]:
    """返回所有指标缓存距今秒数"""
    conn = _get_conn()
    try:
        rows = conn.execute("SELECT indicator_id, updated_at FROM data_cache").fetchall()
        now = datetime.now()
        return {r["indicator_id"]: int((now - datetime.fromisoformat(r["updated_at"])).total_seconds())
                for r in rows}
    except Exception:
        return {}
    finally:
        conn.close()

# ── 预测缓存读写 ──

def _forecast_cache_id(indicator_id: str, periods: int) -> str:
    """生成预测缓存的唯一 ID"""
    raw = f"{indicator_id}_{periods}"
    return hashlib.md5(raw.encode()).hexdigest()

def read_forecast_cache(indicator_id: str, periods: int) -> pd.DataFrame | None:
    """从 SQLite 读取预测缓存"""
    cache_id = _forecast_cache_id(indicator_id, periods)
    conn = _get_conn()
    try:
        row = conn.execute(
            "SELECT result_json FROM forecast_cache WHERE id = ?", (cache_id,)
        ).fetchone()
        if row is None:
            return None
        df = pd.DataFrame(json.loads(row["result_json"])["data"],
                         columns=json.loads(row["result_json"])["columns"])
        df["date"] = pd.to_datetime(df["date"])
        logger.debug(f"预测缓存命中: {indicator_id} periods={periods}")
        return df
    except Exception as exc:
        logger.warning(f"读预测缓存失败: {exc}")
        return None
    finally:
        conn.close()

def write_forecast_cache(indicator_id: str, periods: int, df: pd.DataFrame):
    """写入预测结果到 SQLite 缓存"""
    if df.empty:
        return
    cache_id = _forecast_cache_id(indicator_id, periods)
    conn = _get_conn()
    try:
        result_json = df.to_json(orient="split", date_format="iso")
        conn.execute(
            "INSERT OR REPLACE INTO forecast_cache (id, indicator_id, periods, result_json, updated_at) VALUES (?, ?, ?, ?, ?)",
            (cache_id, indicator_id, periods, result_json, datetime.now().isoformat())
        )
        conn.commit()
    except Exception as exc:
        logger.warning(f"写预测缓存失败: {exc}")
    finally:
        conn.close()

def clear_forecast_cache(indicator_id: str | None = None):
    """清除预测缓存（指定指标或全部）"""
    conn = _get_conn()
    try:
        if indicator_id:
            conn.execute("DELETE FROM forecast_cache WHERE indicator_id = ?", (indicator_id,))
        else:
            conn.execute("DELETE FROM forecast_cache")
        conn.commit()
        logger.info(f"预测缓存已清除{' (' + indicator_id + ')' if indicator_id else '（全部）'}")
    finally:
        conn.close()
