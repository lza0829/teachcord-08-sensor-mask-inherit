"""闩证验收：独立备库，每次测试全新清场并按页序挂力矩闩模块。"""
import os
import tempfile

import pytest

os.environ.setdefault("数据目录", tempfile.mkdtemp(prefix="闩证验收-"))

from app.db import 连接, 库路径  # noqa: E402
from app.modules import 教索栈, torque_latch_gate  # noqa: E402


@pytest.fixture
def c():
    if 库路径.exists():
        库路径.unlink()
    conn = 连接()
    教索栈.初始化(conn)
    教索栈.清场归零(conn)
    torque_latch_gate.初始化(conn)
    torque_latch_gate.挂模块(conn, ["传感册", "关节态", "教索核"])
    torque_latch_gate.种子(conn)
    yield conn
    conn.close()


@pytest.fixture
def torque_latch_ok(c):
    """绿夹具：臂甲复位复测后松闩持活证，点动可绿。"""
    复 = torque_latch_gate.复位复测(c, "臂甲")
    return {"c": c, "臂号": "臂甲", "证号": 复["证号"], "闩态": "松"}


@pytest.fixture
def torque_latch_torn(c):
    """撕票夹具：臂甲经历落闩→复位，旧超限闩证已撕，再点必红。"""
    旧证 = c.execute("SELECT 证号 FROM 闩态账 WHERE 臂号='臂甲'").fetchone()["证号"]
    torque_latch_gate.复位复测(c, "臂甲")
    return {"c": c, "臂号": "臂甲", "撕证号": 旧证, "闩态": "松"}

