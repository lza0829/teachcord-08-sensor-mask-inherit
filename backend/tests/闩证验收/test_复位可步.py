"""点验②：复位可步——复位复测后须绿。"""
from app.modules import torque_latch_gate


def test_复位可步(c):
    复 = torque_latch_gate.复位复测(c, "臂甲")
    assert 复["ok"] and 复["闩态"] == "松" and 复["证号"]
    # 无证人先点，红。
    无证 = torque_latch_gate.点动(c, "臂甲", None)
    assert 无证["ok"] is False and 无证["错码"] == "无证抬步"
    # 持新证抬步，绿；活证可复用直到下次复位撕证。
    绿 = torque_latch_gate.点动(c, "臂甲", 复["证号"])
    assert 绿["ok"] and 绿["态"] == "绿"
    再 = torque_latch_gate.点动(c, "臂甲", 复["证号"])
    assert 再["ok"] and 再["态"] == "绿"
