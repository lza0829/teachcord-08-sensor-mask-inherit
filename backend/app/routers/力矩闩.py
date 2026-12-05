"""力矩闩模块路由。"""
from __future__ import annotations

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field

from app.db import 连接
from app.modules import torque_latch_gate as 闩

api = APIRouter(prefix="/api/力矩闩")


def _run(fn, *a, **kw):
    c = 连接()
    try:
        return fn(c, *a, **kw)
    except ValueError as e:
        raise HTTPException(400, str(e)) from e
    finally:
        c.close()


class 页序体(BaseModel):
    页序: list[str]


class 快照体(BaseModel):
    传感号: str
    通道名: str
    峰值: float
    阈值: float = Field(default=10.0)
    冻录入口: str


class 快照号体(BaseModel):
    快照号: str


class 臂体(BaseModel):
    臂号: str


class 点动体(BaseModel):
    臂号: str
    证号: str | None = None


class 证号体(BaseModel):
    证号: str


class 旁注体(BaseModel):
    臂号: str
    拒位摘要: str


@api.get("/态概况")
def 态概况():
    return _run(闩.态概况)


@api.post("/挂模块")
def 挂模块(body: 页序体):
    return _run(闩.挂模块, body.页序)


@api.post("/记曲线快照")
def 记曲线快照(body: 快照体):
    return _run(闩.记曲线快照, body.传感号, body.通道名, body.峰值, body.阈值, body.冻录入口)


@api.post("/触闩记账")
def 触闩记账(body: 快照号体):
    return _run(闩.触闩记账, body.快照号)


@api.post("/关节态旁注")
def 关节态旁注(body: 旁注体):
    return _run(闩.关节态旁注, body.臂号, body.拒位摘要)


@api.post("/点动")
def 点动(body: 点动体):
    return _run(闩.点动, body.臂号, body.证号)


@api.post("/核闩证")
def 核闩证(body: 证号体):
    return _run(闩.核闩证, body.证号)


@api.post("/复位复测")
def 复位复测(body: 臂体):
    return _run(闩.复位复测, body.臂号)


@api.post("/半写闩证")
def 半写闩证(body: 臂体):
    return _run(闩.半写闩证, body.臂号)


@api.post("/砍半回空")
def 砍半回空():
    return _run(闩.砍半回空)


@api.get("/闩核列")
def 闩核列():
    return _run(闩.闩核列)


@api.get("/快照导出")
def 快照导出():
    return _run(闩.快照导出)


@api.get("/列表/{name}")
def 列表(name: str):
    return _run(闩.列表, name)
