"""补充：闩核列字段、阈值列隔离与底座旁路不污染。"""
from app.modules import torque_latch_gate


def test_闩核列字段(c):
    r = torque_latch_gate.闩核列(c)
    assert r["ok"] and r["权威轴"] == "传感册快照"
    甲 = next(x for x in r["列"] if x["臂号"] == "臂甲")
    assert set(甲) == {"臂号", "闩证有无", "闩态", "力矩世代", "证号"}
    assert 甲["闩态"] == "落" and 甲["闩证有无"] == "有"
    乙 = next(x for x in r["列"] if x["臂号"] == "臂乙")
    assert 乙["闩态"] == "松" and 乙["闩证有无"] == "无"


def test_步阈已用列不入闩证核表(c):
    # 点动阈表独立存在；闩证账列里不得出现阈值列。
    阈 = c.execute("SELECT * FROM 点动阈表").fetchall()
    assert {r["臂号"] for r in 阈} == {"臂甲", "臂乙"}
    cols = {r[1] for r in c.execute("PRAGMA table_info(闩证账)").fetchall()}
    assert "阈值" not in cols and "步阈" not in cols


def test_底座旁路隔离(c):
    # 模块运行期不改底座表：种子后传感册仍是两枚，关节态仍一枚。
    assert c.execute("SELECT COUNT(*) AS n FROM 传感册").fetchone()["n"] == 2
    assert c.execute("SELECT COUNT(*) AS n FROM 关节态").fetchone()["n"] == 1
    torque_latch_gate.复位复测(c, "臂甲")
    torque_latch_gate.点动(c, "臂甲", c.execute(
        "SELECT 证号 FROM 闩态账 WHERE 臂号='臂甲'").fetchone()["证号"])
    assert c.execute("SELECT COUNT(*) AS n FROM 关节态").fetchone()["n"] == 1
    assert c.execute("SELECT COUNT(*) AS n FROM 传感册").fetchone()["n"] == 2
