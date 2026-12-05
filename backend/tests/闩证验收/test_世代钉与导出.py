"""补充：力矩世代钉——核证三要素（臂号、力矩世代、证号）与快照对拍。"""
from app.modules import torque_latch_gate


def test_世代不符与核证三要素(c):
    # 种子期臂甲：世代 1，活证一枚。
    态 = c.execute("SELECT * FROM 闩态账 WHERE 臂号='臂甲'").fetchone()
    assert 态["力矩世代"] == 1
    核 = torque_latch_gate.核闩证(c, 态["证号"])
    assert 核["ok"] and 核["有效"]
    assert 核["臂号"] == "臂甲" and 核["力矩世代"] == 1 and 核["证号"] == 态["证号"]

    # 再记一枚超限快照并触闩，世代进到 2，旧证变旧世代。
    旧证 = 态["证号"]
    snap = torque_latch_gate.记曲线快照(c, "感甲", "力矩通道甲", 13.2, 10.0, "冻录甲")
    assert snap["ok"] and snap["超限"]
    hit = torque_latch_gate.触闩记账(c, snap["快照号"])
    assert hit["ok"] and hit["力矩世代"] == 2
    新 = c.execute("SELECT 证号 FROM 闩态账 WHERE 臂号='臂甲'").fetchone()["证号"]
    assert 新 != 旧证

    # 复位到世代 3（松闩），旧活证一律撕毁，再点报闩证已撕。
    复 = torque_latch_gate.复位复测(c, "臂甲")
    assert 复["力矩世代"] == 3
    撕票 = torque_latch_gate.点动(c, "臂甲", 新)
    assert 撕票["ok"] is False and 撕票["错码"] == "闩证已撕"

    # 白盒：插一枚臂对、态活但世代错位的票，世代校验必须拦下。
    c.execute(
        "INSERT INTO 闩证账(证号,臂号,力矩世代,快照号,态,时) VALUES(?,?,?,?,?,?)",
        ("闩证-臂甲-跨世代-1", "臂甲", 1, None, "活", 0),
    )
    c.commit()
    撞世代 = torque_latch_gate.点动(c, "臂甲", "闩证-臂甲-跨世代-1")
    assert 撞世代["ok"] is False and 撞世代["错码"] == "世代不符"


def test_快照号可导出且同屏对拍(c):
    导 = torque_latch_gate.快照导出(c)
    assert 导["ok"] and 导["行"]
    行 = 导["行"][0]
    assert 行["快照号"] and 行["证号"]  # 快照号与闩证号同屏
    assert 行["通道名"] == "力矩通道甲" and 行["冻录入口"] == "冻录甲"  # 拆列
    assert 行["超限"] == 1
