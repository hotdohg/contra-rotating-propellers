"""조립 도면 3장: 외형도, 단면도와 부품표, 분해도와 조립 순서"""
import math

import config as cfg
import parts
import settings as st
from .drawlib import FRONT, field, pol

R = st.RADIUS


def outline(D):
    S = D.sheet("조립 외형도", "00-1", scale="1:2", material="부품표 참조", qty="-")
    axis = 184.
    # 모터를 90도 돌려 앞뒤 블레이드가 60도 간격으로 보이게 한 자세
    F = S.view(FRONT, "1:2", (94, axis), pose=[dict(joint="모터 회전", values=["90 deg"])]).move_origin(94, axis)
    V = S.view(dict(direction=[0, 1, 0], up=[1, 0, 0]), "1:2", (238, axis)).move_origin(y=axis)
    S.view("iso", "1:3", (350, 228))
    cage, spinner, cup, front, rear, hub = (D.part(n) for n in (1, 11, 6, 12, 13, 7))
    y = V.Y(-R / 2) - 1
    V.between(rear.plane(27.9), front.plane(54.4), (V.X(41), y - 2))
    V.between(cage.plane(st.BOTTOM), rear.plane(27.9), (V.X(2), y - 10))
    V.between(cage.plane(st.BOTTOM), spinner.plane(96.), (V.X(36), y - 18))
    V.distance(front.corner((R, -4, 55)), spinner.centre(8.97, 96.), (V.x0 - 9, V.Y(R / 2)), f"R{{value}} (Ø{2 * R:.1f})")
    for part, r, z, dx in ((cage, 18.5, -18, 8), (cage, 27., -2, 16), (cup, 33., 4, 24), (hub, 30., 26, 32)):
        V.diameter(part, r, z, (V.x1 + dx, V.Y(0)))

    def arrow(a0, a1, label, dy):
        """회전 방향 화살표 (앞에서 본 모습, 각도는 도)"""
        t, s, rr = math.radians(a1), 1 if a1 > a0 else -1, 60.
        n, u = (math.cos(t), math.sin(t)), (-math.sin(t) * s, math.cos(t) * s)
        e = (rr * n[0], rr * n[1])
        a, b = [e[0] + 1.1 * n[0], e[1] + 1.1 * n[1]], [e[0] - 1.1 * n[0], e[1] - 1.1 * n[1]]
        tip = [e[0] + 4. * u[0], e[1] + 4. * u[1]]
        arc = dict(type="arc", center=[0., 0.], radius=rr, start=math.radians(a0), sweep=math.radians(a1 - a0))
        head = [dict(type="line", a=p, b=q) for p, q in ((a, tip), (tip, b), (b, a))]
        S.symbol([dict(stroke=dict(path=[arc], line="visible")), dict(fill=dict(path=head)),
                  dict(text=dict(at=[0., dy], content=[dict(text=label)], cap_mm=3.2, align="centre"))], F.at((0, 0, 0)), label + " 회전 방향")

    arrow(76, 104, "앞", 64.5)
    arrow(-76, -104, "뒤", -64.5)
    S.table(236, 110, [30, 138], 5.6, [
        ["항목", "내용"],
        ["구성", "3날 프로펠러 2조가 같은 축에서 반대로 회전, 모터 1개"],
        ["프로펠러", f"지름 {2 * R:.1f} ({cfg.DIAMETER_IN:g}인치), 피치 약 {D.blade['pitch_in']:.0f}인치, 앞뒤 간격 {parts.Z_FRONT - parts.Z_REAR:g}"],
        ["감속", "3:1 (선기어 24T, 별기어 24T/12T × 3, 링기어 72T와 36T)"],
        ["회전 방향", "앞에서 볼 때 모터와 앞은 반시계, 뒤는 시계 방향"],
        ["모터", f"2207·2306급, 축 M5, {st.CELLS}S 배터리에서 {cfg.KV:,}KV 권장"],
        ["사용 한계", f"배터리 전류 {cfg.MAX_CURRENT:g}A 이하"],
        ["정지 추력", f"약 {round(D.blade['static_g'], -1):.0f}g ({st.CELLS}S, {D.blade['static_a']:.0f}A, 계산값)"],
        ["무게", f"약 {cfg.UNIT_MASS_G}g (모터 포함, 계산값)"],
        ["대상 기체", cfg.AIRCRAFT]], title="주요 제원")


def section(D):
    S = D.sheet("조립 단면도 · 부품표", "00-2", material="부품표 참조", qty="-")
    columns = [dict(name=n, heading=h, align=a, width_mm=w, content=[field("row", k)]) for n, h, a, w, k in (
        ("item", "번호", "centre", 10, "item"), ("nm", "품명", "left", 47, "품명"), ("sp", "규격", "left", 43, "description"),
        ("mat", "재질", "centre", 15, "material"), ("q", "수량", "centre", 11, "quantity"))]
    t = D.d.call("drawing.table.add", sheet=S.id, kind="parts_list", set=dict(cap_mm=2.8, row_height_mm=5.4, columns=columns))["table"]
    state = D.d.call("drawing.table.inspect", table=t)
    if state["status"] != "ok" or state.get("warnings"):
        D.warnings.append(f"부품표: {state['status']} {state.get('warnings')}")
    # 작은 전체 단면에서 가운데만 2:1로 확대
    hidden = [[q] for no in (12, 13) for q in D.ids(no, 2, 3)]
    small = S.view(FRONT, "1:6", (46, 50))
    cut = small.section(R + 5.6, (94, 50))
    cut.edit(hide=hidden)
    for v in (small, cut):
        v.edit(line_group="0.25")
    axis = 172.
    V = S.detail(cut, (-97., -34.), (1. - st.BOTTOM, 42.), "2:1", (140, axis + 8.))

    def row(items, y, x0, x1):
        for i, (no, k, x, z) in enumerate(items):
            V.balloon(D.part(no, k), (x, 0., z), (x0 + (x1 - x0) * i / (len(items) - 1), y))

    # (품번, 몇 번째 것, x, z)
    row([(11, 1, 19.4, 80), (27, 4, 25, 66.3), (12, 1, 37, 58.5), (33, 4, 26.8, 51.6), (10, 1, 20, 52.4), (28, 1, 11.6, 42.8), (8, 1, 29.1, 42),
         (13, 1, 37, 31.5), (7, 1, 28.9, 26.2), (21, 1, 10.2, 24.8), (5, 1, 25.4, 18.8), (6, 1, 31.3, 11), (15, 1, 21.3, 12.4), (3, 1, 27, 4.6),
         (19, 1, 21.8, 2.2), (22, 1, 19.6, -3.6), (17, 1, 11, -9), (1, 1, 17.2, -14)], axis + 104., 24., 262.)
    row([(26, 1, -3.6, 63.4), (25, 1, -4.4, 60.5), (23, 1, -1.2, 56.6), (24, 1, -3.6, 52), (20, 2, -4.2, 47.4), (9, 1, -9.8, 44.5), (16, 1, -3.4, 38),
         (14, 1, -8.1, 29.5), (31, 1, -21.5, 27.2), (30, 1, -20.8, 14.2), (32, 1, -22.6, 12.6), (4, 1, -12, 11.6), (18, 1, -3.8, 7.6), (2, 1, -7.6, 2.4)],
        axis - 86., 74., 246.)
    S.block(20, 112., ["단면 A-A", "척도 2:1", "(블레이드 끝 생략)"], 3.0)
    S.notes(126, 71., ["해칭이 촘촘한 검은 부분은 얇은 단면(인서트, 스페이서, 와셔).", "29번 칼라 너트는 잘려 나간 쪽에 있어 보이지 않는다. 분해도 참조.",
                       "34번 나사는 기체 쪽에서 케이지 바닥 장공으로 끼운다."], 2.6)


ORDER = [
    "1. 케이지(1)에 핀(22) 3개를 끼우고 인서트(32) 3개를 열로 넣는다.",
    "2. 모터(17)를 케이지에 넣고 기체 쪽에서 나사(34) 4개로 조인다.",
    "3. 모터 축에 선기어(2)를 얹고 너트(18)로 조인다.",
    "4. 별기어(3)마다 683ZZ(19) 2개를 넣어 핀에 끼운다. 표시점은 모두",
    "    바깥쪽. 스페이서(15)를 얹고 플라스틱용 그리스를 바른다.",
    "5. 플레이트(5) 뒤쪽에 685ZZ(20)를 넣고, 볼트(23)를 끼운 기어(4)를 뒤에서",
    "    꽂는다. 앞에서 스페이서(16), 685ZZ, 너트(24) 순으로 조인다 (나사 고정제).",
    "6. 플레이트를 케이지에 얹고 접시머리볼트(30) 3개로 조인다.",
    "7. 뒤 허브(7)에 인서트(32, 33)를 넣고 뒤에서 6802ZZ(21), 앞에서 간격링(14)과",
    "    6802ZZ를 끼운다. 링기어 컵(6)을 접시머리볼트(31) 3개로 조인다.",
    "8. 뒤 블레이드(13)를 끼우고 커버(8)를 렌치볼트(27) 3개로 조인다.",
    "9. 뒤 프로펠러를 지지축에 끼우고 칼라(9)를 홈에 걸어 볼트(28)와",
    "    너트(29)로 조인다. 여기서 손으로 돌려 걸림이 없는지 본다.",
    "10. 앞 허브(10)에 인서트(33)와 블레이드(12)를 넣고 스피너(11)를",
    "    렌치볼트(27) 3개로 조인다.",
    "11. 앞 프로펠러를 너트(24)에 맞춰 끼우고, 스피너 앞 구멍으로 와셔(25)와",
    "    나일론너트(26)를 넣어 깊은 8mm 소켓으로 조인다."]


def exploded(D):
    S = D.sheet("분해도 · 조립 순서", "00-3", scale="1:1, 1:2", material="부품표 참조", qty="-")
    moved = {o: t for o, t in D.d.call("explode.list")["views"][0]["moves"]}
    a, z = (1, 2, 3), (4, 5, 6)
    gearbox = [(1,), (17,), (parts.STATOR,), (32, *a), (22, *a), (2,), (18,), (19, *a, *z), (3, *a), (15, *a), (23,), (4,), (20, 1, 2), (5,), (30, *a), (16,), (24,)]
    propellers = [(31, *a), (6,), (21, 1, 2), (32, *z), (33, *a, *z), (7,), (14,), (13, *a), (8,), (27, *a, *z), (9,), (28,), (29,), (10,), (12, *a), (25,), (26,), (11,)]
    tilt = math.radians(24)
    look = dict(direction=[0., math.cos(tilt), -math.sin(tilt)], up=[1., 0., 0.])
    show = lambda group: dict(source=dict(occurrences=[[q] for no, *ks in group for q in D.ids(no, *ks)]), exploded="분해도")
    A, B = S.view(look, "1:1", (212, 232), **show(gearbox)), S.view(look, "1:2", (110, 104), **show(propellers))
    for v in (A, B):                                # 부품이 놓인 축선 (일점쇄선)
        x, dashes = v.x0 - 5., []
        while x < v.x1 + 5.:
            dashes += [(x, min(x + 8., v.x1 + 5.)), (x + 9.5, min(x + 10.5, v.x1 + 5.))]
            x += 12.
        S.symbol([dict(stroke=dict(path=[dict(type="line", a=[p, 0.], b=[q, 0.])], line="thin")) for p, q in dashes if q > p], (0, v.at((0, 0, 0))[1]), "축선")

    def tip_of(no, k, p):
        part = D.part(no, k)
        return part, [q + m for q, m in zip(p, moved.get(part.occ, [0, 0, 0]))]

    def balloons(v, y, items, x0, x1, gap=11.4, avoid=()):
        """부품 위에 품번을 한 줄로 놓고, 서로 닿지 않게 벌린다."""
        row = [(v.at(tip)[0], part, tip) for part, tip in (tip_of(no, k, p) for no, k, *p in items)]
        row.sort(key=lambda q: q[0])
        X = [q[0] for q in row]
        for _ in range(4000):
            for i in range(len(X) - 1):
                d = gap - (X[i + 1] - X[i])
                if d > 0:
                    X[i], X[i + 1] = X[i] - d / 2, X[i + 1] + d / 2
            for i in range(len(X)):
                X[i] = min(max(X[i], x0), x1)
                for lo, hi in avoid:
                    if lo < X[i] < hi:
                        X[i] = lo if X[i] - lo < hi - X[i] else hi
                X[i] += .02 * (row[i][0] - X[i])
        for (_, part, tip), x in zip(row, X):
            v.balloon(part, tip, (x, y))

    # (품번, 몇 번째 것, 조립 상태에서 화살표가 닿을 점 x, y, z)
    screw = pol(20.8, 60)
    balloons(A, A.y1 + 13, [(30, 1, screw[0] + 2.6, screw[1], 19.8), (5, 1, 24, 0, 20.8), (4, 1, 14.5, 0, 12.5), (15, 1, 21.7, 0, 12), (3, 1, 28.5, 0, 4),
                            (19, 1, 22.7, 0, 2), (22, 1, 20.7, 0, 6), (1, 1, 26.6, 0, -1)], 70, 372)
    balloons(A, A.y0 - 12, [(24, 1, -4.2, 0, 52), (20, 2, -5.5, 0, 47.5), (16, 1, -4, 0, 35), (23, 1, -4.2, 0, 16), (18, 1, -5.6, 0, 5.2), (2, 1, -10, 0, 3),
                            (17, 1, .5 - cfg.MOTOR_OD / 2, 0, -9), (32, 2, -22.8, 0, 14.5)], 60, 372)
    balloons(B, 119, [(26, 1, 4.4, 0, 63.5), (25, 1, 4.9, 0, 60.5), (11, 1, 24.5, 0, 71), (27, 4, 27, 0, 66.5), (33, 4, 27, 0, 52), (10, 1, 29.6, 0, 52),
                      (28, 1, 13, 4.5, 42.8), (8, 1, 29.6, 0, 44), (14, 1, 8.4, 0, 29.5), (7, 1, 29.6, 0, 29), (6, 1, 32.6, 0, 6)],
             22, 212, avoid=((67, 87), (129.5, 148)))
    balloons(B, 20, [(29, 1, 8.2, -4.1, 42.8), (9, 1, -11, 0, 44), (21, 2, -11.8, 0, 34), (32, 5, -23.4, 0, 27), (31, 2, -23.8, 0, 22.3)], 60, 212)
    for no, z0, at in ((12, 57, (98, 158)), (13, 31, (158, 158))):
        part, tip = tip_of(no, 1, (.722 * R, 0, z0))
        B.balloon(part, tip, at)
    S.note(18, 274, "기어박스 (척도 1:1)", 3.4)
    S.note(18, 186, "프로펠러 (척도 1:2)", 3.4)
    S.note(228, 176, "조립 순서 (괄호는 부품 번호)", 3.4)
    S.block(228, 168, ORDER, 2.7)


SHEETS = (outline, section, exploded)
