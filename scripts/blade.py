"""블레이드 형상: 시위, 두께, 비틀림, 단면. 길이는 mm.

단면 좌표는 (y, z)이고 y는 앞전 쪽, z는 추력 방향이다. side는 "f"(앞 프로펠러) 또는 "r"(뒤 프로펠러)이고
뒤 블레이드는 모델을 만들 때 y를 뒤집는다. 비틀림은 design_blade.py가 계산해 blade.json에 저장한 값을 읽는다.
"""
import json

import numpy as np

import config as cfg
import settings as st

R, ROOT_R = st.RADIUS, 30.0             # 끝 반지름, 날개가 시작되는 반지름
BETA_MAX = 47.                          # 뿌리 쪽 피치각 상한 (서포트와 뿌리 두께 때문)
BED_Z = -3.92                           # 단면의 가장 낮은 점. 뿌리 밑면(-4)과 거의 같은 높이라 눕혀 출력할 수 있음
TRAILING, X_REF = 0.8, 0.42             # 뒷전 두께, 반지름선이 지나는 시위 위치
POINTS = 22                             # 단면 한쪽 면의 점 수
ROOT_BLEND = 48.0                       # 여기까지 뿌리 사각형에서 날개꼴로 서서히 바뀜
_mid = [(q - 54) / 88 for q in (62, 74, 88, 104, 120, 133)]
STATIONS = [30, 32.5, 35, 38, 41, 44.5, 48, 54] + [round(54 + f * (R - 64.4), 1) for f in _mid] + \
           [round(R - d, 3) for d in (10.4, 5.4, 2.0, 0.6, 0)]
TABLE = STATIONS[6:17]                  # 도면 제원표와 검사에 쓰는 반지름

_x = lambda r: (np.asarray(r, float) - ROOT_R) / (R - ROOT_R)
twist = {}                              # side -> 피치각(도)을 R/r의 3차식으로 나타낸 계수


def chord(r):
    return cfg.MAX_CHORD * np.interp(_x(r), [0, .12, .30, .50, .72, .90, 1.], [.86, .94, 1., .97, .80, .62, .48])


def thickness_ratio(r):
    return np.interp(_x(r), [0, .10, .25, .45, .70, 1.], [.28, .23, .18, .15, .132, .125])


def beta(r, side):
    """피치각 (도)"""
    return np.minimum(np.polyval(twist[side], R / np.maximum(np.asarray(r, float), 40.)), BETA_MAX)


def fit_twist(r, angle):
    """계산한 비틀림(rad)에서 뿌리와 끝을 빼고 3차식 계수로"""
    use = (r > 46) & (r < R - 8.4)
    return np.polyfit(R / r[use], np.degrees(angle[use]), 3)


def aero_inputs(pair):
    """aero.Pair에 넣는 시위(m), 두께비, 피치각(rad) [앞, 뒤]"""
    r = pair.r * 1000
    b = [np.radians(beta(r, s)) for s in "fr"] if twist else None
    return chord(r) / 1000, thickness_ratio(r), b


def pitch_inch(angles, pair):
    """75% 반지름의 피치각에서 구한 기하 피치 (인치). 앞뒤 평균"""
    b = np.mean([np.interp(.75, pair.r / pair.R, a) for a in angles])
    return 2 * np.pi * .75 * pair.R * np.tan(b) / .0254


# ── 단면 ────────────────────────────────────────────────
def airfoil(r, side):
    """캠버 4.5%, 최대 캠버 위치 40%인 날개꼴. 끝 7 mm는 둥글게 줄어든다."""
    c0 = float(chord(r))
    s = np.clip((r - (R - 7)) / 7., 0, 1)
    c = c0 * float(np.sqrt(max(1 - (s * .93) ** 2.4, 0)))
    t, te, m, p = float(thickness_ratio(r)), min(TRAILING, .14 * c), .045, .40
    if c < c0:
        t = max(t, 1.25 / c)            # 둥근 끝에서도 두께 1.25 mm는 남김
    t = min(t, .30)
    x = .5 * (1 - np.cos(np.linspace(0, np.pi, POINTS)))
    half = 5 * t * (.2969 * np.sqrt(x) - .1260 * x - .3516 * x ** 2 + .2843 * x ** 3 - .1036 * x ** 4) + x * te / (2 * c)
    camber = np.where(x < p, m / p ** 2 * (2 * p * x - x * x), m / (1 - p) ** 2 * ((1 - 2 * p) + 2 * p * x - x * x))
    slope = np.arctan(np.where(x < p, 2 * m / p ** 2 * (p - x), 2 * m / (1 - p) ** 2 * (p - x)))
    up = np.c_[x - half * np.sin(slope), camber + half * np.cos(slope)]
    lo = np.c_[x + half * np.sin(slope), camber - half * np.cos(slope)]
    P = np.vstack([up[::-1], lo[1:]]) * c
    mid, h = (P[0] + P[-1]) / 2, (P[0] - P[-1]) / 2         # 둥근 뒷전
    out = np.array([h[1], -h[0]])
    out = -out if out[0] < 0 else out
    P = np.vstack([P] + [mid - h * np.cos(q) + out * np.sin(q) for q in np.radians([45, 90, 135])])
    b = np.radians(float(beta(r, side)))
    fwd, up = X_REF * c0 - (c0 - c) * .45 - P[:, 0], P[:, 1]
    y, z = fwd * np.cos(b) - up * np.sin(b), fwd * np.sin(b) + up * np.cos(b)
    return np.c_[y, z - z.min() + BED_Z]


def root_section(w=10.9, h=7.9, rc=1.6, te=0.8, zte=-2.2):
    """뿌리 쪽 둥근 사각형. 점의 순서와 수가 날개꼴과 같아 서로 섞을 수 있다."""
    W, H = w / 2, h / 2

    def corner(cy, cz, a0, a1):
        a = np.radians(np.linspace(a0, a1, 7))
        return np.c_[cy + rc * np.cos(a), cz + rc * np.sin(a)]

    def resample(P):
        d = np.r_[0, np.cumsum(np.hypot(*np.diff(P, axis=0).T))]
        f = np.linspace(0, 1, POINTS)
        return np.c_[np.interp(f, d / d[-1], P[:, 0]), np.interp(f, d / d[-1], P[:, 1])]

    up = np.vstack([[[-W, zte + te / 2]], corner(-W + rc, H - rc, 180, 90), corner(W - rc, H - rc, 90, 0), [[W, 0.]]])
    lo = np.vstack([[[W, 0.]], corner(W - rc, -H + rc, 0, -90), corner(-W + rc, -H + rc, -90, -180), [[-W, zte - te / 2]]])
    return np.vstack([resample(up), resample(lo)[1:], [[-W, zte - te / 4], [-W, zte], [-W, zte + te / 4]]])


def section(r, side):
    if r >= ROOT_BLEND:
        return airfoil(r, side)
    w = np.clip((r - ROOT_R) / (ROOT_BLEND - ROOT_R), 0, 1)
    w = w * w * (3 - 2 * w)
    return (1 - w) * root_section() + w * airfoil(max(r, ROOT_R + .01), side)


def section_properties(P):
    """단면적, 도심 y·z, 관성모멘트 Iyy·Izz·Iyz"""
    y, z = P[:, 0], P[:, 1]
    y2, z2 = np.roll(y, -1), np.roll(z, -1)
    a = y * z2 - y2 * z
    A = a.sum() / 2
    cy, cz = ((y + y2) * a).sum() / (6 * A), ((z + z2) * a).sum() / (6 * A)
    Iyy = ((z * z + z * z2 + z2 * z2) * a).sum() / 12 - A * cz * cz
    Izz = ((y * y + y * y2 + y2 * y2) * a).sum() / 12 - A * cy * cy
    Iyz = ((y * z2 + 2 * y * z + 2 * y2 * z2 + y2 * z) * a).sum() / 24 - A * cy * cz
    return abs(A), cy, cz, abs(Iyy), abs(Izz), Iyz * np.sign(A)


def stress(rpm, V, pair, side="f", density=1.27e-6):
    """원심력과 추력으로 생기는 굽힘을 더한 응력(MPa)의 최댓값과 그 위치, 블레이드 1장의 날개 쪽 무게(g)."""
    c, t, b = aero_inputs(pair)
    rotor = pair.solve(V, rpm, c, t, beta=b, it=300, rx=.15)["rotor"]["fr".index(side)]
    r = np.linspace(ROOT_R, R - .05, 246)
    dr, om = r[1] - r[0], rpm * 2 * np.pi / 60
    A, cy, cz, Iy, Iz, Iyz = np.array([section_properties(section(q, side)) for q in r]).T
    pull = density * A * om ** 2 * r / 1000                                     # 길이당 원심력 (N/mm)
    dT = np.interp(r, pair.r * 1000, rotor["dT"]) / 1000 / 3
    dQ = np.interp(r, pair.r * 1000, rotor["dQ"]) / 1000 / 3
    F = np.cumsum((pull * dr)[::-1])[::-1]
    worst = (0., 0.)
    for j in range(0, len(r) - 30, 4):
        L = r[j:] - r[j]
        My = (dT[j:] * L).sum() * dr - (pull[j:] * (cz[j:] - cz[j])).sum() * dr
        Mz = -(dQ[j:] * 1000 / r[j:] * L).sum() * dr - (pull[j:] * (cy[j:] - cy[j])).sum() * dr
        P = section(r[j], side)
        y, z, D = P[:, 0] - cy[j], P[:, 1] - cz[j], Iy[j] * Iz[j] - Iyz[j] ** 2
        s = F[j] / A[j] - (My * Iz[j] * z - My * Iyz[j] * y) / D - (Mz * Iy[j] * y - Mz * Iyz[j] * z) / D
        worst = max(worst, (float(np.abs(s).max()), float(r[j])))
    return worst[0], worst[1], float(A.sum() * dr * density * 1000)


# ── 저장과 읽기 ─────────────────────────────────────────────
def inputs():
    """비틀림을 정하는 입력값. 저장한 결과가 지금 config.py와 맞는지 볼 때도 쓴다."""
    return {k: getattr(cfg, k) for k in ("DIAMETER_IN", "PITCH_IN", "DESIGN_RPM", "DESIGN_SPEED", "DESIGN_THRUST", "MAX_CHORD")}


def save(result):
    st.folders()
    st.BLADE.write_text(json.dumps(dict(inputs=inputs(), twist={k: list(map(float, v)) for k, v in twist.items()}, **result),
                                   ensure_ascii=False, indent=1), encoding="utf-8")


def load():
    if not st.BLADE.exists():
        raise SystemExit("블레이드 계산 결과가 없습니다. design_blade.py를 먼저 돌리세요.")
    d = json.loads(st.BLADE.read_text(encoding="utf-8"))
    if d["inputs"] != inputs():
        raise SystemExit("config.py의 블레이드 값이 계산한 뒤에 바뀌었습니다. design_blade.py를 다시 돌리세요.")
    twist.update({k: np.array(v) for k, v in d["twist"].items()})
    return d
