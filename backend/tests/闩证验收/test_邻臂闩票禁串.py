"""补充：邻臂闩票禁串；臂乙松闩时只能用自己臂的活证。"""
from app.modules import torque_latch_gate


def test_邻臂闩票禁串(c):
    复甲 = torque_latch_gate.复位复测(c, "臂甲")
    复乙 = torque_latch_gate.复位复测(c, "臂乙")
    # 臂乙拿臂甲的票抬步：串臂红。
    串 = torque_latch_gate.点动(c, "臂乙", 复甲["证号"])
    assert 串["ok"] is False and 串["错码"] == "闩票串臂"
    # 臂甲拿臂乙的票同样串。
    串2 = torque_latch_gate.点动(c, "臂甲", 复乙["证号"])
    assert 串2["ok"] is False and 串2["错码"] == "闩票串臂"
    # 各持各票：绿。
    assert torque_latch_gate.点动(c, "臂甲", 复甲["证号"])["ok"]
    assert torque_latch_gate.点动(c, "臂乙", 复乙["证号"])["ok"]
