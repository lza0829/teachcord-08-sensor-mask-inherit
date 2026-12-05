#!/usr/bin/env python3
"""现场点验脚本：闩证半写。

模拟闩证写一半（态=半）：
- 半写票核证非活、点动红（半写闩证），禁止假可点；
- 砍半回空后残票清零，持真活证仍可点。
跑法：python3 -I scripts/闩证半写.py
"""
from __future__ import annotations

import os
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
os.environ.setdefault("数据目录", tempfile.mkdtemp(prefix="半写-"))

from app.db import 连接  # noqa: E402
from app.modules import 教索栈, torque_latch_gate as 闩  # noqa: E402


def main() -> int:
    c = 连接()
    教索栈.初始化(c)
    教索栈.清场归零(c)
    闩.初始化(c)
    assert 闩.挂模块(c, ["传感册", "关节态", "教索核"])["ok"]
    闩.种子(c)

    复 = 闩.复位复测(c, "臂甲")
    assert 复["ok"]

    半 = 闩.半写闩证(c, "臂甲")
    assert 半["ok"] and 半["可点"] is False
    核 = 闩.核闩证(c, 半["证号"])
    assert 核["有效"] is False and 核["态"] == "半"
    红 = 闩.点动(c, "臂甲", 半["证号"])
    assert 红["ok"] is False and 红["错码"] == "半写闩证"
    print("[1/3] 半写闩证：核证非活、点动红（半写闩证），无假可点")

    清 = 闩.砍半回空(c)
    assert 清["清回空"] == 1
    assert c.execute(
        "SELECT COUNT(*) AS n FROM 闩证账 WHERE 态='半'").fetchone()["n"] == 0
    print("[2/3] 砍半回空：残票清零")

    绿 = 闩.点动(c, "臂甲", 复["证号"])
    assert 绿["ok"] and 绿["态"] == "绿"
    print("[3/3] 回空后持真活证：绿")
    c.close()
    print("闩证半写点验通过")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
