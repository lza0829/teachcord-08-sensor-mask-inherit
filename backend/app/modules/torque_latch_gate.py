"""力矩闩 gate：传感册力矩曲线快照触闩记账（唯一权威轴）。

对错线：
- 闩落后点动必须失败，错码「力矩闩未拒」；
- 抬步须持有效闩证（臂号、力矩世代、证号三者可核），无证抬步即错；
- 权威轴只选一：本模块选传感册曲线快照触闩；关节态拒位旁注轴封死，双轴并行即错；
- 挂模块页序：传感册 → 关节态 → 教索核，三页齐才挂。

运行期对底座表（关节态/传感册/录点链）只读旁听，不写。
"""
from __future__ import annotations

import json
import time
from typing import Any

from app.db import 预置目录

# 权威轴二选一：传感册力矩曲线快照触闩记账。
权威轴 = "传感册快照"
_挂页序 = ["传感册", "关节态", "教索核"]
_默认阈值 = 10.0

DDL = """
CREATE TABLE IF NOT EXISTS 闩配置 (
  键 TEXT PRIMARY KEY,
  值 TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS 闩态账 (
  臂号 TEXT PRIMARY KEY,
  闩态 TEXT NOT NULL,
  力矩世代 INTEGER NOT NULL,
  证号 TEXT,
  更新时 REAL NOT NULL
);
CREATE TABLE IF NOT EXISTS 闩证账 (
  证号 TEXT PRIMARY KEY,
  臂号 TEXT NOT NULL,
  力矩世代 INTEGER NOT NULL,
  快照号 TEXT,
  态 TEXT NOT NULL,
  时 REAL NOT NULL,
  UNIQUE(快照号)
);
CREATE TABLE IF NOT EXISTS 力矩快照 (
  快照号 TEXT PRIMARY KEY,
  传感号 TEXT NOT NULL,
  臂号 TEXT NOT NULL,
  通道名 TEXT NOT NULL,
  冻录入口 TEXT NOT NULL,
  峰值 REAL NOT NULL,
  阈值 REAL NOT NULL,
  力矩世代 INTEGER NOT NULL,
  超限 INTEGER NOT NULL,
  时 REAL NOT NULL
);
CREATE TABLE IF NOT EXISTS 点动账 (
  步号 TEXT PRIMARY KEY,
  臂号 TEXT NOT NULL,
  证号 TEXT,
  态 TEXT NOT NULL,
  拒因 TEXT,
  时 REAL NOT NULL
);
CREATE TABLE IF NOT EXISTS 点动阈表 (
  臂号 TEXT PRIMARY KEY,
  阈值 REAL NOT NULL
);
CREATE TABLE IF NOT EXISTS 旁注账 (
  注号 TEXT PRIMARY KEY,
  臂号 TEXT NOT NULL,
  拒位摘要 TEXT NOT NULL,
  持闩 INTEGER NOT NULL,
  时 REAL NOT NULL
);
"""


def 初始化(c) -> None:
    c.executescript(DDL)
    c.execute(
        "INSERT OR IGNORE INTO 闩配置(键,值) VALUES(?,?)",
        ("权威轴", 权威轴),
    )
    c.execute(
        "INSERT OR IGNORE INTO 闩配置(键,值) VALUES(?,?)",
        ("挂载", "0"),
    )
    c.commit()


def _now() -> float:
    return time.time()


def _已挂(c) -> bool:
    row = c.execute("SELECT 值 FROM 闩配置 WHERE 键='挂载'").fetchone()
    return bool(row and row["值"] == "1")


def _门禁(c) -> dict | None:
    if not _已挂(c):
        return {"ok": False, "错码": "力矩闩未挂"}
    return None


def _臂行(c, 臂号: str):
    return c.execute("SELECT * FROM 闩态账 WHERE 臂号=?", (臂号,)).fetchone()


def _记点动(c, 臂号: str, 证号: str | None, 态: str, 拒因: str | None) -> str:
    步号 = f"步-{int(_now() * 1000)}-{c.execute('SELECT COUNT(*) AS n FROM 点动账').fetchone()['n']}"
    c.execute(
        "INSERT INTO 点动账(步号,臂号,证号,态,拒因,时) VALUES(?,?,?,?,?,?)",
        (步号, 臂号, 证号, 态, 拒因, _now()),
    )
    return 步号


# ---------- 挂载与种子 ----------

def 挂模块(c, 页序: list[str]) -> dict:
    if list(页序) != _挂页序:
        return {"ok": False, "错码": "页序未齐", "要": list(_挂页序), "给": list(页序)}
    c.execute("UPDATE 闩配置 SET 值='1' WHERE 键='挂载'")
    c.commit()
    return {"ok": True, "挂载": True, "页序": list(_挂页序), "权威轴": 权威轴}


def _预置臂号() -> list[str]:
    f = 预置目录 / "预置臂.json"
    try:
        data = json.loads(f.read_text(encoding="utf-8"))
        return [str(x["臂号"]) for x in data]
    except (OSError, KeyError, json.JSONDecodeError):
        return ["臂甲", "臂乙"]


def 种子(c) -> dict:
    """种子（仅初始化期调用）：臂甲超限闩落，臂乙空闲。幂等：已种过则跳过。"""
    if c.execute("SELECT COUNT(*) AS n FROM 闩态账").fetchone()["n"] > 0:
        甲 = _臂行(c, "臂甲")
        return {"ok": True, "幂等": True, "臂甲闩态": 甲["闩态"] if 甲 else "松", "权威轴": 权威轴}
    for 臂号 in _预置臂号():
        c.execute(
            "INSERT OR IGNORE INTO 闩态账(臂号,闩态,力矩世代,证号,更新时) VALUES(?,?,?,?,?)",
            (臂号, "松", 0, None, _now()),
        )
        c.execute(
            "INSERT OR IGNORE INTO 点动阈表(臂号,阈值) VALUES(?,?)",
            (臂号, _默认阈值),
        )
    # 传感册旁听：仅种子期补一枚辅臂传感行，运行期不写底座表。
    if not c.execute("SELECT 1 FROM 传感册 WHERE 传感号='感乙'").fetchone():
        c.execute(
            "INSERT INTO 传感册(传感号,臂号,读数摘要,时) VALUES(?,?,?,?)",
            ("感乙", "臂乙", "0", _now()),
        )
    c.commit()
    # 臂甲曲线越过阈值 → 快照 → 触闩记账，落成首枚闩证。
    snap = 记曲线快照(c, "感甲", "力矩通道甲", 12.5, _默认阈值, "冻录甲", _旁路=True)
    hit = 触闩记账(c, snap["快照号"], _旁路=True)
    c.commit()
    return {"ok": True, "臂甲闩态": "落", "闩证号": hit.get("证号"), "权威轴": 权威轴}


# ---------- 权威轴：传感册曲线快照 → 触闩 ----------

def 记曲线快照(c, 传感号: str, 通道名: str, 峰值: float, 阈值: float,
               冻录入口: str, _旁路: bool = False) -> dict:
    if not _旁路:
        拦 = _门禁(c)
        if 拦:
            return 拦
    感 = c.execute("SELECT * FROM 传感册 WHERE 传感号=?", (传感号,)).fetchone()
    if not 感:
        return {"ok": False, "错码": "传感册无此号"}
    臂号 = 感["臂号"]
    臂 = _臂行(c, 臂号)
    世代 = 臂["力矩世代"] if 臂 else 0
    快照号 = f"快照-{传感号}-{int(_now() * 1000)}"
    超限 = 1 if 峰值 > 阈值 else 0
    # 示波器通道名与冻录入口拆列存，不搅在一起。
    c.execute(
        "INSERT INTO 力矩快照(快照号,传感号,臂号,通道名,冻录入口,峰值,阈值,力矩世代,超限,时)"
        " VALUES(?,?,?,?,?,?,?,?,?,?)",
        (快照号, 传感号, 臂号, 通道名, 冻录入口, 峰值, 阈值, 世代, 超限, _now()),
    )
    c.commit()
    return {"ok": True, "快照号": 快照号, "臂号": 臂号, "力矩世代": 世代, "超限": bool(超限)}


def 触闩记账(c, 快照号: str, _旁路: bool = False) -> dict:
    if not _旁路:
        拦 = _门禁(c)
        if 拦:
            return 拦
    snap = c.execute("SELECT * FROM 力矩快照 WHERE 快照号=?", (快照号,)).fetchone()
    if not snap:
        return {"ok": False, "错码": "快照号不存在"}
    if not snap["超限"]:
        return {"ok": False, "错码": "快照未超限"}
    旧证 = c.execute("SELECT * FROM 闩证账 WHERE 快照号=?", (快照号,)).fetchone()
    if 旧证:
        return {"ok": True, "证号": 旧证["证号"], "幂等": True}
    臂 = _臂行(c, snap["臂号"])
    if not 臂:
        return {"ok": False, "错码": "臂未在册"}
    新世代 = 臂["力矩世代"] + 1
    证号 = f"闩证-{snap['臂号']}-{新世代}-{int(_now())}"
    c.execute(
        "INSERT INTO 闩证账(证号,臂号,力矩世代,快照号,态,时) VALUES(?,?,?,?,?,?)",
        (证号, snap["臂号"], 新世代, 快照号, "活", _now()),
    )
    c.execute(
        "UPDATE 闩态账 SET 闩态='落',力矩世代=?,证号=?,更新时=? WHERE 臂号=?",
        (新世代, 证号, _now(), snap["臂号"]),
    )
    c.commit()
    return {"ok": True, "证号": 证号, "臂号": snap["臂号"], "力矩世代": 新世代, "闩态": "落"}


# ---------- 被封死的另一轴：关节态拒位旁注 ----------

def 关节态旁注(c, 臂号: str, 拒位摘要: str) -> dict:
    """旁注轴不许持闩：只留观察账，持闩恒为 0，且直接报双轴并行错。"""
    拦 = _门禁(c)
    if 拦:
        return 拦
    注号 = f"注-{int(_now() * 1000)}"
    c.execute(
        "INSERT INTO 旁注账(注号,臂号,拒位摘要,持闩,时) VALUES(?,?,?,?,?)",
        (注号, 臂号, 拒位摘要, 0, _now()),
    )
    c.commit()
    return {"ok": False, "错码": "双轴并行即错", "注号": 注号, "权威轴": 权威轴}


# ---------- 点动 ----------

def 点动(c, 臂号: str, 证号: str | None = None) -> dict:
    """抬一步。闩落同刻闭死（红）；松闩须持与臂、世代相符的活闩证。"""
    拦 = _门禁(c)
    if 拦:
        return 拦
    # IMMEDIATE 让双线程对撞时写锁串行，闩侧两路都只能红。
    c.execute("BEGIN IMMEDIATE")
    try:
        臂 = _臂行(c, 臂号)
        if not 臂:
            拒因 = "力矩闩未拒"
            步号 = _记点动(c, 臂号, 证号, "红", 拒因)
            c.commit()
            return {"ok": False, "错码": 拒因, "步号": 步号}
        if 臂["闩态"] == "落":
            # 闩落后点动必须失败，持证也不放。
            步号 = _记点动(c, 臂号, 证号, "红", "力矩闩未拒")
            c.commit()
            return {"ok": False, "错码": "力矩闩未拒", "步号": 步号, "闩态": "落"}
        # 松闩：核闩证（臂号、力矩世代、证号）。
        拒因 = _核证拒因(c, 臂号, 臂["力矩世代"], 证号)
        if 拒因:
            步号 = _记点动(c, 臂号, 证号, "红", 拒因)
            c.commit()
            return {"ok": False, "错码": 拒因, "步号": 步号}
        步号 = _记点动(c, 臂号, 证号, "绿", None)
        c.commit()
        return {"ok": True, "步号": 步号, "态": "绿", "证号": 证号}
    except Exception:
        c.rollback()
        raise


def _核证拒因(c, 臂号: str, 世代: int, 证号: str | None) -> str | None:
    if not 证号:
        return "无证抬步"
    证 = c.execute("SELECT * FROM 闩证账 WHERE 证号=?", (证号,)).fetchone()
    if not 证:
        return "无证抬步"
    if 证["态"] == "半":
        return "半写闩证"
    if 证["态"] == "撕":
        return "闩证已撕"
    if 证["臂号"] != 臂号:
        return "闩票串臂"
    if 证["力矩世代"] != 世代:
        return "世代不符"
    if 证["态"] != "活":
        return "无证抬步"
    return None


def 核闩证(c, 证号: str) -> dict:
    """核证三要素：臂号、力矩世代、证号。"""
    拦 = _门禁(c)
    if 拦:
        return 拦
    证 = c.execute("SELECT * FROM 闩证账 WHERE 证号=?", (证号,)).fetchone()
    if not 证:
        return {"ok": False, "错码": "无证", "证号": 证号}
    有效 = 证["态"] == "活"
    return {
        "ok": True,
        "证号": 证["证号"],
        "臂号": 证["臂号"],
        "力矩世代": 证["力矩世代"],
        "快照号": 证["快照号"],
        "态": 证["态"],
        "有效": 有效,
    }


# ---------- 复位复测、半写与回空 ----------

def 复位复测(c, 臂号: str) -> dict:
    拦 = _门禁(c)
    if 拦:
        return 拦
    臂 = _臂行(c, 臂号)
    if not 臂:
        return {"ok": False, "错码": "臂未在册"}
    新世代 = 臂["力矩世代"] + 1
    证号 = f"闩证-{臂号}-{新世代}-{int(_now())}"
    # 旧活证撕毁，防止再点。
    c.execute(
        "UPDATE 闩证账 SET 态='撕' WHERE 臂号=? AND 态='活'",
        (臂号,),
    )
    c.execute(
        "INSERT INTO 闩证账(证号,臂号,力矩世代,快照号,态,时) VALUES(?,?,?,?,?,?)",
        (证号, 臂号, 新世代, None, "活", _now()),
    )
    c.execute(
        "UPDATE 闩态账 SET 闩态='松',力矩世代=?,证号=?,更新时=? WHERE 臂号=?",
        (新世代, 证号, _now(), 臂号),
    )
    c.commit()
    return {"ok": True, "臂号": 臂号, "闩态": "松", "力矩世代": 新世代, "证号": 证号}


def 半写闩证(c, 臂号: str) -> dict:
    """模拟闩证半写：落一行态=半的残票，它绝不能冒充可点凭证。"""
    拦 = _门禁(c)
    if 拦:
        return 拦
    臂 = _臂行(c, 臂号)
    if not 臂:
        return {"ok": False, "错码": "臂未在册"}
    证号 = f"闩证-{臂号}-半-{int(_now() * 1000)}"
    c.execute(
        "INSERT INTO 闩证账(证号,臂号,力矩世代,快照号,态,时) VALUES(?,?,?,?,?,?)",
        (证号, 臂号, 臂["力矩世代"], None, "半", _now()),
    )
    c.commit()
    return {"ok": True, "证号": 证号, "态": "半", "可点": False}


def 砍半回空(c) -> dict:
    """半写残票清回空；闩态不动，绝不借收口偷偷抬闩。"""
    拦 = _门禁(c)
    if 拦:
        return 拦
    n = c.execute("SELECT COUNT(*) AS n FROM 闩证账 WHERE 态='半'").fetchone()["n"]
    c.execute("DELETE FROM 闩证账 WHERE 态='半'")
    c.commit()
    return {"ok": True, "清回空": n}


# ---------- 核列、导出、列表 ----------

def 闩核列(c) -> dict:
    """教索核闩列：臂号、闩证有无、闩态、力矩世代（证号与臂号同屏）。"""
    拦 = _门禁(c)
    if 拦:
        return 拦
    rows = c.execute("SELECT * FROM 闩态账 ORDER BY 臂号").fetchall()
    列 = []
    for r in rows:
        活证 = c.execute(
            "SELECT 证号 FROM 闩证账 WHERE 臂号=? AND 态='活' ORDER BY 时 DESC LIMIT 1",
            (r["臂号"],),
        ).fetchone()
        列.append({
            "臂号": r["臂号"],
            "闩态": r["闩态"],
            "力矩世代": r["力矩世代"],
            "闩证有无": "有" if 活证 else "无",
            "证号": 活证["证号"] if 活证 else None,
        })
    return {"ok": True, "权威轴": 权威轴, "列": 列}


def 快照导出(c) -> dict:
    """曲线快照号可导出，并与闩证号同屏对拍。"""
    拦 = _门禁(c)
    if 拦:
        return 拦
    rows = c.execute(
        """
        SELECT s.快照号, s.臂号, s.力矩世代, s.通道名, s.冻录入口, s.超限,
               t.证号
        FROM 力矩快照 s
        LEFT JOIN 闩证账 t ON t.快照号 = s.快照号
        ORDER BY s.时 DESC
        """
    ).fetchall()
    return {"ok": True, "行": [dict(r) for r in rows]}


def 态概况(c) -> dict:
    rows = c.execute("SELECT * FROM 闩态账 ORDER BY 臂号").fetchall()
    return {
        "挂载": _已挂(c),
        "权威轴": 权威轴,
        "臂": [dict(r) for r in rows],
    }


def 列表(c, 名: str) -> list[dict[str, Any]]:
    允许 = {"闩态账", "闩证账", "力矩快照", "点动账", "点动阈表", "旁注账", "闩配置"}
    if 名 not in 允许:
        raise ValueError(f"未知表:{名}")
    return [dict(r) for r in c.execute(f"SELECT * FROM {名}").fetchall()]
