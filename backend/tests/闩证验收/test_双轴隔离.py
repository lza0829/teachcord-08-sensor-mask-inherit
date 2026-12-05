"""补充：权威轴唯一——关节态拒位旁注不得持闩，双轴并行即错。"""
from app.modules import torque_latch_gate


def test_旁注轴封死(c):
    r = torque_latch_gate.关节态旁注(c, "臂甲", "拒位摘要-x")
    assert r["ok"] is False and r["错码"] == "双轴并行即错"
    注 = c.execute("SELECT 持闩 FROM 旁注账").fetchone()
    assert 注["持闩"] == 0  # 旁注永不持闩
    # 权威轴仍是传感册快照，臂甲闩态不受旁注影响。
    态 = c.execute("SELECT 闩态 FROM 闩态账 WHERE 臂号='臂甲'").fetchone()
    assert 态["闩态"] == "落"


def test_页序未齐拒挂(c):
    # 新库上错序挂载必须被拒。
    from app.db import 连接, 库路径
    from app.modules import 教索栈
    库路径.unlink()
    c2 = 连接()
    教索栈.初始化(c2)
    教索栈.清场归零(c2)
    torque_latch_gate.初始化(c2)
    r = torque_latch_gate.挂模块(c2, ["关节态", "传感册", "教索核"])
    assert r["ok"] is False and r["错码"] == "页序未齐"
    r2 = torque_latch_gate.挂模块(c2, ["传感册", "关节态", "教索核"])
    assert r2["ok"] is True
    c2.close()


def test_未挂门禁(c):
    # 同库另开连接，先把挂载位回退成未挂，验证门禁。
    from app.db import 连接 as 连
    c.execute("UPDATE 闩配置 SET 值='0' WHERE 键='挂载'")
    c.commit()
    fresh = 连()
    r = torque_latch_gate.点动(fresh, "臂甲")
    assert r["ok"] is False and r["错码"] == "力矩闩未挂"
    fresh.close()
    c.execute("UPDATE 闩配置 SET 值='1' WHERE 键='挂载'")
    c.commit()
