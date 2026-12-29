"""4단계: 모델 검사. 부품 간섭, 한 바퀴 회전, 분해 경로, 칼라 나사의 공구 자리를 확인한다.

회전과 분해는 부품을 STL로 뽑아 메시끼리 겹치는 부피로 본다. 겹침이 LIMIT보다 크면 실패로 끝난다.
"""
import json
import re

import manifold3d as m3
import numpy as np
import trimesh

import parts as p
import settings as st
from cad import session

LIMIT = 0.05        # 허용하는 겹침 부피 (mm³). 핀이 683ZZ 안지름을 지날 때 메시 오차만으로 0.02쯤 나온다


def export_stl():
    """바디마다 STL 하나. 이름과 파일은 index.json에 적는다."""
    for f in st.STL.glob("*.stl"):
        f.unlink()
    index = {}
    with session(st.MODEL) as d:
        r = d.call("inspect.interference")
        print(f"간섭: 바디 {r['checked']}개에서 {r['count']}건")
        for i, n in enumerate(b["name"] for b in d.measure(names_only=True)["bodies"]):
            d.call("file.export", path=str(st.STL / f"b{i:02d}.stl"), bodies=[n], chord=0.02)
            index[n] = f"b{i:02d}.stl"
    (st.STL / "index.json").write_text(json.dumps(index, ensure_ascii=False, indent=0), encoding="utf-8")
    return r["count"]


def load_mesh(name, index):
    t = trimesh.load(st.STL / index[name])
    t.merge_vertices()
    return m3.Manifold(m3.Mesh(np.asarray(t.vertices, np.float32), np.asarray(t.faces, np.uint32)))


class Assembly:
    def __init__(self):
        index = json.loads((st.STL / "index.json").read_text(encoding="utf-8"))
        self.mesh = {n: load_mesh(n, index) for n in index}
        bad = [n for n, m in self.mesh.items() if m.is_empty() or m.volume() <= 0]
        if bad:
            raise SystemExit(f"메시로 못 바꾼 바디: {bad}")

    def names(self, *want):
        """부품 이름, 또는 (이름, [번호…])에 해당하는 바디. 바디 이름의 첫 번째 것에는 번호가 안 붙는다."""
        out = []
        for w in want:
            part, ks = w if isinstance(w, tuple) else (w, None)
            for n in self.mesh:
                k = re.fullmatch(re.escape(part) + r"(?: \(" + re.escape(part) + r":(\d+)\))?", n)
                if k and (ks is None or int(k.group(1) or 1) in ks):
                    out.append(n)
        if not out:
            raise SystemExit(f"바디를 찾지 못했습니다: {want}")
        return out

    def join(self, names):
        m = [self.mesh[n] for n in names]
        return m[0] if len(m) == 1 else m3.Manifold.batch_boolean(m, m3.OpType.Add)


A, Z = (1, 2, 3), (4, 5, 6)
FRONT_PROP = (p.FHUB, p.SPINNER, p.FBLADE, (p.SCREW14, Z), (p.INSERT3, Z))
SHAFT = (p.DRIVE, p.BOLT5, p.SPACER5, p.NUT5)
FRONT = FRONT_PROP + SHAFT + (p.WASHER5, p.LOCKNUT5)
REAR = (p.CUP, p.RHUB, p.COVER, p.RBLADE, p.CSK8, (p.SCREW14, A), (p.INSERT3, A))
COLLAR = (p.COLLAR, p.SCREW8, p.NUT3)
STARS = (p.STAR, p.B683, p.SPACER3)
MOTOR = (p.STATOR, p.ROTOR, p.SUN, p.MOTOR_NUT)
CAGE = (p.CAGE, p.PIN, (p.INSERT5, A))

# (설명, 움직이는 부품, 남는 부품, 거리, 간격, 방향)
STEPS = (
    ("앞 너트와 와셔를 스피너 구멍으로 빼기", (p.LOCKNUT5, p.WASHER5), (p.SPINNER,), 45, .5, 1),
    ("앞 프로펠러 빼기", FRONT_PROP, REAR + COLLAR + (p.PLATE, p.B685, p.BOLT5, p.NUT5), 60, .5, 1),
    ("뒤 커버가 칼라를 지나기", (p.COVER,), COLLAR + (p.PLATE,), 20, .5, 1),
    ("칼라를 뺀 뒤 뒤 프로펠러 빼기", REAR + (p.B6802, p.RING, (p.INSERT5, Z)), STARS + CAGE + (p.PLATE, p.DRIVE, p.SUN, p.CSK10), 60, .5, 1),
    ("플레이트와 앞 구동축 빼기", SHAFT + (p.PLATE, p.B685), CAGE + STARS + MOTOR, 40, .5, 1),
    ("별기어 빼기", STARS, CAGE + (p.SUN,), 30, .5, 1),
    ("선기어째 모터 빼기", MOTOR, CAGE, 45, .5, 1),
    ("M5 볼트 머리를 구동기어 뒤에서 넣기", (p.BOLT5,), (p.DRIVE,), 12, .25, -1),
    ("뒤 블레이드 빼기", (p.RBLADE,), (p.RHUB,), 12, .25, 1),
    ("앞 블레이드 빼기", (p.FBLADE,), (p.FHUB,), 12, .25, 1),
    ("링기어 컵을 뒤 허브에서 빼기", (p.CUP, p.CSK8), (p.RHUB, p.B6802, (p.INSERT5, Z)), 30, .5, -1),
)


def check_disassembly(a):
    worst = 0.
    for name, moving, fixed, distance, step, sign in STEPS:
        m, f = a.join(a.names(*moving)), a.join(a.names(*fixed))
        v = max((m.translate((0, 0, float(sign * z))) ^ f).volume() for z in np.arange(0, distance + 1e-6, step))
        worst = max(worst, v)
        print(f"  {name}: 겹침 {v:.4f} mm³")
    return worst


def check_rotation(a):
    """프로펠러 122.5도(날 3장이라 한 바퀴와 같음)를 돌리며 묶음끼리 겹치는지 본다. 모터는 3배로 돈다."""
    stars = [a.join(a.names((p.STAR, (k,)))) for k in A]
    centre = [(p.CENTRE * np.cos(q), p.CENTRE * np.sin(q)) for q in np.radians([0, 120, 240])]
    front, rear, rotor = a.names(*FRONT), a.names(*REAR, (p.INSERT5, Z)), a.names(p.ROTOR, p.SUN, p.MOTOR_NUT)
    moving = set(front + rear + rotor + a.names(p.STAR, p.B683))
    F, R, S, X = a.join(front), a.join(rear), a.join(rotor), a.join([n for n in a.mesh if n not in moving])
    worst = {}
    for q in np.r_[np.arange(0, 10, .25), np.arange(10, 122.5, 2.5)]:
        f, r, s = F.rotate((0, 0, q)), R.rotate((0, 0, -q)), S.rotate((0, 0, 3 * q))
        pairs = [("앞-뒤", f, r), ("앞-고정", f, X), ("뒤-고정", r, X), ("선기어-고정", s, X), ("앞-선기어", f, s)]
        for g, c in zip(stars, centre):
            g = g.translate((-c[0], -c[1], 0)).rotate((0, 0, -3 * q)).translate((c[0], c[1], 0))
            pairs += [("별기어-36T", g, f), ("별기어-링기어", g, r), ("별기어-선기어", g, s), ("별기어-고정", g, X)]
        for k, u, v in pairs:
            worst[k] = max(worst.get(k, 0.), (u ^ v).volume())
    print("  " + ", ".join(f"{k} {v:.4f}" for k, v in worst.items()))
    return max(worst.values())


def check_collar_key(a):
    """앞 프로펠러를 뺀 상태에서 2.5 mm L렌치가 페어링 안쪽 칼라 나사에 닿는지, 몇 도나 돌릴 수 있는지"""
    around = a.join(a.names(p.PLATE, p.RHUB, p.COVER, p.COLLAR, p.BOLT5, p.NUT5, p.B685, (p.SCREW14, A)))
    r, short, long, y0 = 1.45, 18., 56., 4.0
    rod = lambda h: m3.Manifold.cylinder(h, r, r, 24)
    key = rod(short).rotate((-90, 0, 0)).translate((0, y0, 0)) + rod(long).translate((0, y0 + short, 0)) \
        + m3.Manifold.sphere(r, 24).translate((0, y0 + short, 0))
    socket = m3.Manifold.cylinder(1.6, 1.6, 1.6, 24).rotate((-90, 0, 0)).translate((11, 3.9, p.Z_CLAMP))
    ok = [t for t in range(-90, 91, 5) if ((key.rotate((0, t, 0)).translate((11, 0, p.Z_CLAMP)) - socket) ^ around).volume() < 1e-3]
    swing = ok[-1] - ok[0] if ok else 0
    print(f"  L렌치를 {swing}도 돌릴 수 있음 (60도 이상이어야 육각을 고쳐 잡을 수 있음)")
    return swing


def main():
    problems = []
    if export_stl():
        problems.append("부품 간섭")
    a = Assembly()
    print("\n분해 순서대로 빼 보기")
    if check_disassembly(a) > LIMIT:
        problems.append("분해 경로")
    print("\n회전 (묶음끼리 겹친 부피, mm³)")
    if check_rotation(a) > LIMIT:
        problems.append("회전")
    print("\n칼라 나사")
    if check_collar_key(a) < 60:
        problems.append("칼라 공구 자리")
    if problems:
        raise SystemExit("\n검사 실패: " + ", ".join(problems))
    print("\n모든 검사 통과")


if __name__ == "__main__":
    main()
