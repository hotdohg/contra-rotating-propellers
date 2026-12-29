"""출력 부품 도면 (1~16번). 함수 하나가 시트 한 장이다. 숫자 좌표는 parts.py의 치수와 같아야 면을 찾을 수 있다."""
import math

import trimesh
import numpy as np

import blade
import config as cfg
import parts
import settings as st
from .drawlib import FRONT, REAR, pol

STRUCTURE = "0.4 노즐, 0.2층, 벽 3겹, 채움 25%"
GEARS = "0.2 노즐, 0.1층, 채움 100%"
BLADES = "0.4 노즐, 0.12층, 채움 100%, 서포트"

# 끼움 여유가 들어간 반지름
BORE = st.BELL_BORE / 2
R683, R685, R6802 = (7 + cfg.BRG_FIT) / 2, (11 + cfg.BRG_FIT) / 2, (24 + cfg.BRG_FIT) / 2
SHAFT, PIN, INSERT = (15 - cfg.SHAFT_FIT) / 2, cfg.PIN_D / 2, cfg.INS_D / 2


def cage(D):
    p = D.part(1)
    S = D.sheet("01 모터 케이지", "01", prt=STRUCTURE)
    F = S.view(FRONT, "2:1", (76, 192), [p]).centre_marks()
    V = F.section(33, (206, 192)).centre_marks()
    R = S.view(REAR, "2:1", (332, 192), [p]).centre_marks()
    S.view("iso", "1:1", (56, 74), [p])
    V.diameter(p, 5.0, st.BOTTOM + 2, (V.x1 + 8, V.Y(0)))
    V.diameter(p, 18.5, -18, (V.x1 + 16, V.Y(0)))
    V.diameter(p, 27., -2, (V.x1 + 24, V.Y(0)))
    V.diameter(p, BORE, -10, (V.x0 - 9, V.Y(0)), "{value} (모터 외경 + 2.4)")
    y = V.y0 - 9
    V.between(p.plane(st.BOTTOM), p.plane(st.FLOOR), (V.X((st.BOTTOM + st.FLOOR) / 2), y))
    V.between(p.plane(st.FLOOR), p.plane(0), (V.X(st.FLOOR / 2), y), "{value} (모터 높이)")
    V.between(p.plane(0), p.plane(16.8), (V.X(8.4), y))
    V.between(p.plane(st.BOTTOM), p.plane(16.8), (V.X(-3), y - 9))
    V.between(p.plane(-6.0, near=(19.2, 0, -6)), p.plane(.8, near=(19.2, 0, .8)), (V.X(-2.6), V.y1 + 9))
    post = pol(20.8, 60)
    F.hole(p.circle(5, 16.8, *post), (F.x0 + 3, F.y1 + 4), "3× {value}")
    F.hole(p.circle(INSERT, 16.8, *post), (F.x0 + 20, F.y1 + 22), "3× {value} 깊이 6.5 (인서트 M3×5)")
    F.hole(p.circle(PIN, .8, 19.2, 0), (F.x1 - 4, F.y1 + 6), "3× {value} 깊이 6.8 (핀 Ø3)")
    bore = p.centre(BORE, 0)
    F.distance(p.centre(PIN, .8, 19.2, 0), bore, (F.x1 + 9, F.cy + 20))
    F.distance(p.centre(INSERT, 16.8, -20.8, 0), bore, (F.x1 + 9, F.cy - 20))
    R.leader(p.edge((*pol(9.5 + 1.7, 45), st.BOTTOM)), (R.x1 - 32, R.y1 + 7), "4× 장공 폭 3.4, 중심 R8~R9.5\n(M3, 볼트원 지름 16~19)")
    R.leader(p.edge((-18.4, 0, st.FLOOR)), (R.x0 - 2, R.y0 - 8), "창 3곳 (냉각, 배선)")
    S.notes(118, 108, ["모터 높이와 구멍 지름은 모터를 실측한 뒤 모델 변수", " motor_h, bell_bore로 맞출 것.",
                       "플랜지 두께 4, 뒤쪽은 45° 경사 (서포트 불필요).", "핀 구멍은 핀이 손으로 눌러 들어가는 정도로 맞출 것.",
                       "장공이 있는 바닥 면을 베드에 놓고 출력할 것."])


def sun(D):
    p = D.part(2)
    S = D.sheet("02 선기어 24T", "02", prt=GEARS, scale="4:1")
    F = S.view(FRONT, "4:1", (82, 188), [p]).centre_marks()
    V = F.section(13, (196, 188)).centre_marks()
    S.view("iso", "2:1", (62, 78), [p])
    V.diameter(p, 2.55, 2, (V.x1 + 9, V.Y(0)), "{value} (모터 축 M5)")
    V.diameter(p, 6.3, 6, (V.x0 - 9, V.Y(0)), "{value} (너트 자리)")
    V.between(p.plane(0), p.plane(8.0), (V.X(4), V.y0 - 9))
    V.between(p.plane(4.5), p.plane(8.0), (V.X(6), V.y1 + 9))
    S.gear_table(300, 262, [dict(h="24T", z="24", x="0", d="19.2", da="20.8", df="17.12", b="8", mate="별기어 24T")])
    S.notes(130, 108, ["너트 자리 반대쪽 평평한 면을 베드에 놓고 출력할 것.", "모터의 프로펠러 안착면에 얹고 모터에 딸린 M5 너트로 조일 것.",
                       "이두께 감소는 백래시용이며 피치원에서 잰 값."])


def star(D):
    p, x = D.part(3), 19.2
    S = D.sheet("03 별기어 24T-12T", "03", qty="3", prt=GEARS, scale="4:1")
    F = S.view(FRONT, "4:1", (66, 192), [p]).centre_marks()
    V = F.section(13, (180, 192), y=x).centre_marks()
    S.view("iso", "2:1", (56, 78), [p])
    V.diameter(p, R683, 3.8, (V.x1 + 9, V.Y(x)), "{value} (683ZZ)", x=x)
    V.diameter(p, 2.8, 12, (V.x0 - 9, V.Y(x)), x=x)
    V.diameter(p, 6.5, 8.3, (V.x0 - 18, V.Y(x)), x=x)
    y = V.y0 - 9
    V.between(p.plane(.8), p.plane(7.8), (V.X(4.3), y))
    V.between(p.plane(.8), p.plane(15.8), (V.X(8), y - 9))
    V.between(p.plane(8.8), p.plane(15.8), (V.X(12.3), y))
    V.between(p.plane(.8), p.plane(6.85), (V.X(3.8), V.y1 + 9))
    F.hole(p.circle(.7, 7.8, 26.7, 0), (F.x1 + 4, F.y1 + 7), "{value} 깊이 0.5 (조립 표시점)")
    S.gear_table(262, 262, [dict(h="24T", z="24", x="0", d="19.2", da="20.8", df="17.12", b="7", mate="선기어, 링기어"),
                            dict(h="12T", z="12", x="+0.25", d="9.6", da="11.2", df="7.92", b="7", mate="앞 구동기어")])
    S.notes(118, 108, ["3개 모두 같은 부품. 조립할 때 표시점 3개를 모두 바깥으로 향하게 할 것.", "표시점 방향에서 24T는 이, 12T는 이 홈이 중심에 온다.",
                       "24T 면을 베드에 놓고 출력할 것.", "683ZZ 2개를 밀어 넣고 스페이서(15번)로 누를 것."])


def drive(D):
    p = D.part(4)
    S = D.sheet("04 앞 구동기어 36T", "04", prt=GEARS, scale="3:1")
    F = S.view(FRONT, "3:1", (64, 198), [p]).centre_marks()
    V = F.section(18, (168, 198)).centre_marks()
    R = S.view(REAR, "3:1", (262, 198), [p]).centre_marks()
    S.view("iso", "2:1", (56, 78), [p])
    V.diameter(p, 3.6, 19.7, (V.x0 - 7, V.Y(0)))
    V.diameter(p, 7., 18.4, (V.x0 - 15, V.Y(0)))
    V.diameter(p, 12., 15.8, (V.x0 - 23, V.Y(0)))
    V.diameter(p, 6.75, 10.5, (V.x1 + 9, V.Y(0)))
    for i, z in enumerate((15.3, 16.2, 19.4, 20.)):
        V.between(p.plane(9.3), p.plane(z), (V.X((9.3 + z) / 2), V.y0 - 8 - 7.5 * i))
    V.between(p.plane(9.3), p.plane(12.), (V.X(10.6), V.y1 + 8))
    V.between(p.plane(9.3), p.plane(17.9), (V.X(13.6), V.y1 + 17))
    R.between(*p.hexagon(8.2), (R.cx, R.y0 - 9), "육각 {value} (볼트 머리 8)")
    R.hole(p.circle(2.55, 17.9), (R.x1 + 2, R.y1 + 5), "{value} (볼트 M5)")
    S.gear_table(330, 262, [dict(h="36T", z="36", x="-0.25", d="28.8", da="30.0", df="26.32", b="6", mate="별기어 12T")])
    S.notes(118, 108, ["이빨 쪽 평평한 면을 베드에 놓고 출력할 것.", "M5×50 볼트(23번) 머리를 뒤에서 육각 자리에 넣을 것.",
                       " 이 볼트가 앞 프로펠러 축이 된다.", "Ø7.2 턱은 685ZZ 안쪽 고리에만 닿는 면."])


def plate(D):
    p = D.part(5)
    S = D.sheet("05 지지축 플레이트", "05", prt=STRUCTURE)
    F = S.view(FRONT, "2:1", (78, 206), [p]).centre_marks()
    V = F.section(32, (226, 206)).centre_marks()
    S.view("iso", "1:1", (58, 86), [p])
    R = S.view(REAR, "1:1", (364, 226), [p]).centre_marks()
    V.diameter(p, R685, 47, (V.x0 - 8, V.Y(0)), "{value} (685ZZ)")
    V.diameter(p, SHAFT, 46.4, (V.x0 - 17, V.Y(0)), "{value} (6802ZZ 끼움)")
    V.diameter(p, 7.15, 42.3, (V.x0 - 26, V.Y(0)), "{value} (칼라 홈)")
    V.diameter(p, 4.5, 35, (V.x1 + 8, V.Y(0)))
    V.diameter(p, R685, 22.5, (V.x1 + 16, V.Y(0)), "{value} (685ZZ)")
    V.diameter(p, 7.5, 18.4, (V.x1 + 24, V.Y(0)))
    V.diameter(p, 8.6, 22.15, (V.x1 + 32, V.Y(0)))
    V.diameter(p, 27.2, 18.8, (V.x1 + 40, V.Y(0)))
    y, top = V.y0 - 8, V.Y(7.5) + 9
    V.between(p.plane(16.8), p.plane(20.8), (V.X(18.8), y))
    V.between(p.plane(20.8), p.plane(22.3), text=(V.X(28), y - 8 + 2.1))
    V.between(p.plane(20.), p.plane(25.), text=(V.X(29), y - 16 + 2.1))
    V.between(p.plane(16.8), p.plane(49.5), (V.X(33), y - 24))
    V.between(p.plane(43.3), p.plane(49.5), (V.X(46.4), top))
    V.between(p.plane(41.3), p.plane(43.3), (V.X(42.3), top + 9))
    V.between(p.plane(45.), p.plane(49.5), (V.X(47), V.Y(-7.5) - 9))
    V.between(p.plane(16.8), p.plane(20.), (V.X(18), V.y1 + 8))
    screw = pol(20.8, 60)
    F.hole(p.circle(1.7, 16.8, *screw), (F.x0 + 4, F.y1 + 4), "3× {value} 관통")
    F.hole(p.circle(3.35, 20.8, *screw), (F.x0 + 18, F.y1 + 20), "3× {value} 접시머리 자리 90°")
    F.distance(p.centre(1.7, 16.8, -20.8, 0), p.centre(4.5, 45.), (F.x1 + 9, F.cy - 20))
    R.hole(p.circle(1.55, 16.8, 19.2, 0), (R.x1 - 6, R.y1 + 8), "3× {value} 깊이 2.4 (핀 Ø3)")
    R.distance(p.centre(1.55, 16.8, 19.2, 0), p.centre(7.5, 16.8), (R.x0 - 8, R.cy + 9))
    S.notes(118, 96, [f"Ø{2 * SHAFT:g}는 6802ZZ 안쪽 고리에 끼우는 자리.", " 빡빡하면 모델 변수 shaft_fit을 키울 것.",
                      "685ZZ 자리 2곳은 눌러 끼움. 헐거우면 brg_fit을 줄일 것.", "넓은 면을 베드에 놓고 축을 세워 출력할 것."])


def cup(D):
    p = D.part(6)
    S = D.sheet("06 링기어 컵 72T", "06", prt=STRUCTURE)
    R = S.view(REAR, "2:1", (262, 196), [p]).centre_marks()
    V = R.section(38, (143, 196), arrows="right").centre_marks()
    F = S.view(FRONT, "1:1", (56, 202), [p]).centre_marks()
    S.view("iso", "1:1", (60, 86), [p])
    V.diameter(p, 33., 4, (V.x0 - 8, V.Y(0)))
    V.diameter(p, R6802, 23, (V.x1 + 9, V.Y(0)), "{value} (6802ZZ)")
    y = V.y0 - 8
    V.between(p.plane(.8), p.plane(7.8), (V.X(4), y))
    V.between(p.plane(.8), p.plane(21.6), (V.X(11), y - 8))
    V.between(p.plane(.8), p.plane(24.4), (V.X(12), y - 16))
    V.between(p.plane(21.6), p.plane(24.4), (V.X(23), V.y1 + 8))
    F.hole(p.circle(1.7, 24.4, *pol(21.5, 60)), (F.x0 + 2, F.y1 + 16), "3× {value} 관통")
    F.distance(p.centre(1.7, 24.4, -21.5, 0), p.centre(R6802, 24.4), (F.x0 - 6, F.cy - 11))
    F.hole(p.circle(30, 24.4), (F.x1 + 1, F.y1 + 6))
    R.hole(p.circle(3.35, 21.6, *pol(21.5, 60)), (R.x1 + 3, R.y1 + 4), "3× {value} 접시머리 자리 90°")
    S.gear_table(346, 232, [dict(h="72T 내치", z="72", x="0", d="57.6", da="56.0", df="59.68", b="7", mate="별기어 24T")])
    S.notes(128, 98, [f"Ø{2 * R6802:g}은 뒤 허브(07)의 자리와 이어져 6802ZZ 1개를 함께 잡는다.", "접시머리볼트 M3×8 3개를 안쪽에서 넣어 뒤 허브에 조일 것.",
                      "베어링 쪽 바닥 면을 베드에 놓고 출력할 것 (서포트 불필요)."])


def blade_slot_sizes(F, p, z, top):
    """앞모습에서 T자 홈 크기. z는 허브 앞면, top은 중심으로 삼을 원 (반지름, z)"""
    side = lambda y, x: p.plane(y, near=(x, y, z - 3), axis=1)
    F.between(side(-5.6, 26), side(5.6, 26), (F.cx, F.y1 + 13))
    F.between(side(-8.1, 18.5), side(8.1, 18.5), (F.cx, F.y1 + 21))
    F.distance(p.corner((16.35, -8.1, z)), p.centre(*top), (F.x1 + 8, F.cy + 12))
    F.distance(p.corner((20.6, -8.1, z)), p.centre(*top), (F.x1 + 16, F.cy + 12))


def rear_hub(D):
    p = D.part(7)
    S = D.sheet("07 뒤 허브", "07", prt=STRUCTURE)
    F = S.view(FRONT, "2:1", (80, 194), [p]).centre_marks()
    V = F.section(33, (206, 194)).centre_marks()
    R = S.view(REAR, "2:1", (322, 194), [p]).centre_marks()
    S.view("iso", "1:1", (56, 82), [p])
    V.diameter(p, R6802, 33.6, (V.x0 - 8, V.Y(0)), "{value} (6802ZZ)")
    V.diameter(p, 10.7, 29.5, (V.x0 - 17, V.Y(0)))
    V.diameter(p, 30., 26, (V.x0 - 26, V.Y(0)))
    V.diameter(p, R6802, 25.8, (V.x1 + 9, V.Y(0)), "{value} (6802ZZ)")
    y = V.y0 - 8
    V.between(p.plane(24.4), p.plane(27.3), (V.X(25.8), y))
    V.between(p.plane(31.6), p.plane(35.7), (V.X(33.6), y - 8))
    V.between(p.plane(30.4, near=(-22, 0, 30.4)), p.plane(35.7), (V.X(33), y - 16))
    V.between(p.plane(24.4), p.plane(35.7), (V.X(30), y - 24))
    V.between(p.plane(27.9, near=(25, 0, 27.9)), p.plane(35.7), (V.X(31.8), V.y1 + 8))
    blade_slot_sizes(F, p, 35.7, (R6802, 35.7))
    F.hole(p.circle(1.65, 27.9, 25, 0), (F.x0 + 12, F.y1 + 7), "3× {value} 관통")
    R.hole(p.circle(INSERT, 24.4, *pol(21.5, 60)), (R.x1 - 16, R.y1 + 16), "3× {value} 깊이 5.4 (인서트 M3×5)")
    R.hole(p.circle(INSERT, 24.4, 25, 0), (R.x0 + 18, R.y1 + 8), "3× {value} 깊이 3.1 (인서트 M3×3)")
    R.distance(p.centre(INSERT, 24.4, 25, 0), p.centre(R6802, 24.4), (R.x1 + 8, R.cy + 25))
    R.distance(p.centre(INSERT, 24.4, -21.5, 0), p.centre(R6802, 24.4), (R.x1 + 8, R.cy - 22))
    S.notes(118, 92, ["T자 홈 3곳에 뒤 블레이드(점 2개)를 앞에서 밀어 넣는다. 한쪽 틈 0.1.", "살빼기 3곳은 R16.8~R28, 50° 범위.",
                      "6802ZZ 자리 2곳 사이에 간격링(14번)을 넣을 것.", "인서트 구멍 쪽 평평한 면을 베드에 놓고 출력할 것."])


def cover(D):
    p = D.part(8)
    S = D.sheet("08 뒤 커버 (페어링)", "08", prt=STRUCTURE)
    F = S.view(FRONT, "2:1", (82, 192), [p]).centre_marks()
    V = F.section(35, (214, 192)).centre_marks()
    S.view("iso", "3:2", (330, 196), [p])
    V.diameter(p, 28.2, 44, (V.x0 - 9, V.Y(0)))
    V.diameter(p, 16., 37, (V.x1 + 9, V.Y(0)))
    V.diameter(p, 30., 42, (V.x1 + 18, V.Y(0)))
    V.dimension(dict(overall=dict(body=p.name, path=[p.occ], direction="horizontal")), (V.X(43), V.y0 - 17))
    V.between(p.plane(35.9), p.plane(38.4), (V.X(37), V.y0 - 8))
    F.hole(p.circle(1.65, 38.4, 25, 0), (F.x0 + 12, F.y1 + 9), "3× {value} 관통")
    F.distance(p.centre(1.65, 38.4, 25, 0), p.centre(16, 38.4), (F.x1 + 9, F.cy + 25))
    V.leader(p.point((30 * math.cos(.06), 30 * math.sin(.06), 50.8)), (V.x0 - 50, V.y1 + 7), "끝 45° (앞 허브와 1.4 간격)", exact=True)
    S.notes(118, 104, ["벽 두께 1.8. 앞 허브(10)와의 틈을 가리는 원통 벽이 붙은 커버.", "렌치볼트 M3×14 3개로 뒤 블레이드와 함께 뒤 허브에 조일 것.",
                       "벽이 위로 오게, 원판 면을 베드에 놓고 출력할 것."])


def collar(D):
    p = D.part(9)
    S = D.sheet("09 칼라", "09", prt=STRUCTURE, scale="4:1")
    F = S.view(FRONT, "4:1", (82, 192), [p])
    V = F.section(17, (196, 192))
    W = F.section(16, (290, 214)).edit(line=dict(kind="full", points=[[-15., 11.], [15., 11.]], arrows="left"))     # 조임 나사를 지나는 단면
    R = S.view(REAR, "2:1", (368, 204), [p])
    S.view("iso", "2:1", (58, 78), [p])
    F.hole(p.circle(7.55, 46.5), (F.x0 - 2, F.y0 + 4), "{value} (지지축)")
    F.hole(p.circle(11.2, 46.5), (F.x1 + 4, F.y0 + 6))
    R.hole(p.circle(8.5, 36.6), (R.x0 + 2, R.y0 - 8))
    R.hole(p.circle(7.2, 41.8), (R.x1 - 2, R.y0 - 8), "{value} (안쪽 턱)")
    V.between(p.plane(36.6), p.plane(39.1, near=(-10, 0, 39.1)), (V.X(38), V.y0 - 8))
    V.between(p.plane(36.6), p.plane(46.5), (V.X(41), V.y0 - 17))
    side = lambda y, z=None: p.plane(y, near=(12, y, z) if z else None, axis=1)
    F.between(side(-.8, 42), side(.8, 42), (F.cx, F.y1 + 15))
    F.between(side(-2.9), side(2.5), (F.cx, F.y1 + 23))
    F.between(side(-5.5, 46), side(2.5), (F.cx, F.y1 + 31))
    F.distance(p.corner((14.4, 2.5, 46.5)), p.centre(7.55, 46.5), (F.x1 + 9, F.cy + 20))
    screw = p.face(lambda f: f.get("cylinder") and abs(f["cylinder"]["radius"] - 1.65) < .01, (11, 1.6, 42.8))
    W.dimension(dict(cylinder=dict(face=screw)), (W.x0 - 9, W.cy))
    W.between(p.plane(40.), p.plane(45.6), (W.x1 + 14, W.cy), "{value} (너트 5.5)")
    rim = min((e for e in p.edges if abs(e["length"] - 2 * math.pi * 1.65) < .05), key=lambda e: -e["mid"][1])
    V.distance(p.centre(7.55, 46.5), dict(centre=dict(body=p.name, index=rim["index"]), path=[p.occ]), (V.x0 - 9, V.Y(6)))
    S.notes(118, 104, ["지지축(05) 홈에 안쪽 턱(45°)이 걸리게 끼우고 M3×8 렌치볼트와 M3 너트로 조일 것.",
                       "너트는 홈에 옆에서 밀어 넣고, 볼트는 2.5mm L렌치로 조인다.", "큰 지름 쪽 면을 베드에 놓고 출력할 것."])


def front_hub(D):
    p = D.part(10)
    S = D.sheet("10 앞 허브", "10", prt=STRUCTURE)
    F = S.view(FRONT, "2:1", (80, 194), [p]).centre_marks()
    V = F.section(33, (206, 194)).centre_marks()
    R = S.view(REAR, "2:1", (322, 194), [p]).centre_marks()
    S.view("iso", "1:1", (56, 82), [p])
    V.diameter(p, 2.55, 58, (V.x1 + 9, V.Y(0)), "{value} (볼트 M5)")
    V.diameter(p, 9., 57, (V.x0 - 8, V.Y(0)))
    V.diameter(p, 14.6, 58, (V.x0 - 17, V.Y(0)))
    V.diameter(p, 30., 53, (V.x1 + 18, V.Y(0)))
    y = V.y0 - 8
    V.between(p.plane(50.4), p.plane(54.0), (V.X(52), y))
    V.between(p.plane(50.4), p.plane(54.4, near=(-12, 0, 54.4)), (V.X(52.4), y - 8))
    V.between(p.plane(50.4), p.plane(60.0), (V.X(55), y - 16))
    V.between(p.plane(50.4), p.plane(62.2), (V.X(56), y - 24))
    V.between(p.plane(54.4, near=(25, 0, 54.4)), p.plane(62.2), (V.X(58), V.y1 + 8))
    blade_slot_sizes(F, p, 62.2, (9., 60.))
    F.hole(p.circle(1.65, 54.4, 25, 0), (F.x0 + 12, F.y1 + 7), "3× {value} 관통")
    R.between(*p.hexagon(8.15), (R.cx, R.y0 - 9), "육각 {value} 깊이 3.6 (M5 너트 8)")
    R.hole(p.circle(INSERT, 50.4, 25, 0), (R.x0 + 18, R.y1 + 8), "3× {value} 깊이 3.4 (인서트 M3×3)")
    R.distance(p.centre(INSERT, 50.4, 25, 0), p.centre(2.55, 54.0), (R.x1 + 8, R.cy + 25))
    V.leader(p.point((30 * math.cos(.06), 30 * math.sin(.06), 52.2)), (V.x1 + 10, V.y1 + 8), "1.8 × 45°", exact=True)
    S.notes(118, 92, ["T자 홈 3곳에 앞 블레이드(점 1개)를 앞에서 밀어 넣는다. 한쪽 틈 0.1.", "살빼기 3곳은 R16.8~R28, 50° 범위이며 관통.",
                      "육각 자리에 24번 너트가 들어가 볼트와 허브가 함께 돈다.", "육각 자리 쪽 평평한 면을 베드에 놓고 출력할 것."])


def spinner(D):
    p = D.part(11)
    S = D.sheet("11 스피너", "11", prt=STRUCTURE)
    F = S.view(FRONT, "2:1", (80, 194), [p]).centre_marks()
    V = F.section(33, (212, 194)).centre_marks()
    R = S.view(REAR, "2:1", (336, 194), [p]).centre_marks()
    S.view("iso", "1:1", (56, 82), [p])
    V.between(p.plane(62.4), p.plane(64.9), (V.X(63.6), V.y0 - 8))
    V.between(p.plane(62.4), p.plane(96.), (V.X(80), V.y0 - 17))
    V.diameter(p, 20., 63.6, (V.x1 + 9, V.Y(0)))
    F.hole(p.circle(8.97, 96.), (F.x0 + 4, F.y1 + 4), decimals=1)
    F.hole(p.circle(7.43, 96.), (F.x1 - 4, F.y1 + 16), "{value} (8mm 소켓 통과)", decimals=1)
    F.hole(p.circle(1.65, 64.9, 25, 0), (F.x0 + 16, F.y1 + 17), "3× {value} 관통")
    F.distance(p.centre(1.65, 64.9, 25, 0), p.centre(8.97, 96.), (F.x1 + 8, F.cy + 25))
    R.hole(p.circle(30., 62.4), (R.x1 - 2, R.y1 + 4))
    S.notes(118, 104, ["바깥 곡면은 R = 30 × (1 - z/42)^0.75, z는 밑면에서 잰 높이 (0~33.6).", "벽 두께 1.2. 나사 기둥 3곳은 Ø9.4, 볼트 머리 자리 Ø6.2.",
                       "앞쪽 구멍으로 깊은 8mm 소켓을 넣어 M5 나일론너트(26번)를 푼다.", "밑면을 베드에 놓고 출력할 것 (서포트 불필요)."])


def measure_blade(r):
    """앞 블레이드 메시를 반지름 r에서 잘라 시위와 두께를 잰다 (mm)."""
    import json
    index = json.loads((st.STL / "index.json").read_text(encoding="utf-8"))
    cut = trimesh.load(st.STL / index[parts.FBLADE]).section(plane_origin=[r, 0, 0], plane_normal=[1, 0, 0])
    P = np.asarray(max(cut.discrete, key=len))[:, 1:]
    far = ((P[:, None] - P[None]) ** 2).sum(-1)
    i, j = np.unravel_index(far.argmax(), far.shape)
    chord = float(np.sqrt(far[i, j]))
    u = (P[i] - P[j]) / chord
    along, up = P @ u, P @ np.array([-u[1], u[0]])
    thick = 0.
    for x in np.linspace(along.min() + .02 * chord, along.max() - .02 * chord, 200):
        a, b = along[:-1] - x, along[1:] - x
        k = np.where(a * b < 0)[0]
        y = up[k] + a[k] / (a[k] - b[k]) * (up[k + 1] - up[k])
        if len(y) >= 2:
            thick = max(thick, float(np.ptp(y)))
    return chord, thick


def blades(D):
    f, r = D.part(12), D.part(13)
    R, pitch = st.RADIUS, D.blade["pitch_in"]
    S = D.sheet("12 앞 블레이드 · 13 뒤 블레이드", "12", qty="각 3", prt=BLADES, scale="1:1")
    plan, side, x = dict(direction=[0, 0, -1], up=[0, 1, 0]), dict(direction=[0, 1, 0], up=[0, 0, 1]), 92
    A, B = S.view(plan, "1:1", (x, 260), [f]), S.view(side, "1:1", (x, 234), [f])
    G = S.view(plan, "1:1", (x, 194), [r])
    S.view(side, "1:1", (x, 168), [r])
    S.note(58, A.y1 + 4, "12 앞 블레이드 (점 1개), 앞에서 본 모습과 옆모습")
    S.note(58, G.y1 + 4, "13 뒤 블레이드 (점 2개), 앞에서 본 모습과 옆모습")
    B.between(f.plane(16.5, axis=0), f.plane(R, axis=0), (B.at((90, 0, 0))[0], B.y0 - 8))
    # 뿌리 확대
    E = S.detail(A, (14., -9.5), (40., 9.5), "3:1", (66, 113))
    J = S.detail(B, (14., 52.), (40., 68.), "3:1", (66, 40))
    S.note(22, 153, "뿌리 앞모습 (앞·뒤 공통, 척도 3:1)", 3.2)
    S.note(22, 66, "뿌리 옆모습 (척도 3:1)", 3.2)
    E.between(f.plane(-8, axis=1), f.plane(8, axis=1), (E.x0 - 1, E.cy))
    E.between(f.plane(-5.5, axis=1), f.plane(5.5, axis=1), (E.x1 + 9, E.cy))
    E.between(f.plane(16.5, axis=0), f.plane(20.5, near=(20.5, 7, 58), axis=0), (E.at((18.5, 0, 0))[0], E.y0 - 1))
    E.distance(f.centre(1.65, 62.4, 25, 0), f.corner((16.5, -8, 62.4)), (E.at((21, 0, 0))[0], E.y0 - 9), direction="horizontal")
    E.hole(f.circle(1.65, 62.4, 25, 0), (E.x1 + 2, E.y1 + 1), "{value} 관통")
    E.hole(f.circle(.9, 62.4, 18.6, 0), (E.x0 + 30, E.y1 + 3), "{value} 깊이 0.6")
    J.between(f.plane(54.4), f.plane(62.4, near=(23, 0, 62.4)), (J.x0 - 1, J.cy))
    # 단면 제원과 단면 모양
    rows = [["반지름 r", "시위", "두께", "피치각 (앞)", "피치각 (뒤)"]]
    for q in blade.TABLE:
        chord, thick = measure_blade(q)
        rows.append([f"{q:g}", f"{chord:.1f}", f"{thick:.1f}", f"{blade.beta(q, 'f'):.1f}°", f"{blade.beta(q, 'r'):.1f}°"])
    S.table(196, 264, [24, 20, 20, 28, 28], 5.8, rows, align=["centre"] * 5, title="단면 제원")
    S.view("iso", "1:2", (364, 232), [f])
    art, x0 = [], 0.
    for i in (6, 9, 11, 13):
        q = blade.STATIONS[i]
        P = blade.section(q, "f") * 2.
        P = P - P.mean(0)
        w = np.ptp(P[:, 0])
        x0 += w / 2 + 5
        pts = [[round(float(a + x0), 3), round(float(b), 3)] for a, b in P]
        art.append(dict(stroke=dict(path=[dict(type="line", a=a, b=b) for a, b in zip(pts, pts[1:] + pts[:1])], closed=True, line="visible")))
        art.append(dict(text=dict(at=[x0, -18.], content=[dict(text=f"r{q:g}")], cap_mm=2.8, align="centre")))
        x0 += w / 2 + 5
    art.append(dict(text=dict(at=[0., 20.], content=[dict(text="앞 블레이드 단면 형상 (척도 2:1, 위쪽이 추력 방향)")], cap_mm=3.2, align="left")))
    S.symbol(art, (196, 154), "블레이드 단면")
    S.notes(196, 122, ["곡면은 3D 모델이 기준. 표는 검사와 재설계용 참고 값.", "시위와 두께는 모델에서 잰 값, 피치각은 회전면 기준 설계 각.",
                       "앞과 뒤는 비틀림 방향이 반대인 다른 부품. 점 개수로 구분할 것.",
                       f"끝 반지름 {R:.1f} (지름 {2 * R:.1f}, {cfg.DIAMETER_IN:g}인치), 피치 약 {pitch:.0f}인치.",
                       "뒷전과 뿌리 밑면이 베드에 닿게 눕히고 서포트를 붙여 출력할 것.",
                       "지름이 다른 블레이드와도 뿌리가 같아 서로 바꿔 끼울 수 있다."])


def rings(D):
    a, b, c = D.part(14), D.part(15), D.part(16)
    S = D.sheet("14 간격링 · 15·16 스페이서", "14", qty="1 / 3 / 1", prt=GEARS, scale="4:1")
    F = S.view(FRONT, "4:1", (66, 205), [a]).centre_marks()
    V = F.section(10, (140, 205)).centre_marks()
    S.note(30, 264, "14 베어링 간격링 (1개)", 3.4)
    V.diameter(a, 7.6, 29, (V.x0 - 9, V.Y(0)))
    V.diameter(a, 8.6, 29, (V.x1 + 9, V.Y(0)))
    V.between(a.plane(27.3), a.plane(31.6), (V.X(29.4), V.y0 - 9))
    F = S.view(FRONT, "5:1", (202, 205), [b]).centre_marks()
    V = F.section(3.6, (266, 205), y=19.2).centre_marks()
    S.note(186, 264, "15 스페이서 M3 (3개), 척도 5:1", 3.4)
    V.diameter(b, 1.6, 12, (V.x0 - 9, V.Y(19.2)), x=19.2)
    V.diameter(b, 2.5, 12, (V.x1 + 9, V.Y(19.2)), x=19.2)
    V.between(b.plane(6.8), b.plane(16.8), (V.X(11.8), V.y0 - 9))
    F = S.view(FRONT, "4:1", (66, 110), [c]).centre_marks()
    V = F.section(6, (170, 110)).centre_marks()
    S.note(30, 146, "16 스페이서 M5 (1개)", 3.4)
    V.diameter(c, 2.65, 35, (V.x0 - 9, V.Y(0)))
    V.diameter(c, 4., 35, (V.x1 + 9, V.Y(0)))
    V.between(c.plane(25.), c.plane(45.), (V.X(35), V.y0 - 9))
    S.notes(262, 140, ["14번은 두 6802ZZ 안쪽 고리 사이를 띄운다.", f" 지지축(Ø{2 * SHAFT:g})에 끼운다.", "15번은 683ZZ 안쪽 고리만 누른다. 바깥 고리에 닿으면 안 된다.",
                       "16번은 두 685ZZ 안쪽 고리 사이를 띄운다.", "15·16번은 같은 치수의 알루미늄 스페이서로 바꿔도 된다.", "작은 부품이라 브림을 붙여 출력할 것."])


SHEETS = (cage, sun, star, drive, plate, cup, rear_hub, cover, collar, front_hub, spinner, blades, rings)
