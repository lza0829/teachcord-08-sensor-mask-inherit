#!/usr/bin/env python3
"""现场点验脚本：力矩闩双入口交错。

两个并发入口（双连接）对同一臂交错点动：
- 闩落侧：两路口动同刻只能红（力矩闩未拒）；
- 复位后：持活证两路须绿。
跑法：python3 -I scripts/力矩闩双入口交错.py
"""
from __future__ import annotations

import os
import sys
import tempfile
import threading
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
os.environ.setdefault("数据目录", tempfile.mkdtemp(prefix="双入口-"))

from app.db import 连接  # noqa: E402
from app.modules import 教索栈, torque_latch_gate as 闩  # noqa: E402


def 备库():
    c = 连接()
    教索栈.初始化(c)
    教索栈.清场归零(c)
    闩.初始化(c)
    assert 闩.挂模块(c, ["传感册", "关节态", "教索核"])["ok"]
    闩.种子(c)
    return c


def 双路点动(臂号: str, 证号: str | None) -> list[dict]:
    闸 = threading.Barrier(2)
    结果: list[dict] = []

    def 一路():
        conn = 连接()
        try:
            闸.wait(timeout=5)
            结果.append(闩.点动(conn, 臂号, 证号))
        finally:
            conn.close()

    ts = [threading.Thread(target=一路), threading.Thread(target=一路)]
    for t in ts:
        t.start()
    for t in ts:
        t.join(5)
    return 结果


def main() -> int:
    c = 备库()
    证 = c.execute("SELECT 证号 FROM 闩态账 WHERE 臂号='臂甲'").fetchone()["证号"]

    红批 = 双路点动("臂甲", 证)
    assert len(红批) == 2 and all(r["ok"] is False for r in 红批), 红批
    assert all(r["错码"] == "力矩闩未拒" for r in 红批), 红批
    print("[1/2] 闩落双入口交错：两路全红（力矩闩未拒）")

    复 = 闩.复位复测(c, "臂甲")
    assert 复["ok"]
    绿批 = 双路点动("臂甲", 复["证号"])
    assert all(r["ok"] and r["态"] == "绿" for r in 绿批), 绿批
    print("[2/2] 复位后双入口交错：两路全绿")
    c.close()
    print("双入口交错点验通过")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
