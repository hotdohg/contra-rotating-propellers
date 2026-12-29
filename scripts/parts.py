"""부품 형상과 조립. 길이는 mm, z=0은 모터의 프로펠러 안착면, +z가 앞(추력 방향)이다.

모터 높이, 구멍 지름, 끼움 여유는 모델 변수로 넣어 SolidCraft에서도 바꿀 수 있다. 나머지 치수는 숫자로 적었다.
도면(drawings/)이 여기 치수를 그대로 찾아 쓰므로, 형상을 고치면 도면 쪽 숫자도 함께 고쳐야 한다.
"""
import math

import numpy as np

import blade
import config as cfg
import settings as st
from cad import XZ, hexagon, pol, r4

# ── 부품 이름 (도면 품번 순서) ────────────────────────────────
CAGE, SUN, STAR, DRIVE = "01 모터 케이지", "02 선기어 24T", "03 별기어 24T-12T", "04 앞 구동기어 36T"
PLATE, CUP, RHUB, COVER = "05 지지축 플레이트", "06 링기어 컵 72T", "07 뒤 허브", "08 뒤 커버 (페어링)"
COLLAR, FHUB, SPINNER = "09 칼라", "10 앞 허브", "11 스피너"
FBLADE, RBLADE, RING = "12 앞 블레이드", "13 뒤 블레이드", "14 베어링 간격링"
SPACER3, SPACER5 = "스페이서 M3 외경5 길이10", "스페이서 M5 외경8 길이20"
STATOR, ROTOR, MOTOR_NUT = "모터 2207 고정부 (참고)", "모터 2207 회전부 (참고)", "M5 나일론너트 (모터 동봉)"
B683, B685, B6802 = "베어링 683ZZ (3x7x3)", "베어링 685ZZ (5x11x5)", "베어링 6802ZZ (15x24x5)"
PIN, BOLT5, NUT5, WASHER5, LOCKNUT5 = "핀 3x25", "육각볼트 M5x50", "육각너트 M5", "평와셔 M5", "나일론너트 M5"
SCREW14, SCREW8, NUT3 = "렌치볼트 M3x14", "렌치볼트 M3x8", "육각너트 M3"
CSK10, CSK8, INSERT5, INSERT3 = "접시머리볼트 M3x10", "접시머리볼트 M3x8", "인서트 M3x5", "인서트 M3x3"

# ── 배치 기준 ─────────────────────────────────────────────
MODULE, BACKLASH, CLEARANCE = 0.8, 0.13, 0.3    # 기어 모듈, 이두께 감소, 이뿌리 여유 (이끝 틈)
CENTRE = 19.2                                   # 선기어와 별기어 축간거리
Z_GEAR = 0.8                                    # 24T/24T/72T가 맞물리는 층의 뒷면
Z_DRIVE = 9.3                                   # 36T의 뒷면
Z_PLATE = 16.8                                  # 앞 플레이트의 뒷면
Z_REAR, Z_FRONT = 31.9, 58.4                    # 뒤, 앞 프로펠러의 중심면
Z_CLAMP = 42.8                                  # 칼라 조임 나사의 높이
GEAR = dict(module=MODULE, backlash=BACKLASH, clearance=CLEARANCE, flank_points=10)


def parameters(b):
    for name, value, note in (
            ("motor_h", cfg.MOTOR_H, "모터 바닥면에서 프로펠러 안착면까지 높이 (실측해서 수정)"),
            ("bell_bore", st.BELL_BORE, "모터가 들어가는 구멍 지름 (모터 외경 + 2.4)"),
            ("base_t", cfg.BASE_T, "모터 케이지 바닥 두께"),
            ("brg_fit", cfg.BRG_FIT, "베어링 외경 자리 여유 (지름, 프린터에 맞게)"),
            ("shaft_fit", cfg.SHAFT_FIT, "지지축 외경을 줄이는 양 (지름, 6802 내경 끼움)"),
            ("pin_d", cfg.PIN_D, "별기어 핀 구멍 지름 (핀 3.0)"),
            ("ins_d", cfg.INS_D, "M3 열압입 인서트 구멍 지름")):
        b("parameters.add", name=name, expression=f"{value} mm", comment=note)


def insert_gear(b, name, **p):
    """기어를 넣고 바디 이름을 부품 이름으로 맞춘다."""
    b.flush()
    known = set(b.bodies())
    b("gear.insert", name=name, **p, **GEAR)
    b.flush()
    body = next(n for n in b.bodies() if n not in known)
    b("body.rename", body=body, name=name)
    b.activate(name)


# ── 출력 부품 ─────────────────────────────────────────────
def cage(b):
    n = CAGE
    b.component(n)
    b.cylinder("케이지 몸통", 37, "-(motor_h + base_t)", "-2 mm", "new", n)
    b.cone("45도 확대부", 37, 54, 8.5, 0, 0, -12.5, "join", n)
    b.cylinder("플랜지", 54, -4, 0, "join", n)
    x, y = pol(20.8, 60)
    b.cylinder("기둥", 10, -1, Z_PLATE, "join", n, x, y)
    b.around("기둥")
    b.cylinder("핀 받침", 4.8, -1, Z_GEAR, "join", n, CENTRE, 0)
    b.around("핀 받침")
    b.cylinder("모터 공간", "bell_bore", "-motor_h", "1 mm", "cut", n)
    b.cylinder("축 끝 여유 구멍", 10, "-(motor_h + base_t + 1 mm)", "0 mm", "cut", n)
    b.cylinder("핀 구멍", "pin_d", -6, Z_GEAR + .5, "cut", n, CENTRE, 0)
    b.around("핀 구멍")
    b.cylinder("인서트 구멍", "ins_d", Z_PLATE - 6.5, Z_PLATE + 1, "cut", n, x, y)
    b.around("인서트 구멍")
    # 볼트원 지름 16~19 mm 모터를 모두 받는 M3 장공
    b("sketch.create", plane="XY", name="모터 장공 스케치", offset="-(motor_h + base_t + 1 mm)")
    b("sketch.slot.center_to_center", p0=r4(pol(8, 45)), p1=r4(pol(9.5, 45)), width=3.4)
    b("sketch.finish")
    b("solid.extrude", sketch="모터 장공 스케치", distance="base_t + 2 mm", operation="cut", targets=[n], name="모터 장공")
    b.around("모터 장공", 4)
    # 냉각과 모터선이 지나가는 창. 아래쪽 모서리가 모터 바닥면과 같은 높이
    ux, uy, f = pol(1, 60), pol(1, 150), st.FLOOR
    b("sketch.create", plane=dict(origin=r4((10 * ux[0], 10 * ux[1], 0)), x_dir=r4((*uy, 0)), y_dir=[0, 0, 1]), name="창 스케치")
    b("sketch.line", points=[[-8, f], [8, f], [8, f + 1.5], [1.5, f + 8], [-1.5, f + 8], [-8, f + 1.5]], closed=True)
    b("sketch.finish")
    b("solid.extrude", sketch="창 스케치", distance=14, operation="cut", targets=[n], name="냉각·배선 창")
    b.around("냉각·배선 창")
    b("solid.chamfer", edges=[[18.5, 0, st.BOTTOM]], distance=0.6, name="바닥 모따기", body=n)
    b.root()


def sun(b):
    insert_gear(b, SUN, teeth=24, face_width=8, bore_diameter=5.1)
    b.cylinder("너트 포켓", 12.6, 4.5, 9, "cut", SUN)
    b.root()


def tooth_half_angles(z, x, tip_r, n=9):
    """인벌류트 이의 (반지름, 이 중심에서 잰 각도) 목록. 이뿌리에서 이끝까지."""
    alpha = math.radians(20)
    r = MODULE * z / 2
    rb = r * math.cos(alpha)
    root = r - (1 + CLEARANCE - x) * MODULE
    inv = lambda t: math.tan(t) - t
    thick = MODULE * (math.pi / 2 + 2 * x * math.tan(alpha)) - BACKLASH
    half = thick / (2 * r) + inv(alpha)
    P = [(root, half)]
    for q in np.linspace(0, math.sqrt(tip_r ** 2 - rb ** 2), n):
        rr = math.hypot(rb, q)
        P.append((rr, half - inv(math.acos(min(1, rb / rr)))))
    return P


def star(b):
    n = STAR
    insert_gear(b, n, teeth=24, face_width=7)
    b.cylinder("목", 13, 6.5, 8.0, "join", n)
    # 12T는 이뿌리가 파이지 않게 전위(+0.25)하고 이끝을 5.6에서 자른 이라 직접 그린다
    F = tooth_half_angles(12, .25, 5.6)
    at = lambda r, a: r4((r * math.cos(a), r * math.sin(a)))
    b("sketch.create", plane="XY", name="12T 치형", offset=7.5)
    for k in range(12):
        c = math.radians(15 + 30 * k)
        up, down = [at(r, c - a) for r, a in F], [at(r, c + a) for r, a in F]
        b("sketch.spline.fit_point", points=up)
        b("sketch.line", points=[up[-1], down[-1]])
        b("sketch.spline.fit_point", points=down[::-1])
        b("sketch.line", points=[down[0], at(F[0][0], c + math.radians(30) - F[0][1])])
    b("sketch.finish")
    b("solid.extrude", sketch="12T 치형", distance=7.5, operation="join", targets=[n], name="12T")
    b.cylinder("스페이서 구멍", 5.6, -1, 16, "cut", n)
    b.cylinder("683 베어링 자리", "7 mm + brg_fit", -1, 6.05, "cut", n)
    b.cylinder("조립 표시점", 1.4, 6.5, 7.5, "cut", n, 7.5, 0)
    b.root()


def drive(b):
    n, z = DRIVE, lambda v: round(v - Z_DRIVE, 4)
    insert_gear(b, n, teeth=36, face_width=6, profile_shift=-0.25)
    b.cylinder("보강 원판", 24, z(15), z(16.2), "join", n)
    b.cylinder("허브", 14, z(16), z(19.4), "join", n)
    b.cylinder("베어링 접촉면", 7.2, z(19), z(20), "join", n)
    b.cylinder("모터 너트 자리", 13.5, -1, z(12.0), "cut", n)
    b.prism("M5 볼트 머리 자리", hexagon(8.2), z(11.5), 6.4, "cut", n)
    b.cylinder("볼트 구멍", 5.1, -1, z(21), "cut", n)
    b.root()


def plate(b):
    n, z = PLATE, Z_PLATE
    b.component(n)
    b.revolve("플레이트", [(4.5, z), (27.2, z), (27.2, z + 4), (10.6, z + 4), (8.6, 22.0), (8.6, 22.3), (4.5, 22.3)], "new", n)
    b.cylinder("지지축", "15 mm - shaft_fit", 22.0, 49.5, "join", n)
    b.cylinder("지지축 안지름", 9.0, z - 1, 51, "cut", n)
    b.cylinder("앞 구동기어 허브 자리", 15, z - 1, 20, "cut", n)
    b.cylinder("685 자리 (뒤)", "11 mm + brg_fit", 19, 25, "cut", n)
    b.cylinder("685 자리 (앞)", "11 mm + brg_fit", 45, 51, "cut", n)
    b.revolve("칼라 홈", [(7.15, 41.3), (9, 41.3), (9, 43.3), (7.15, 43.3)], "cut", target=n)
    b.cylinder("핀 구멍", 3.1, z - 1, z + 2.4, "cut", n, CENTRE, 0)
    b.around("핀 구멍")
    x, y = pol(20.8, 60)
    b.cone("접시머리 자리", 3.4, 6.8, 1.7, x, y, z + 2.35, "cut", n)
    b.cylinder("M3 구멍", 3.4, z - 1, z + 5, "cut", n, x, y)
    b.around("접시머리 자리")
    b.around("M3 구멍")
    b.root()


def window(b, name, r0, r1, a0, a1, b0, b1, z, height, body):
    """원호 두 개와 직선 두 개로 된 살빼기 구멍 3개"""
    p = [list(map(float, pol(r, a))) for r, a in ((r0, a0), (r0, a1), (r1, b1), (r1, b0))]
    b("sketch.create", plane="XY", name=name + " 스케치", offset=z)
    b("sketch.arc.center_point", center=[0, 0], start=p[0], end=p[1])
    b("sketch.line", points=[p[1], p[2]])
    b("sketch.arc.center_point", center=[0, 0], start=p[3], end=p[2])
    b("sketch.line", points=[p[3], p[0]])
    b("sketch.finish")
    b("solid.extrude", sketch=name + " 스케치", distance=height, operation="cut", targets=[body], name=name)
    b.around(name)


def cup(b):
    n, z = CUP, lambda v: round(v - Z_GEAR, 4)
    insert_gear(b, n, teeth=72, face_width=7, internal=True, rim_thickness=3.16)
    b.revolve("컵 몸통", [(29.9, z(7.6)), (28.7, z(21.6)), (11, z(21.6)), (11, z(24.4)), (30, z(24.4)), (32.95, z(7.6))], "join", target=n)
    b.cylinder("6802 자리", "24 mm + brg_fit", z(20), z(26), "cut", n)
    window(b, "살빼기 창", 15.6, 26.6, -33, 33, -35, 35, z(20), 8, n)
    x, y = pol(21.5, 60)
    b.cone("접시머리 자리", 6.8, 3.4, 1.7, x, y, z(21.55), "cut", n)
    b.cylinder("M3 구멍", 3.4, z(20), z(26), "cut", n, x, y)
    b.around("접시머리 자리")
    b.around("M3 구멍")
    b.root()


def blade_slots(b, z, body, gap=0.1):
    """블레이드 뿌리가 들어가는 T자 홈 3개. gap은 한쪽 틈"""
    w, h, x0, x1, k = 5.5 + gap, 8.0 + gap, 16.35, 20.5 + gap, 1.2
    b.prism("블레이드 홈", [(x0, -h), (x1, -h), (x1, -w - k), (x1 + k, -w), (33, -w), (33, w), (x1 + k, w), (x1, w + k), (x1, h), (x0, h)],
            z, 12, "cut", body)
    b.around("블레이드 홈")


def rear_hub(b):
    n = RHUB
    b.component(n)
    b.revolve("뒤 허브 몸통", [(10.7, 24.4), (30, 24.4), (30, 35.7), (10.7, 35.7)], "new", n)
    b.cylinder("6802 자리 (뒤)", "24 mm + brg_fit", 23, 27.3, "cut", n)
    b.cylinder("6802 자리 (앞)", "24 mm + brg_fit", 31.6, 37, "cut", n)
    blade_slots(b, Z_REAR - 4, n)
    window(b, "살빼기", 16.8, 28.0, 35, 85, 33, 87, 30.4, 12, n)
    x, y = pol(21.5, 60)
    b.cylinder("컵 고정 인서트 구멍", "ins_d", 23, 29.8, "cut", n, x, y)
    b.around("컵 고정 인서트 구멍")
    b.cylinder("인서트 구멍", "ins_d", 23, 27.5, "cut", n, 25, 0)
    b.cylinder("M3 구멍", 3.3, 23, 30, "cut", n, 25, 0)
    b.around("인서트 구멍")
    b.around("M3 구멍")
    b.root()


def cover(b):
    """뒤 블레이드를 누르는 원판과, 앞 허브까지 틈을 가리는 원통 벽"""
    n = COVER
    b.component(n)
    b.revolve("커버와 페어링", [(16, 35.9), (30, 35.9), (30, 50.8), (28.2, 49.0), (28.2, 38.4), (16, 38.4)], "new", n)
    b.cylinder("M3 구멍", 3.3, 35, 39, "cut", n, 25, 0)
    b.around("M3 구멍")
    b.root()


def collar(b):
    n = COLLAR
    b.component(n)
    b.revolve("칼라 링", [(7.55, 36.6), (8.5, 36.6), (8.5, 39.1), (11.2, 39.1), (11.2, 46.5), (7.55, 46.5), (7.55, 43.15), (7.2, 42.8), (7.2, 41.8), (7.55, 41.45)], "new", n)
    b.prism("클램프 귀", [(8.3, -5.5), (14.4, -5.5), (14.4, 5.5), (8.3, 5.5)], 39.1, 7.4, "join", n)
    b.prism("머리 자리", [(8.0, 2.5), (16, 2.5), (16, 9), (8.0, 9)], 38.0, 10, "cut", n)
    b.prism("벌림 틈", [(5, -.8), (16, -.8), (16, .8), (5, .8)], 35, 13, "cut", n)
    b("solid.cylinder", diameter=3.3, height=16, base=[11.0, 8, Z_CLAMP], axis=[0, -1, 0], operation="cut", targets=[n], name="M3 구멍")
    b.prism("M3 너트 자리", [(7.7, -9), (16, -9), (16, -2.9), (7.7, -2.9)], Z_CLAMP - 2.8, 5.6, "cut", n)
    b.root()


def front_hub(b):
    n = FHUB
    b.component(n)
    b.revolve("앞 허브 몸통", [(2.55, 50.4), (28.2, 50.4), (30, 52.2), (30, 62.2), (14.6, 62.2), (14.6, 54.4), (9, 54.4), (9, 60.0), (2.55, 60.0)], "new", n)
    b.prism("M5 너트 자리", hexagon(8.15), 49.4, 4.6, "cut", n)
    blade_slots(b, Z_FRONT - 4, n)
    window(b, "살빼기", 16.8, 28.0, 35, 85, 33, 87, 49, 15, n)
    b.cylinder("인서트 구멍", "ins_d", 49, 53.8, "cut", n, 25, 0)
    b.cylinder("M3 구멍", 3.3, 49, 56, "cut", n, 25, 0)
    b.around("인서트 구멍")
    b.around("M3 구멍")
    b.root()


def spinner(b):
    """앞이 열려 있어 깊은 8 mm 소켓이 M5 너트까지 들어간다. 너트 하나로 앞 프로펠러가 통째로 빠진다."""
    n, z0, length, wall, cut = SPINNER, 62.4, 42.0, 1.2, .80
    r = lambda q: 30. * (1 - q) ** .75
    slant = lambda q: math.hypot(1, .75 * 30. / length * (1 - q) ** -.25)
    b.component(n)
    outer = [r4((r(q), z0 + q * length)) for q in np.linspace(0, cut, 10)]
    inner = [r4((r(q) - wall * slant(q), z0 + q * length)) for q in np.linspace(.0596, cut, 10)]
    top = outer[-1][1]
    b("sketch.create", plane=XZ, name="스피너 외형 단면")
    b("sketch.spline.fit_point", points=outer)
    b("sketch.line", points=[outer[-1], [0, top], [0, z0], outer[0]])
    b("sketch.finish")
    b("solid.revolve", sketch="스피너 외형 단면", axis="Z", operation="new", name="스피너 외형", body_name=n)
    b("sketch.create", plane=XZ, name="스피너 안쪽 단면")
    b("sketch.spline.fit_point", points=inner)
    b("sketch.line", points=[inner[-1], [inner[-1][0], top + 2], [0, top + 2], [0, z0 - 1], [20, z0 - 1], [20, inner[0][1]], inner[0]])
    b("sketch.finish")
    b("solid.revolve", sketch="스피너 안쪽 단면", axis="Z", operation="new", name="스피너 안쪽", body_name="tmp속")
    b.cylinder("나사 기둥", 9.4, z0 - 2, 90, "cut", "tmp속", 25, 0)
    b.around("나사 기둥")
    b("solid.combine", target=n, tools=["tmp속"], operation="cut", name="속 파내기")
    b.cylinder("M3 구멍", 3.3, z0 - 1, z0 + 4, "cut", n, 25, 0)
    b.cylinder("나사 머리 자리", 6.2, z0 + 2.5, 95, "cut", n, 25, 0)
    b.around("M3 구멍")
    b.around("나사 머리 자리")
    b.root()


def propeller_blade(b, n, side):
    """날개 단면을 이은 뒤 T자 뿌리를 붙인다. 구분 점은 앞 1개, 뒤 2개"""
    front = side == "f"
    z, sign = (Z_FRONT, 1) if front else (Z_REAR, -1)
    b.component(n)
    names = []
    for r in blade.STATIONS:
        s = f"{n[:2]} 단면 r{r:g}"
        b("sketch.create", plane=dict(origin=[r, 0, z], x_dir=[0, 1, 0], y_dir=[0, 0, 1]), name=s)
        b("sketch.spline.fit_point", points=[r4((sign * y, v)) for y, v in blade.section(r, side)], periodic=True)
        b("sketch.finish")
        names.append(dict(sketch=s))
    b("solid.loft", sections=names, name="날개", body_name=n, operation="new")
    w, h = 5.5, 8.0
    b.prism("루트", [(16.5, -h), (20.5, -h), (20.5, -w), (31, -w), (31, w), (20.5, w), (20.5, h), (16.5, h)], z - 4, 8, "join", n)
    b("solid.fillet", edges=[[20.5, -w, z], [20.5, w, z]], radius=1.0, name="루트 필렛", body=n)
    for j, y in enumerate((0,) if front else (-2.5, 2.5)):
        b.cylinder(f"구분 점 {j + 1}", 1.8, z + 3.4, z + 5, "cut", n, 18.6, y)
    b.cylinder("M3 구멍", 3.3, z - 5, z + 5, "cut", n, 25, 0)
    b.root()


def ring(b, name, bore, outside, width, z):
    b.component(name)
    b.revolve("간격링" if name == RING else name + " 형상", [(bore / 2, z), (outside / 2, z), (outside / 2, z + width), (bore / 2, z + width)], "new", name)
    b.root()


# ── 구매 부품 (간섭 검사와 부품표용으로 단순하게 그린 것) ────────────────
def purchased(b):
    f, od = st.FLOOR, cfg.MOTOR_OD
    b.component(STATOR)
    b.cylinder(STATOR + " 형상", round(od - 1.0, 3), f, f + 2.7, "new", STATOR)
    b.root()
    b.component(ROTOR)
    b.cylinder(ROTOR + " 벨", round(od - .8, 3), f + 3.2, -0.5, "new", ROTOR)
    b.cylinder("프롭 안착면", 12, -1, 0, "join", ROTOR)
    b.cylinder("M5 축", 4.9, -1, 12.5, "join", ROTOR)
    b.root()
    b.component(MOTOR_NUT)
    b.cylinder(MOTOR_NUT + " 플랜지", 11.8, 4.5, 5.7, "new", MOTOR_NUT)
    b.prism(MOTOR_NUT + " 육각", hexagon(8), 5.5, 5.5, "join", MOTOR_NUT)
    b.cylinder("M5 나사 구멍", 5.0, 4, 12, "cut", MOTOR_NUT)
    b.root()
    ring(b, B683, 3.02, 7, 3, Z_GEAR)
    ring(b, B685, 5.0, 11, 5, 20)
    ring(b, B6802, 15, 24, 5, 22.3)
    ring(b, SPACER3, 3.2, 5, 10, 6.8)
    ring(b, SPACER5, 5.3, 8, 20, 25)
    b.component(PIN)
    b.cylinder(PIN + " 형상", 3, -6, 19, "new", PIN)
    b.root()
    b.component(BOLT5)
    b.prism(BOLT5 + " 머리", hexagon(8), 14.4, 3.5, "new", BOLT5)
    b.cylinder("M5 몸통", 4.95, 17, 67.9, "join", BOLT5)
    b.root()
    for n, z, h in ((NUT5, 50, 4), (LOCKNUT5, 61, 5)):
        if n == LOCKNUT5:
            ring(b, WASHER5, 5.3, 10, 1, 60)
        b.component(n)
        b.prism(n + " 형상", hexagon(8), z, h, "new", n)
        b.cylinder("M5 나사 구멍", 5.0, z - 1, z + h + 1, "cut", n)
        b.root()
    b.component(SCREW14)
    b.cylinder(SCREW14 + " 머리", 5.5, 38.4, 41.4, "new", SCREW14, 25)
    b.cylinder("M3 몸통", 2.95, 24.4, 39, "join", SCREW14, 25)
    b.prism("육각홈", hexagon(2.5, 25), 39.9, 3, "cut", SCREW14)
    b.root()
    x, y = pol(20.8, 60)
    b.component(CSK10)
    b.cone(CSK10 + " 머리", 2.95, 6.0, 1.6, x, y, 19.15, "new", CSK10)
    b.cylinder("M3 몸통", 2.95, 10.8, 19.5, "join", CSK10, x, y)
    b.root()
    u, v = pol(21.5, 60)
    b.component(CSK8)
    b.cone(CSK8 + " 머리", 6.0, 2.95, 1.6, u, v, 21.65, "new", CSK8)
    b.cylinder("M3 몸통", 2.95, 22, 29.6, "join", CSK8, u, v)
    b.root()
    b.component(INSERT5)
    b.cylinder(INSERT5 + " 형상", 4.0, 11.8, 16.8, "new", INSERT5, x, y)
    b.cylinder("M3 나사 구멍", 3.0, 11, 18, "cut", INSERT5, x, y)
    b.root()
    b.component(INSERT3)
    b.cylinder(INSERT3 + " 형상", 4.0, 24.4, 27.2, "new", INSERT3, 25)
    b.cylinder("M3 나사 구멍", 3.0, 23, 29, "cut", INSERT3, 25)
    b.root()
    b.component(SCREW8)
    b("solid.cylinder", diameter=2.95, height=8.2, base=[11, 2.7, Z_CLAMP], axis=[0, -1, 0], operation="new", name=SCREW8 + " 몸통", body_name=SCREW8)
    b("solid.cylinder", diameter=5.5, height=3, base=[11, 2.5, Z_CLAMP], axis=[0, 1, 0], operation="join", targets=[SCREW8], name="M3 머리")
    b.root()
    b.component(NUT3)
    b("sketch.create", plane=dict(origin=[11, -2.9, Z_CLAMP], x_dir=[1, 0, 0], y_dir=[0, 0, 1]), name=NUT3 + " 스케치")
    b("sketch.line", points=[r4(q) for q in hexagon(5.5)], closed=True)
    b("sketch.finish")
    b("solid.extrude", sketch=NUT3 + " 스케치", distance=2.4, operation="new", name=NUT3 + " 형상", body_name=NUT3)
    b("solid.cylinder", diameter=3.0, height=8, base=[11, 0, Z_CLAMP], axis=[0, -1, 0], operation="cut", targets=[NUT3], name="M3 나사 구멍")
    b.root()


PRINTED = (("케이지", cage), ("선기어", sun), ("별기어", star), ("앞 구동기어", drive), ("플레이트", plate), ("링기어 컵", cup), ("뒤 허브", rear_hub),
           ("뒤 커버", cover), ("칼라", collar), ("앞 허브", front_hub), ("스피너", spinner),
           ("앞 블레이드", lambda b: propeller_blade(b, FBLADE, "f")), ("뒤 블레이드", lambda b: propeller_blade(b, RBLADE, "r")),
           ("간격링", lambda b: ring(b, RING, 15.2, 17.2, 4.3, 27.3)))


# ── 조립 ─────────────────────────────────────────────────
def move(b, occurrence, shift=None, turn=None):
    p = dict(occurrence=occurrence, space="world")
    if shift:
        p["translate"] = r4(shift)
    if turn is not None:
        p.update(axis=[0, 0, 1], angle=f"{turn} deg", origin=[0, 0, 0])
    b("occurrence.move", **p)


def copy(b, name, k, shift=None, turn=None):
    b("occurrence.copy", component=name)
    if shift:
        move(b, f"{name}:{k}", shift)
    if turn:
        move(b, f"{name}:{k}", None, turn)


def assemble(b):
    third = (120, 240)
    move(b, SUN + ":1", None, 7.5)
    move(b, STAR + ":1", (CENTRE, 0, Z_GEAR))
    move(b, DRIVE + ":1", (0, 0, Z_DRIVE))
    move(b, CUP + ":1", (0, 0, Z_GEAR))
    for n in (STAR, FBLADE, RBLADE):
        for k, a in enumerate(third):
            copy(b, n, k + 2, None, a)
    for n in (PIN, SPACER3, B683):
        move(b, n + ":1", (CENTRE, 0, 0))
        for k, a in enumerate(third):
            copy(b, n, k + 2, None, a)
    for k, a in enumerate((0,) + third):
        copy(b, B683, k + 4, (0, 0, 3), a)
    copy(b, B685, 2, (0, 0, 25))
    copy(b, B6802, 2, (0, 0, 9.3))
    for n in (SCREW14, INSERT3):            # 뒤 커버 3개, 스피너 3개
        for k, a in enumerate(third):
            copy(b, n, k + 2, None, a)
        for k, a in enumerate((0,) + third):
            copy(b, n, k + 4, (0, 0, Z_FRONT - Z_REAR), a)
    for n in (CSK10, INSERT5, CSK8):
        for k, a in enumerate(third):
            copy(b, n, k + 2, None, a)
    (x0, y0), (x1, y1) = pol(20.8, 60), pol(21.5, 60)
    for k, a in enumerate((0,) + third):    # 뒤 허브의 인서트
        copy(b, INSERT5, k + 4, (x1 - x0, y1 - y0, 12.6), a)


def colors(b):
    paint = lambda names, c: b("appearance.assign", components=names, color=c)
    paint([CAGE, PLATE, COLLAR, RING], "#8a94a3")
    paint([SUN, DRIVE, FHUB, SPINNER, FBLADE], "#f28c28")
    paint([CUP, RHUB, COVER, RBLADE], "#2f7fd1")
    paint([STAR], "#f2c230")
    paint([STATOR, ROTOR], "#3a3f47")
    paint([INSERT3, INSERT5], "#c9a227")
    paint([B683, B685, B6802, SPACER3, SPACER5, PIN, BOLT5, NUT5, WASHER5, LOCKNUT5, MOTOR_NUT, SCREW14, CSK10, CSK8, SCREW8, NUT3], "#c9ced6")


def joints(b):
    """함께 도는 부품끼리 묶고 회전 조인트와 기어비를 건다. 모터 하나를 돌리면 전체가 따라 돈다."""
    P = lambda n, ks=(1,): [f"{n}:{k}" for k in ks]
    a, z = (1, 2, 3), (4, 5, 6)
    fixed = (P(CAGE) + P(PLATE) + P(COLLAR) + P(RING) + P(STATOR) + P(PIN, a) + P(SPACER3, a) + P(CSK10, a) + P(INSERT5, a)
             + P(SCREW8) + P(NUT3) + P(B685, (1, 2)) + P(B6802, (1, 2)))
    rotor = P(ROTOR) + P(MOTOR_NUT) + P(SUN)
    front = P(DRIVE) + P(BOLT5) + P(SPACER5) + P(NUT5) + P(WASHER5) + P(LOCKNUT5) + P(FHUB) + P(SPINNER) + P(FBLADE, a) + P(SCREW14, z) + P(INSERT3, z)
    rear = P(CUP) + P(RHUB) + P(COVER) + P(CSK8, a) + P(INSERT5, z) + P(RBLADE, a) + P(SCREW14, a) + P(INSERT3, a)
    c = CAGE + ":1"
    b("occurrence.ground", occurrence=c, grounded=True)
    for g in (fixed, rotor, front, rear):
        b("joint.rigid_group", occurrences=g)
    for k in a:
        b("joint.rigid_group", occurrences=[f"{STAR}:{k}", f"{B683}:{k}", f"{B683}:{k + 3}"])

    def turn(name, occurrence, x, y, height):
        b("joint.as_built", type="revolute", a=c, b=occurrence, at=dict(occurrence=c, point=r4((x, y, height)), z=[0, 0, 1]), name=name)

    turn("모터 회전", rotor[0], 0, 0, 0)
    turn("앞 프로펠러", front[0], 0, 0, 60)
    turn("뒤 프로펠러", rear[0], 0, 0, 30)
    for k in a:
        turn(f"별기어 {k}", f"{STAR}:{k}", *pol(CENTRE, 120 * (k - 1)), 5)
    for k in a:
        b("joint.gear", a="모터 회전", b=f"별기어 {k}", ra=24, rb=24)
    b("joint.gear", a="모터 회전", b="앞 프로펠러", ra=24, rb=72, internal=True)
    b("joint.gear", a="모터 회전", b="뒤 프로펠러", ra=24, rb=72)
    b("motion.study", name="이빨 맞물림 (모터 30도)", steps=40, keys=[dict(joint="모터 회전", points=[[0, 0], [40, 30]])])
    b("motion.study", name="회전 (모터 3바퀴 = 프로펠러 1바퀴)", steps=120, keys=[dict(joint="모터 회전", points=[[0, 0], [120, 1080]])])


def explode(b):
    """분해도: 부품마다 위로 옮길 거리. 순서가 곧 조립 순서"""
    moves = []

    def lift(n, ks, dz, out=0, y=None):
        for i, k in enumerate(ks):
            x, v = pol(out, 120 * i) if out else (0, 0)
            moves.append(dict(occurrence=f"{n}:{k}", translate=r4((x, v if y is None else y, dz))))

    one, a, z = (1,), (1, 2, 3), (4, 5, 6)
    for n, ks, dz, *rest in (
            (STATOR, one, 48), (ROTOR, one, 48), (INSERT5, a, 14), (PIN, a, 30), (SUN, one, 76), (MOTOR_NUT, one, 88), (B683, a, 90), (B683, z, 93),
            (STAR, a, 108), (SPACER3, a, 128), (BOLT5, one, 128), (DRIVE, one, 158), (B685, one, 166), (PLATE, one, 188), (CSK10, a, 220),
            (SPACER5, one, 220), (B685, (2,), 226), (NUT5, one, 232), (CSK8, a, 256), (CUP, one, 286), (B6802, one, 306), (INSERT5, z, 310), (INSERT3, a, 310),
            (RHUB, one, 324), (RING, one, 344), (B6802, (2,), 352), (RBLADE, a, 342, 34), (COVER, one, 370), (SCREW14, a, 402),
            (COLLAR, one, 418), (SCREW8, one, 418, 0, 14), (NUT3, one, 418, 0, -14), (INSERT3, z, 420), (FHUB, one, 436), (FBLADE, a, 450, 38),
            (WASHER5, one, 462), (LOCKNUT5, one, 468), (SPINNER, one, 486), (SCREW14, z, 528)):
        lift(n, ks, dz, *rest)
    b("explode.create", name="분해도", moves=moves)


BED_FACES = {                               # 출력할 때 베드에 놓는 면 위의 점
    CAGE: (16, 2, st.BOTTOM), SUN: (7, 0, 0), STAR: (25.2, 0, .8), DRIVE: (10, 0, 9.3), PLATE: (24, 0, 16.8), CUP: (14.4, 25.0, 24.4), RHUB: (28.5, 3, 24.4),
    COVER: (20, 5, 35.9), COLLAR: (-9.5, 0, 46.5), FHUB: (20, 5, 50.4), SPINNER: (22, 0, 62.4), FBLADE: (18.5, 0, 54.4), RBLADE: (18.5, 0, 27.9),
    RING: (8.1, 0, 27.3), SPACER3: (21.25, 0, 6.8), SPACER5: (3.3, 0, 25)}
