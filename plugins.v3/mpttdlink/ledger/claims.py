# -*- coding: utf-8 -*-
"""统一任务认领账本服务（ClaimLedger）。

核心不变量：
1. 任何免费/付费提交在派单前必须先经 try_claim 获取 claim_id（PG + SQLite 原子 CAS 互斥）；
2. 最初来源（engine/channel/version_snapshot_json）终身锁定，不随 LOCAL → CD2_115 → SHARE_STRM 篡改；
3. 手动删种（ACTIVE_DELETED）与 115 整理拒收写入 7 天指纹冷却，不计为系统失败；
4. VERIFY_WARN 保持 active_lock_key 锁定，防止重复下载与重复扣积分。
"""
from __future__ import annotations

import json
import time
import uuid
from typing import Any, Dict, List, Optional, Tuple

from ..db.schema import ensure_schema
from ..db.session import DatabaseAdapter, is_integrity_error

ACTIVE_STATES = frozenset({"CLAIMED", "SUBMITTED", "ORGANIZED", "FAILED_RETRYING", "VERIFY_WARN"})
TERMINAL_STATES = frozenset({"VERIFIED_IN_EMBY", "WASHING", "COMPLETED", "RELEASED", "FAILED", "TIMED_OUT", "ACTIVE_DELETED"})
VALID_STORAGE_STAGES = frozenset({"NONE", "LOCAL", "CD2_115", "SHARE_STRM", "STRM_CONFLICT"})


def make_claim_key(media_type: str, tmdb_id: int, season: int = 0, episode: int = 0) -> str:
    kind = "movie" if str(media_type or "").lower() in ("movie", "电影") else "tv"
    s = 0 if kind == "movie" else int(season or 1)
    e = 0 if kind == "movie" else int(episode or 0)
    return f"{kind}:{int(tmdb_id)}:{s}:{e}"


def _dumps(obj: Any) -> str:
    return json.dumps(obj if obj is not None else {}, ensure_ascii=False, separators=(",", ":"))


def _loads(raw: Any, default: Any = None) -> Any:
    if isinstance(raw, (dict, list)):
        return raw
    if not raw:
        return {} if default is None else default
    try:
        return json.loads(raw)
    except Exception:
        return {} if default is None else default


class ClaimLedger:
    """基于 mpttd_v2_claims 与 mpttd_v2_claim_events 的原子认领与全链路状态机服务。"""

    def __init__(self, db: DatabaseAdapter, *, auto_init: bool = True) -> None:
        self._db = db
        if auto_init:
            ensure_schema(db)

    def _append_event(self, tx, claim_id: str, sid: Optional[int], stage: str,
                      from_state: str, to_state: str, actor: str, message: str,
                      detail: Optional[Dict[str, Any]] = None, now: Optional[float] = None) -> None:
        tx.execute(
            """
            INSERT INTO mpttd_v2_claim_events
                (event_id, claim_id, sid, stage, from_state, to_state, actor, message, detail_json, created_at)
            VALUES
                (:eid, :cid, :sid, :stage, :fs, :ts_state, :actor, :msg, :detail, :now)
            """,
            {
                "eid": str(uuid.uuid4()),
                "cid": claim_id,
                "sid": sid,
                "stage": stage,
                "fs": from_state,
                "ts_state": to_state,
                "actor": actor,
                "msg": message[:500],
                "detail": _dumps(detail or {}),
                "now": now if now is not None else time.time(),
            },
        )

    def is_fingerprint_cooled_down(self, claim_key: str, resource_fingerprint: str,
                                   now: Optional[float] = None) -> Tuple[bool, Optional[float]]:
        """检查指定资源指纹是否处于手动删种/拒收 7 天冷却期内。"""
        if not resource_fingerprint:
            return False, None
        ts = now if now is not None else time.time()
        with self._db.transaction() as tx:
            row = tx.fetchone(
                """
                SELECT cooldown_until FROM mpttd_v2_claims
                WHERE claim_key = :ck AND resource_fingerprint = :fp
                  AND cooldown_until IS NOT NULL AND cooldown_until > :now
                ORDER BY cooldown_until DESC LIMIT 1
                """,
                {"ck": claim_key, "fp": resource_fingerprint, "now": ts},
            )
        if row:
            return True, float(row["cooldown_until"])
        return False, None

    def try_claim(
        self,
        *,
        media_type: str,
        tmdb_id: int,
        season: int = 0,
        episode: int = 0,
        sid: Optional[int] = None,
        purpose: str = "gapfill",
        engine: str = "ttd_115",
        channel: str = "ttd",
        owner: str = "auto_gapfill",
        resource_fingerprint: str = "",
        version_snapshot: Optional[Dict[str, Any]] = None,
        decision_reason: str = "",
        points_reserved: int = 0,
        baseline: Optional[Dict[str, Any]] = None,
        ttl_seconds: int = 7200,
        allow_cooled_down: bool = False,
        now: Optional[float] = None,
    ) -> Tuple[bool, Dict[str, Any]]:
        """原子 CAS 认领单集/电影；成功返回 (True, claim_info)，冲突返回 (False, conflict_info)。"""
        ts = now if now is not None else time.time()
        kind = "movie" if str(media_type or "").lower() in ("movie", "电影") else "tv"
        s_val = 0 if kind == "movie" else int(season or 1)
        e_val = 0 if kind == "movie" else int(episode or 0)
        ck = make_claim_key(kind, tmdb_id, s_val, e_val)

        if not allow_cooled_down and resource_fingerprint:
            cooled, until = self.is_fingerprint_cooled_down(ck, resource_fingerprint, now=ts)
            if cooled:
                return False, {
                    "reason": "fingerprint_cooldown",
                    "claim_key": ck,
                    "resource_fingerprint": resource_fingerprint,
                    "cooldown_until": until,
                }

        claim_id = str(uuid.uuid4())
        expire_at = ts + max(60, int(ttl_seconds))
        inserted = False
        try:
            with self._db.transaction() as tx:
                res = tx.execute(
                    """
                    INSERT INTO mpttd_v2_claims (
                        claim_id, claim_key, active_lock_key, sid, media_type, tmdb_id,
                        season, episode, purpose, state, storage_stage, engine, channel,
                        owner, resource_fingerprint, version_snapshot_json, decision_reason,
                        points_reserved, points_actual, retry_count, max_retries,
                        baseline_json, verified_media_json, expire_at, heartbeat_at,
                        created_at, updated_at
                    ) VALUES (
                        :cid, :ck, :ck, :sid, :mtype, :tid,
                        :season, :ep, :purpose, 'CLAIMED', 'NONE', :engine, :channel,
                        :owner, :fp, :snap, :reason,
                        :pts, 0, 0, 3,
                        :base, '{}', :exp, :now,
                        :now, :now
                    )
                    ON CONFLICT (active_lock_key) DO NOTHING
                    """,
                    {
                        "cid": claim_id, "ck": ck, "sid": sid, "mtype": kind, "tid": int(tmdb_id),
                        "season": s_val, "ep": e_val, "purpose": purpose, "engine": engine,
                        "channel": channel, "owner": owner, "fp": resource_fingerprint,
                        "snap": _dumps(version_snapshot or {}), "reason": str(decision_reason or "")[:256],
                        "pts": max(0, int(points_reserved or 0)), "base": _dumps(baseline or {}),
                        "exp": expire_at, "now": ts,
                    },
                )
                rc = getattr(res, "rowcount", 1)
                if rc == 0:
                    inserted = False
                else:
                    inserted = True
                    self._append_event(
                        tx, claim_id, sid, "claim", "", "CLAIMED", owner,
                        decision_reason or f"原子认领成功（{engine}/{channel}）",
                        {"claim_key": ck, "points_reserved": points_reserved}, now=ts,
                    )
        except Exception as exc:
            if is_integrity_error(exc):
                inserted = False
            else:
                raise

        if not inserted:
            existing = self.get_active_by_key(ck)
            return False, {
                "reason": "already_claimed",
                "claim_key": ck,
                "existing_claim_id": (existing or {}).get("claim_id"),
                "existing_state": (existing or {}).get("state"),
                "existing_owner": (existing or {}).get("owner"),
            }

        return True, {
            "claim_id": claim_id,
            "claim_key": ck,
            "state": "CLAIMED",
            "storage_stage": "NONE",
            "expire_at": expire_at,
        }

    def confirm_submitted(self, claim_id: str, *, actor: str = "gateway",
                          points_actual: Optional[int] = None,
                          message: str = "已提交至执行器",
                          detail: Optional[Dict[str, Any]] = None,
                          ttl_seconds: Optional[int] = None,
                          now: Optional[float] = None) -> bool:
        ts = now if now is not None else time.time()
        with self._db.transaction() as tx:
            row = tx.fetchone("SELECT sid, state, points_reserved, expire_at FROM mpttd_v2_claims WHERE claim_id = :cid", {"cid": claim_id})
            if not row:
                return False
            pts = int(points_actual) if points_actual is not None else int(row["points_reserved"] or 0)
            exp = (ts + int(ttl_seconds)) if ttl_seconds is not None else row["expire_at"]
            tx.execute(
                """
                UPDATE mpttd_v2_claims
                SET state = 'SUBMITTED', points_actual = :pts, submitted_at = :now,
                    expire_at = :exp, heartbeat_at = :now, updated_at = :now
                WHERE claim_id = :cid
                """,
                {"pts": max(0, pts), "now": ts, "exp": exp, "cid": claim_id},
            )
            self._append_event(tx, claim_id, row["sid"], "submit", row["state"], "SUBMITTED", actor, message, detail, now=ts)
            return True

    def mark_organized(self, claim_id: str, *, storage_stage: str = "CD2_115",
                       actor: str = "organizer", message: str = "物理整理落盘，待 Emby 验真",
                       detail: Optional[Dict[str, Any]] = None, now: Optional[float] = None) -> bool:
        stage = storage_stage if storage_stage in VALID_STORAGE_STAGES else "CD2_115"
        ts = now if now is not None else time.time()
        with self._db.transaction() as tx:
            row = tx.fetchone("SELECT sid, state FROM mpttd_v2_claims WHERE claim_id = :cid", {"cid": claim_id})
            if not row:
                return False
            tx.execute(
                """
                UPDATE mpttd_v2_claims
                SET state = 'ORGANIZED', storage_stage = :stg, storage_updated_at = :now,
                    organized_at = :now, heartbeat_at = :now, updated_at = :now
                WHERE claim_id = :cid
                """,
                {"stg": stage, "now": ts, "cid": claim_id},
            )
            self._append_event(tx, claim_id, row["sid"], "organize", row["state"], "ORGANIZED", actor, message, detail, now=ts)
            return True

    def mark_verify_warn(self, claim_id: str, *, actor: str = "verifier",
                         message: str = "整理超 60 分钟 Emby 仍未扫入（文件在场，已锁集防重下）",
                         detail: Optional[Dict[str, Any]] = None, now: Optional[float] = None) -> bool:
        """进入 VERIFY_WARN：保持 active_lock_key 锁住不释放，防止重复下载与扣分。"""
        ts = now if now is not None else time.time()
        with self._db.transaction() as tx:
            row = tx.fetchone("SELECT sid, state FROM mpttd_v2_claims WHERE claim_id = :cid", {"cid": claim_id})
            if not row:
                return False
            tx.execute(
                """
                UPDATE mpttd_v2_claims
                SET state = 'VERIFY_WARN', heartbeat_at = :now, updated_at = :now
                WHERE claim_id = :cid
                """,
                {"now": ts, "cid": claim_id},
            )
            self._append_event(tx, claim_id, row["sid"], "verify_warn", row["state"], "VERIFY_WARN", actor, message, detail, now=ts)
            return True

    def mark_verified(self, claim_id: str, *, verified_media: Optional[Dict[str, Any]] = None,
                      storage_stage: str = "LOCAL", enter_washing: bool = True,
                      actor: str = "verifier", message: str = "Emby 实查验真可播",
                      now: Optional[float] = None) -> bool:
        """Emby 验真可播：推进终态并释放 active_lock_key（后续允许免费洗版认领）。"""
        stage = storage_stage if storage_stage in VALID_STORAGE_STAGES else "LOCAL"
        to_state = "WASHING" if enter_washing else "VERIFIED_IN_EMBY"
        ts = now if now is not None else time.time()
        with self._db.transaction() as tx:
            row = tx.fetchone("SELECT sid, state FROM mpttd_v2_claims WHERE claim_id = :cid", {"cid": claim_id})
            if not row:
                return False
            tx.execute(
                """
                UPDATE mpttd_v2_claims
                SET state = :st, active_lock_key = NULL, storage_stage = :stg,
                    storage_updated_at = :now, verified_at = :now,
                    verified_media_json = :vjson, heartbeat_at = :now, updated_at = :now
                WHERE claim_id = :cid
                """,
                {"st": to_state, "stg": stage, "now": ts, "vjson": _dumps(verified_media or {}), "cid": claim_id},
            )
            self._append_event(tx, claim_id, row["sid"], "verify", row["state"], to_state, actor, message,
                               {"storage_stage": stage, "media": verified_media or {}}, now=ts)
            return True

    def advance_storage_stage(self, claim_id: str, new_stage: str, *, path: str = "",
                              actor: str = "storage_watcher", message: str = "",
                              now: Optional[float] = None) -> bool:
        """静默推进 5 段介质演进（LOCAL → CD2_115 → SHARE_STRM / STRM_CONFLICT），严禁篡改最初来源。"""
        if new_stage not in VALID_STORAGE_STAGES:
            return False
        ts = now if now is not None else time.time()
        with self._db.transaction() as tx:
            row = tx.fetchone("SELECT sid, state, storage_stage, verified_media_json FROM mpttd_v2_claims WHERE claim_id = :cid", {"cid": claim_id})
            if not row or row["storage_stage"] == new_stage:
                return False
            vmedia = _loads(row["verified_media_json"], {})
            if path:
                vmedia["path"] = path
            tx.execute(
                """
                UPDATE mpttd_v2_claims
                SET storage_stage = :stg, storage_updated_at = :now,
                    verified_media_json = :vjson, updated_at = :now
                WHERE claim_id = :cid
                """,
                {"stg": new_stage, "now": ts, "vjson": _dumps(vmedia), "cid": claim_id},
            )
            desc = message or f"存储介质演进：{row['storage_stage']} → {new_stage}"
            self._append_event(tx, claim_id, row["sid"], "storage_stage", row["storage_stage"], new_stage,
                               actor, desc, {"path": path}, now=ts)
            return True

    def release_claim(self, claim_id: str, *, final_state: str = "RELEASED",
                      actor: str = "gateway", reason: str = "",
                      cooldown_days: float = 0.0, now: Optional[float] = None) -> bool:
        """释放认领锁（active_lock_key=NULL），可选写入手动删种/拒收指纹冷却。"""
        st = final_state if final_state in TERMINAL_STATES else "RELEASED"
        ts = now if now is not None else time.time()
        cool_until = (ts + float(cooldown_days) * 86400.0) if cooldown_days and cooldown_days > 0 else None
        with self._db.transaction() as tx:
            row = tx.fetchone("SELECT sid, state FROM mpttd_v2_claims WHERE claim_id = :cid", {"cid": claim_id})
            if not row:
                return False
            tx.execute(
                """
                UPDATE mpttd_v2_claims
                SET state = :st, active_lock_key = NULL,
                    cooldown_until = COALESCE(:cool, cooldown_until),
                    heartbeat_at = :now, updated_at = :now
                WHERE claim_id = :cid
                """,
                {"st": st, "cool": cool_until, "now": ts, "cid": claim_id},
            )
            self._append_event(tx, claim_id, row["sid"], "release", row["state"], st, actor,
                               reason or f"释放认领（{st}）", {"cooldown_days": cooldown_days}, now=ts)
            return True

    def sweep_timeouts(self, now: Optional[float] = None) -> List[str]:
        """扫描超时未履约的 CLAIMED / SUBMITTED 认领并自动释放（不释放 VERIFY_WARN）。"""
        ts = now if now is not None else time.time()
        released: List[str] = []
        with self._db.transaction() as tx:
            rows = tx.fetchall(
                """
                SELECT claim_id, sid, state FROM mpttd_v2_claims
                WHERE active_lock_key IS NOT NULL
                  AND state IN ('CLAIMED', 'SUBMITTED')
                  AND expire_at IS NOT NULL AND expire_at <= :now
                """,
                {"now": ts},
            )
            for row in rows:
                cid = row["claim_id"]
                tx.execute(
                    """
                    UPDATE mpttd_v2_claims
                    SET state = 'TIMED_OUT', active_lock_key = NULL,
                        heartbeat_at = :now, updated_at = :now
                    WHERE claim_id = :cid
                    """,
                    {"now": ts, "cid": cid},
                )
                self._append_event(tx, cid, row["sid"], "timeout", row["state"], "TIMED_OUT",
                                   "timeout_sweeper", "任务超时未完成，自动释放认领锁", {}, now=ts)
                released.append(cid)
        return released

    def get_claim(self, claim_id: str) -> Optional[Dict[str, Any]]:
        with self._db.transaction() as tx:
            row = tx.fetchone("SELECT * FROM mpttd_v2_claims WHERE claim_id = :cid", {"cid": claim_id})
        return self._hydrate(row) if row else None

    def get_active_by_key(self, claim_key: str) -> Optional[Dict[str, Any]]:
        with self._db.transaction() as tx:
            row = tx.fetchone("SELECT * FROM mpttd_v2_claims WHERE active_lock_key = :ck", {"ck": claim_key})
        return self._hydrate(row) if row else None

    def list_active_claims(self, sid: Optional[int] = None) -> List[Dict[str, Any]]:
        with self._db.transaction() as tx:
            if sid is not None:
                rows = tx.fetchall(
                    "SELECT * FROM mpttd_v2_claims WHERE active_lock_key IS NOT NULL AND sid = :sid ORDER BY created_at DESC",
                    {"sid": int(sid)},
                )
            else:
                rows = tx.fetchall("SELECT * FROM mpttd_v2_claims WHERE active_lock_key IS NOT NULL ORDER BY created_at DESC")
        return [self._hydrate(r) for r in rows]

    def get_claim_timeline(self, claim_id: str) -> List[Dict[str, Any]]:
        with self._db.transaction() as tx:
            rows = tx.fetchall(
                "SELECT * FROM mpttd_v2_claim_events WHERE claim_id = :cid ORDER BY created_at ASC",
                {"cid": claim_id},
            )
        out = []
        for r in rows:
            item = dict(r)
            item["detail"] = _loads(item.pop("detail_json", "{}"), {})
            out.append(item)
        return out

    @staticmethod
    def _hydrate(row: Dict[str, Any]) -> Dict[str, Any]:
        item = dict(row)
        item["version_snapshot"] = _loads(item.pop("version_snapshot_json", "{}"), {})
        item["baseline"] = _loads(item.pop("baseline_json", "{}"), {})
        item["verified_media"] = _loads(item.pop("verified_media_json", "{}"), {})
        return item
