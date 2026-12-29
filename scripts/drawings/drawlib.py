"""SolidCraft 도면 명령 위에 얹은 작은 라이브러리: 도면 틀, 뷰, 치수, 품번 풍선, 표.

치수는 모델의 면과 모서리에 붙는다. Part가 반지름이나 z 위치로 면을 찾아 주므로 형상 번호를 몰라도 된다.
종이 좌표는 mm이고 왼쪽 아래가 원점이다.
"""
import json
import math

import settings as st
from cad import pol

FRONT = dict(direction=[0, 0, -1], up=[1, 0, 0])        # 앞에서 본 모습
REAR = dict(direction=[0, 0, 1], up=[1, 0, 0])


class DrawingError(Exception):
    pass


# ── 표제란 ───────────────────────────────────────────────
def _cell(name, label, rect, cap=3.2, align="left", content=None):
    fit = dict(max_chars=None, wide_max_chars=None, wrap=False)
    return dict(name=name, rect_mm=rect, label=dict(text=label, cap_mm=2.0),
                kind=dict(text=dict(align=align, cap_mm=cap, content=content or [], fit=fit)))


def field(source, key):
    return dict(field=dict(source=source, key=key, format=dict(decimals=None, unit=None)))


TITLE_BLOCK = dict(size_mm=[180., 36.], outline_line_mm=.7, cell_line_mm=.35, cells=[
    _cell("title", "도명", [-180., 0., -84., 13.], 4.8),
    _cell("no", "도번", [-84., 0., -24., 13.], 4.2),
    _cell("sheet", "시트", [-24., 0., 0., 13.], 4.0, "centre", [field("sheet", "number"), dict(text=" / "), field("sheet", "count")]),
    _cell("material", "재질", [-180., 13., -148., 23.]),
    _cell("qty", "1대당 수량", [-148., 13., -122., 23.], 3.2, "centre"),
    _cell("print", "출력 조건", [-122., 13., -42., 23.], 2.8),
    _cell("scale", "척도", [-42., 13., -20., 23.], 3.2, "centre"),
    _cell("rev", "버전", [-20., 13., 0., 23.], 3.2, "centre"),
    _cell("tol", "일반 공차", [-180., 23., -86., 36.], 3.0),
    _cell("unit", "단위", [-86., 23., -66., 36.], 3.2, "centre"),
    _cell("date", "작성일", [-66., 23., -30., 36.], 3.2, "centre"),
    dict(name="projection", rect_mm=[-30., 23., 0., 36.], label=dict(text="투상법 (3각법)", cap_mm=2.0), kind="projection_symbol")])


class Drawing:
    """모델 하나에 딸린 도면 묶음"""

    def __init__(self, session, items, blade_info):
        self.d, self.items, self.blade = session, items, blade_info
        self.component = {no: c for no, c, *_ in items}
        self.sheets, self.shapes, self.symbols, self.warnings = [], {}, 0, []
        self.occ = {o["name"]: o["id"] for c in self.d.call("component.list")["components"] for o in c.get("children", [])}

    def set_part_numbers(self, stator):
        """부품표에 나올 품번, 규격, 재질을 모델에 적고 번호가 표와 맞는지 본다."""
        placed = {n.rsplit(":", 1)[0] for n in self.occ}
        for no, comp, name, spec, material, qty in self.items:
            if comp not in placed:
                self.d.call("component.create", name=comp, parent="root", activate=False)
                self.d.call("component.metadata.set", component=comp, virtual=True, bom_quantity=str(qty))
            self.d.call("component.metadata.set", component=comp, part_number=f"{st.PART_NO}-{no:02d}", description=spec, material=material,
                        bom_type="normal" if no <= 16 else "purchased", properties={"품명": name})
        self.d.call("component.metadata.set", component=stator, bom_type="reference", part_number=f"{st.PART_NO}-17R")
        rows = self.d.call("assembly.bom.renumber")["rows"]
        want = {no: qty for no, *_, qty in self.items}
        for r in rows:
            no = int(r["item"])
            if r["part_number"] != f"{st.PART_NO}-{no:02d}" or int(r.get("quantity") or r["count"]) != want[no]:
                self.warnings.append(f"부품표 {r['item']}번: {r['part_number']}, 수량 {r['count']} (표에는 {want.get(no)})")

    def create(self, name):
        r = self.d.call("drawing.create", name=name, template="iso-a3-part", language="ko", projection="third", font=st.FONT,
                        first_sheet_name="tmp", reply="short", text_height=3.0, units="mm")
        self.first = r["sheets"][0]["id"]

    def sheet(self, name, no, *, scale="2:1", material="PETG", qty="1", prt="-"):
        setup = dict(name=name, size={"standard": "a3"}, orientation="landscape", title_block=TITLE_BLOCK, line_group="0.5")
        if self.first:
            sid, self.first = self.first, None
            self.d.call("drawing.sheet.set", sheet=sid, **setup)
        else:
            sid = self.d.call("drawing.sheet.add", **setup)["sheet"]
        self.d.call("drawing.sheet.set", sheet=sid, title_block_overrides=dict(
            title=name, no=f"{st.PART_NO}-{no}", rev=st.cfg.VERSION, date=st.DATE, unit="mm", tol="지시 없는 치수 ±0.2, 각도 ±0.5°",
            material=material, qty=qty, scale=scale, print=prt))
        self.sheets.append(Sheet(self, sid, name))
        return self.sheets[-1]

    def shape(self, body):
        if body not in self.shapes:
            self.shapes[body] = (self.d.call("model.faces", body=body)["faces"], self.d.call("model.edges", body=body)["edges"])
        return self.shapes[body]

    def part(self, which, k=1):
        """which: 품번 또는 부품 이름, k: 몇 번째 것인지"""
        name = self.component.get(which, which)
        return Part(self, name, self.occ[f"{name}:{k}"])

    def ids(self, which, *ks):
        name = self.component.get(which, which)
        return [self.occ[f"{name}:{k}"] for k in (ks or (1,))]


class Part:
    """놓인 부품 하나에서 치수를 붙일 면과 모서리를 찾는다. 좌표는 조립 상태의 모델 좌표(mm)."""

    def __init__(self, drawing, name, occ):
        self.name, self.occ = name, occ
        self.faces, self.edges = drawing.shape(name)

    def ref(self, i):
        return dict(body=self.name, index=i, path=[self.occ])

    def cylinder(self, r, z=None, x=0., y=0.):
        """축이 (x, y)를 지나고 반지름이 r인 원통면. 여럿이면 z에 가까운 것"""
        c = [f for f in self.faces if f.get("cylinder") and abs(f["cylinder"]["radius"] - r) < .02 and abs(f["cylinder"]["axis"][2]) > .99
             and math.hypot(f["cylinder"]["origin"][0] - x, f["cylinder"]["origin"][1] - y) < .05]
        if not c:
            raise DrawingError(f"{self.name}: 반지름 {r} 원통면이 없음 (축 {x:.2f}, {y:.2f})")
        c.sort(key=lambda f: abs(f["centroid"][2] - z) if z is not None else -f["area"])
        return self.ref(c[0]["index"])

    def plane(self, v, near=None, axis=2):
        """좌표축에 수직이고 위치가 v인 평면. near를 주면 그 점에 가까운 것, 아니면 가장 넓은 것"""
        c = [f for f in self.faces if f["surface_type"] == "plane" and f["plane_normal"] and abs(abs(f["plane_normal"][axis]) - 1) < 1e-4
             and abs(f["point"][axis] - v) < .02]
        if not c:
            raise DrawingError(f"{self.name}: {'xyz'[axis]} = {v} 평면이 없음")
        c.sort(key=(lambda f: math.dist(f["centroid"], near)) if near else (lambda f: -f["area"]))
        return self.ref(c[0]["index"])

    def circle(self, r, z, x=0., y=0.):
        """높이 z에 있는 반지름 r인 원 모서리"""
        on = lambda q: abs(q[2] - z) < .03 and abs(math.hypot(q[0] - x, q[1] - y) - r) < .03
        c = [e for e in self.edges if on(e["mid"]) and on(e["start"])]
        if not c:
            raise DrawingError(f"{self.name}: z {z}에 반지름 {r} 원이 없음 (중심 {x:.2f}, {y:.2f})")
        return self.ref(max(c, key=lambda e: e["length"])["index"])

    def centre(self, *a, **k):
        """circle()로 찾은 원의 중심점"""
        e = self.circle(*a, **k)
        return dict(centre=dict(body=e["body"], index=e["index"]), path=e["path"])

    def hexagon(self, across_flats):
        """육각 자리에서 마주 보는 두 면"""
        side = [f for f in self.faces if f["surface_type"] == "plane" and abs(f["plane_normal"][2]) < 1e-3
                and abs(math.hypot(*f["centroid"][:2]) - across_flats / 2) < .05]
        side.sort(key=lambda f: -abs(f["plane_normal"][1]))
        return self.ref(side[0]["index"]), self.ref(side[1]["index"])

    def face(self, test, near):
        c = [f for f in self.faces if test(f)]
        if not c:
            raise DrawingError(f"{self.name}: 조건에 맞는 면이 없음")
        return self.ref(min(c, key=lambda f: math.dist(f["centroid"], near))["index"])

    def point(self, p):
        return dict(point=[float(q) for q in p], path=[self.occ])

    def edge(self, p):
        """가운데가 p에 가장 가까운 모서리"""
        return self.ref(min(self.edges, key=lambda e: math.dist(e["mid"], p))["index"])

    def corner(self, p):
        """p에 가장 가까운 꼭짓점"""
        return self.point(min((tuple(q) for e in self.edges for q in (e["start"], e["end"])), key=lambda q: math.dist(q, p)))


class Sheet:
    def __init__(self, drawing, sid, name):
        self.D, self.d, self.id, self.name = drawing, drawing.d, sid, name

    # ── 뷰 ──
    def view(self, direction, scale, at, parts=None, **options):
        """parts: 보일 부품 목록 (없으면 전체)"""
        p = dict(sheet=self.id, view=direction, scale=scale, position_mm=list(at), **options)
        if parts:
            p["source"] = dict(occurrences=[[q.occ if isinstance(q, Part) else q] for q in parts])
        return View(self, self.d.call("drawing.view.base", **p)["view"])

    def detail(self, parent, lo, hi, scale, at):
        """부모 뷰에서 lo~hi(뷰 좌표) 사각형만 잘라 키운 뷰"""
        r = self.d.call("drawing.view.detail", parent=parent.id, boundary=dict(rectangle=dict(min=list(lo), max=list(hi))), scale=scale,
                        place=dict(at=list(at)))
        self.d.call("drawing.view.edit", view=r["view"], set=dict(border=False, label=dict(shown=False)))
        v, box = View(self, r["view"]), r["boundary_mm"]
        (v.x0, v.y0), (v.x1, v.y1), (v.u0, v.v0) = box["min"], box["max"], lo
        v.k, v.cx, v.cy = float(scale.split(":")[0]), (v.x0 + v.x1) / 2, (v.y0 + v.y1) / 2
        return v

    # ── 글 ──
    def note(self, x, y, text, cap=3.0, align="left"):
        return self.d.call("drawing.note.add", anchor=dict(sheet=self.id), at=[x, y], content=text, cap_mm=cap, align=align)

    def block(self, x, top, lines, cap=2.8):
        """여러 줄. top은 첫 줄의 가운데 높이"""
        return self.note(x, top - (len(lines) - 1) * 1.94 * cap / 2, "\n".join(lines), cap)

    def notes(self, x, y, lines, cap=2.8):
        """번호 붙은 주기. 빈칸으로 시작하는 줄은 앞 항목에 이어진다."""
        out, k = [], 0
        for t in lines:
            if t.startswith(" "):
                out.append("    " + t.strip())
            else:
                k += 1
                out.append(f"{k}. {t}")
        self.note(x, y, "주기", 3.2)
        self.block(x, y - 6.4, out, cap)

    # ── 선과 표 ──
    def symbol(self, pieces, at, name):
        self.D.symbols += 1
        r = self.d.call("drawing.symbol.define", name=f"{name} {self.D.symbols}", pieces=pieces)
        self.d.call("drawing.symbol.place", symbol=r["symbol"], anchor=dict(sheet=self.id), at=list(at))

    def table(self, x, y, widths, row_height, rows, align=None, title=None, cap=2.8):
        """왼쪽 위가 (x, y)인 표. 첫 줄은 머리글"""
        W, H, X = sum(widths), row_height * len(rows), [sum(widths[:k]) for k in range(len(widths) + 1)]
        line = lambda a, b, kind: dict(stroke=dict(path=[dict(type="line", a=list(a), b=list(b))], line=kind))
        corners = [[0., 0.], [W, 0.], [W, -H], [0., -H]]
        art = [dict(stroke=dict(path=[dict(type="line", a=a, b=b) for a, b in zip(corners, corners[1:] + corners[:1])], closed=True, line="visible"))]
        art += [line((0., -k * row_height), (W, -k * row_height), "visible" if k == 1 else "thin") for k in range(1, len(rows))]
        art += [line((q, 0.), (q, -H), "thin") for q in X[1:-1]]
        text = []
        for i, row in enumerate(rows):
            for j, t in enumerate(row):
                if t in ("", None):
                    continue
                how = "centre" if i == 0 else (align[j] if align else "left")
                at = {"left": X[j] + 1.5, "centre": (X[j] + X[j + 1]) / 2}[how]
                text.append(dict(text=dict(at=[at, -(i + .5) * row_height], content=[dict(text=str(t))], cap_mm=cap, align=how)))
        if title:
            text.append(dict(text=dict(at=[0., 3.4], content=[dict(text=title)], cap_mm=3.2, align="left")))
        for k in range(0, len(text), 60):           # 기호 하나에 글자 묶음은 64개까지
            self.symbol((art if k == 0 else []) + text[k:k + 60], (x, y), title or "표")

    def gear_table(self, x, y, gears, title="기어 제원"):
        names = (("항목", "h"), ("모듈", "m"), ("잇수", "z"), ("압력각", "pa"), ("전위계수", "x"), ("피치원 지름", "d"), ("이끝원 지름", "da"),
                 ("이뿌리원 지름", "df"), ("이폭", "b"), ("이두께 감소", "bl"), ("상대 기어", "mate"), ("중심거리", "a"))
        same = dict(m="0.8", pa="20°", bl="0.13", a="19.2")
        rows = [[label] + [{**same, **g}.get(key, "") for g in gears] for label, key in names]
        self.table(x, y, [30] + [34 if len(gears) > 1 else 24] * len(gears), 5.8, rows, ["left"] + ["centre"] * len(gears), title)

    def check(self):
        return [f"{self.name}: {f['kind']} {f.get('why', '')[:120]}" for f in self.d.call("drawing.check", sheet=self.id)["findings"]]


class View:
    """뷰 하나. x0~x1, y0~y1은 종이에서 차지한 범위"""

    def __init__(self, sheet, vid):
        self.sheet, self.d, self.id = sheet, sheet.d, vid
        self.load()

    def load(self):
        i = self.d.call("drawing.view.inspect", view=self.id)
        e, b, axes = i["extents"], i["boundary_mm"], i["direction"]
        (self.x0, self.y0), (self.x1, self.y1), (self.u0, self.v0) = b["min"], b["max"], e["min"]
        self.k = (self.x1 - self.x0) / (e["max"][0] - e["min"][0])
        self.cx, self.cy = (self.x0 + self.x1) / 2, (self.y0 + self.y1) / 2
        self.ex, self.ey, self.origin = axes["x"], axes["y"], axes["origin"]

    def at(self, p):
        """모델 좌표를 종이 좌표로"""
        q = [a - b for a, b in zip(p, self.origin)]
        u, v = (sum(a * b for a, b in zip(q, e)) for e in (self.ex, self.ey))
        return self.x0 + (u - self.u0) * self.k, self.y0 + (v - self.v0) * self.k

    def X(self, z):
        """옆모습에서 모델 높이 z의 종이 x"""
        return self.at((0, 0, z))[0]

    def Y(self, x):
        return self.at((x, 0, 0))[1]

    def edit(self, **k):
        self.d.call("drawing.view.edit", view=self.id, set=k)
        self.load()
        return self

    def move_origin(self, x=None, y=None):
        """모델 원점이 종이의 (x, y)에 오게 옮긴다."""
        ox, oy = self.at((0, 0, 0))
        self.d.call("drawing.view.move", view=self.id, to_mm=[self.cx + (x - ox if x is not None else 0), self.cy + (y - oy if y is not None else 0)])
        self.load()
        return self

    def section(self, half, at, arrows="left", y=0.):
        """세로 절단선(길이 2·half)으로 자른 단면도"""
        r = self.d.call("drawing.view.section", parent=self.id, line=dict(kind="full", points=[[0., y - half], [0., y + half]], arrows=arrows),
                        place=dict(at=list(at)))
        self.d.call("drawing.view.edit", view=r["view"], set=dict(label=dict(words="단면", scale_words="척도", show_scale=False)))
        return View(self.sheet, r["view"])

    def centre_marks(self):
        self.d.call("drawing.auto_center_mark.set", view=self.id, enabled=True)
        return self

    # ── 치수 (line: 치수선이 지나는 점, text: 글자 자리) ──
    def dimension(self, kind, line=None, text=None, label=None, decimals=None):
        """label의 {value} 자리에 잰 값이 들어간다."""
        p = dict(view=self.id, kind=kind)
        if line:
            p["line_through_mm"] = list(line)
        if text:
            p["text_to_mm"] = list(text)
        try:
            r = self.d.call("drawing.dimension.add", **p)
        except Exception as e:
            self.sheet.D.warnings.append(f"{self.sheet.name}: 치수를 못 넣음 {json.dumps(kind, ensure_ascii=False)[:120]} {str(e)[-160:]}")
            return
        if r["status"] != "ok":
            self.sheet.D.warnings.append(f"{self.sheet.name}: 치수 상태 {r['status']} {r.get('why')}")
        if decimals is None:                        # 값을 다 보여 주는 가장 짧은 자릿수
            decimals = next(j for j in range(4) if abs(round(r["value"], j) - r["value"]) < .004 or j == 3)
        style = dict(decimals=decimals)
        if label:
            style["override_text"] = label
        self.d.call("drawing.dimension.edit", dimension=r["dimension"], set=style)

    def diameter(self, part, r, z, line, label=None, x=0., y=0.):
        self.dimension(dict(cylinder=dict(face=part.cylinder(r, z, x, y))), line, label=label)

    def between(self, a, b, line=None, label=None, text=None):
        self.dimension(dict(faces=dict(a=a, b=b)), line, text, label)

    def hole(self, edge, text, label=None, decimals=None):
        self.dimension(dict(radial=dict(edge=edge, diameter=True)), None, text, label, decimals)

    def distance(self, a, b, line, label=None, direction="vertical"):
        self.dimension(dict(linear=dict(a=a, b=b, direction=direction)), line, label=label)

    # ── 지시선과 품번 풍선 ──
    def leader(self, edge, at, text, exact=False):
        p = dict(anchor=dict(edge=dict(view=self.id, edge=edge)), at=[at[0] - self.cx, at[1] - self.cy], content=text, cap_mm=3.0, align="left")
        if exact:
            p["at_edge"] = "picked"
        self.d.call("drawing.note.add", **p)

    def balloon(self, part, tip, at):
        """부품의 품번 풍선. 화살표 끝은 모델 점 tip"""
        r = self.d.call("drawing.balloon.add", view=self.id, edge=part.ref(part.edges[0]["index"]), at=[at[0] - self.cx, at[1] - self.cy])
        q = self.at(tip)
        self.d.call("drawing.balloon.edit", balloon=r["balloon"], set=dict(tip=[q[0] - self.cx, q[1] - self.cy]))


__all__ = ["FRONT", "REAR", "Drawing", "DrawingError", "Part", "Sheet", "View", "field", "pol"]
