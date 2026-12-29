"""5단계: 출력 부품을 베드에 놓는 자세로 돌려 220×220 판 3개에 배치한다. 결과는 build/<버전>/출력/의 3MF."""
import json

import numpy as np
import trimesh
from trimesh.transformations import rotation_matrix, translation_matrix

import config as cfg
import parts as p
import settings as st

BED, MARGIN = 220., 2.
PETG = 1.27e-3          # g/mm³
FLIPPED = (p.CUP, p.COLLAR)         # 앞면을 베드에 놓는 부품


def lay_down(body, index):
    m = trimesh.load(st.STL / index[body])
    m.merge_vertices()
    if body in FLIPPED:
        m.apply_transform(rotation_matrix(np.pi, [1, 0, 0]))
    lo, hi = m.bounds
    m.apply_translation([-(lo[0] + hi[0]) / 2, -(lo[1] + hi[1]) / 2, -lo[2]])
    return m


def plate(filename, items, meshes):
    """items: (부품, x, y). 판을 벗어나거나 서로 1 mm보다 가까우면 멈춘다."""
    scene, placed, count = trimesh.Scene(), [], {}
    many = [i[0] for i in items]
    for body, x, y in items:
        count[body] = count.get(body, 0) + 1
        name = body + (f" ({count[body]})" if many.count(body) > 1 else "")
        m = meshes[body]
        scene.add_geometry(m.copy(), node_name=name, geom_name=name, transform=translation_matrix([x, y, 0]))
        box = m.bounds[:, :2] + [x, y]
        for other, q in placed:
            if not ((box[0] > q[1] + 1).any() or (q[0] > box[1] + 1).any()):
                raise SystemExit(f"{filename}: {name}와 {other}가 겹칩니다.")
        placed.append((name, box))
    lo, hi = scene.bounds
    if lo[:2].min() < MARGIN or hi[:2].max() > BED - MARGIN:
        raise SystemExit(f"{filename}: {BED:.0f}×{BED:.0f} 베드를 벗어납니다 ({np.round(scene.bounds, 1).tolist()}).")
    (st.PRINT / filename).write_bytes(trimesh.exchange.threemf.export_3MF(scene))
    grams = sum(meshes[b].volume for b in many) * PETG
    print(f"{filename}: 부품 {len(items)}개, 꽉 채웠을 때 {grams:.0f} g")


def blade_layout(meshes):
    """블레이드 6장을 y 방향으로 나란히. 폭이 넓어지면 간격도 넓힌다."""
    size = np.max([meshes[b].extents for b in (p.FBLADE, p.RBLADE)], axis=0)
    pitch, x = max(31., size[1] + 9.), max(80., size[0] / 2 + 12.)
    y0 = min(30., (BED - 5 * pitch) / 2)
    return [(p.FBLADE if k < 3 else p.RBLADE, x, y0 + k * pitch) for k in range(6)]


def main():
    index = json.loads((st.STL / "index.json").read_text(encoding="utf-8"))
    names = [p.CAGE, p.SUN, p.STAR, p.DRIVE, p.PLATE, p.CUP, p.RHUB, p.COVER, p.COLLAR, p.FHUB, p.SPINNER, p.FBLADE, p.RBLADE, p.RING, p.SPACER3, p.SPACER5]
    meshes = {n: lay_down(n, index) for n in names}
    leaky = [n for n, m in meshes.items() if not m.is_watertight]
    if leaky:
        raise SystemExit(f"구멍 난 메시: {leaky}")
    plate("1_기어류_0.2노즐.3mf", [(p.SUN, 75, 140), (p.STAR, 105, 140), (p.STAR, 135, 140), (p.STAR, 105, 110), (p.DRIVE, 70, 105), (p.RING, 135, 112),
                                (p.SPACER3, 95, 88), (p.SPACER3, 107, 88), (p.SPACER3, 119, 88), (p.SPACER5, 133, 88)], meshes)
    plate("2_구조물_0.4노즐.3mf", [(p.CAGE, 36, 38), (p.PLATE, 106, 38), (p.CUP, 178, 42), (p.RHUB, 38, 108), (p.FHUB, 108, 108), (p.SPINNER, 178, 112),
                                 (p.COVER, 38, 176), (p.COLLAR, 92, 170)], meshes)
    plate(f"3_블레이드_{cfg.DIAMETER_IN:g}인치.3mf", blade_layout(meshes), meshes)


if __name__ == "__main__":
    main()
