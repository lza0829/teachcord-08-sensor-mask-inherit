"""点验④：无闩证再点红——无证抬步即错。"""
from app.modules import torque_latch_gate


def test_无闩证再点红(c):
    torque_latch_gate.复位复测(c, "臂甲")
    红 = torque_latch_gate.点动(c, "臂甲", None)
    assert 红["ok"] is False and 红["错码"] == "无证抬步"
    # 捏造证号同样红。
    假 = torque_latch_gate.点动(c, "臂甲", "闩证-臂甲-999-不存在")
    assert 假["ok"] is False and 假["错码"] == "无证抬步"
    账 = c.execute(
        "SELECT COUNT(*) AS n FROM 点动账 WHERE 臂号='臂甲' AND 态='红'"
    ).fetchone()["n"]
    assert 账 == 2
