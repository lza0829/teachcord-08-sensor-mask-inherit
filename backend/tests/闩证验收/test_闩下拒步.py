"""点验①：闩下拒步——臂甲种子已超限闩落，点动必须红，错码力矩闩未拒。"""
from app.modules import torque_latch_gate


def test_闩下拒步(c):
    r = c.execute("SELECT 闩态,证号 FROM 闩态账 WHERE 臂号='臂甲'").fetchone()
    assert r["闩态"] == "落" and r["证号"]
    # 持证也不放：闩落同刻闭死。
    out = torque_latch_gate.点动(c, "臂甲", r["证号"])
    assert out["ok"] is False
    assert out["错码"] == "力矩闩未拒"
    账 = c.execute("SELECT 态,拒因 FROM 点动账 WHERE 臂号='臂甲'").fetchone()
    assert 账["态"] == "红" and 账["拒因"] == "力矩闩未拒"
