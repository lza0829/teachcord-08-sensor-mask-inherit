"""补充：真双线程点动对撞闩侧，两路只能红。"""
import threading

from app.db import 连接
from app.modules import torque_latch_gate


def test_双线程对撞只能红(c):
    态 = c.execute("SELECT 证号 FROM 闩态账 WHERE 臂号='臂甲'").fetchone()
    结果 = []
    闸 = threading.Barrier(2)

    def 一路():
        conn = 连接()
        try:
            闸.wait(timeout=5)
            结果.append(torque_latch_gate.点动(conn, "臂甲", 态["证号"]))
        finally:
            conn.close()

    t1 = threading.Thread(target=一路)
    t2 = threading.Thread(target=一路)
    t1.start(); t2.start()
    t1.join(5); t2.join(5)
    assert len(结果) == 2
    assert all(r["ok"] is False and r["错码"] == "力矩闩未拒" for r in 结果)
    红数 = c.execute(
        "SELECT COUNT(*) AS n FROM 点动账 WHERE 臂号='臂甲' AND 态='红'"
    ).fetchone()["n"]
    assert 红数 == 2
