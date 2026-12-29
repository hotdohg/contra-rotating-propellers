"""SolidCraft 헤드리스 엔진에 명령을 모아 보내는 도우미. 명령 이름과 인자는 SolidCraft 0.65 기준이다."""
import json
import math
import re
from contextlib import contextmanager

import solidcraft as sc

import settings as st

XZ = dict(origin=[0, 0, 0], x_dir=[1, 0, 0], y_dir=[0, 0, 1])
r4 = lambda v: [round(float(x), 4) for x in v]


def pol(r, deg):
    a = math.radians(deg)
    return r * math.cos(a), r * math.sin(a)


def hexagon(across_flats, x=0., y=0.):
    R = across_flats / math.sqrt(3)
    return [(x + R * math.cos(math.radians(60 * k)), y + R * math.sin(math.radians(60 * k))) for k in range(6)]


@contextmanager
def session(path=None):
    """창 없이 SolidCraft를 띄운다. path를 주면 그 파일을 연다."""
    d = sc.headless(allow_paths=[str(st.BUILD)])
    try:
        if path:
            d.call("doc.open", path=str(path))
        yield d
    finally:
        d.close()


class Batch:
    """명령을 모았다가 flush()로 한 번에 보낸다. 자주 쓰는 형상은 짧은 이름의 메서드로 둔다."""

    def __init__(self, session):
        self.d, self.queue = session, []

    def __call__(self, command, **params):
        self.queue.append(dict(command=command, params=params))

    def flush(self):
        if not self.queue:
            return
        todo, self.queue = self.queue, []
        try:
            return self.d.batch(commands=todo, verbose=False)
        except sc.SolidCraftError as e:
            msg = str(e)
            at = msg.find('"failed"')
            n = re.search(r'"index": (\d+)', msg[at:])
            step = json.dumps(todo[int(n.group(1))], ensure_ascii=False)[:400] if n else "?"
            raise SystemExit(f"SolidCraft 명령 실패: {msg[at:at + 700]}\n  단계: {step}") from None

    def bodies(self):
        return [b["name"] for b in self.d.measure(names_only=True)["bodies"]]

    # ── 컴포넌트 ──
    def component(self, name):
        self("component.create", name=name, parent="root", activate=True)

    def activate(self, name):
        self("component.activate", component=name)

    def root(self):
        self("component.activate", component="root")

    # ── 형상 (op: new, join, cut) ──
    def polygon(self, name, pts, plane="XY", z=None):
        p = dict(plane=plane, name=name)
        if z is not None:
            p["offset"] = z
        self("sketch.create", **p)
        self("sketch.line", points=[r4(q) for q in pts], closed=True)
        self("sketch.finish")

    def revolve(self, name, pts, op="new", body=None, target=None):
        """(반지름, z) 단면을 Z축으로 돌린다."""
        self.polygon(name + " 단면", pts, plane=XZ)
        p = dict(sketch=name + " 단면", axis="Z", operation=op, name=name)
        if body:
            p["body_name"] = body
        if target:
            p["targets"] = [target]
        self("solid.revolve", **p)

    def cylinder(self, name, diameter, z0, z1, op="cut", body=None, x=0, y=0):
        """z0~z1 원기둥. 지름과 z에는 "bell_bore"처럼 모델 변수 식을 써도 된다."""
        expr = isinstance(z0, str) or isinstance(z1, str)
        p = dict(diameter=diameter, height=f"({z1}) - ({z0})" if expr else round(z1 - z0, 4), base=[x, y, z0], operation=op, name=name)
        p.update(body_name=body) if op == "new" else p.update(targets=[body])
        self("solid.cylinder", **p)

    def cone(self, name, d0, d1, height, x, y, z, op="cut", body=None):
        p = dict(diameter=d0, top_diameter=d1, height=height, base=[x, y, z], operation=op, name=name)
        p.update(body_name=body) if op == "new" else p.update(targets=[body])
        self("solid.cone", **p)

    def prism(self, name, pts, z0, height, op="cut", body=None):
        self.polygon(name + " 스케치", pts, z=z0)
        p = dict(sketch=name + " 스케치", distance=height, operation=op, name=name)
        p.update(body_name=body) if op == "new" else p.update(targets=[body])
        self("solid.extrude", **p)

    def around(self, feature, count=3):
        """Z축 둘레로 배열"""
        self("solid.pattern.circular", features=[feature], axis="Z", count=count, name=f"{feature} {count}개")
