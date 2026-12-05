"""点验③：闩证砍半回空——半写残票禁假可点，砍半清回空。"""
from app.modules import torque_latch_gate


def test_闩证砍半回空(c):
    # 先复位让臂甲松闩，才能验半写票在松闩下也不能假可点。
    复 = torque_latch_gate.复位复测(c, "臂甲")
    assert 复["ok"]
    半 = torque_latch_gate.半写闩证(c, "臂甲")
    assert 半["ok"] and 半["态"] == "半" and 半["可点"] is False
    # 拿半写票抬步：红，且不是伪装成绿。
    红 = torque_latch_gate.点动(c, "臂甲", 半["证号"])
    assert 红["ok"] is False and 红["错码"] == "半写闩证"
    # 核证也必须报非活。
    核 = torque_latch_gate.核闩证(c, 半["证号"])
    assert 核["ok"] and 核["有效"] is False and 核["态"] == "半"
    # 砍半回空。
    清 = torque_latch_gate.砍半回空(c)
    assert 清["ok"] and 清["清回空"] == 1
    assert c.execute(
        "SELECT COUNT(*) AS n FROM 闩证账 WHERE 态='半'").fetchone()["n"] == 0
    # 闩态仍是松，活证照常可点。
    绿 = torque_latch_gate.点动(c, "臂甲", 复["证号"])
    assert 绿["ok"] and 绿["态"] == "绿"
