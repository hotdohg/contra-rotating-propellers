"""시트별 DXF를 한 파일에 나란히 모은다.

SolidCraft의 DXF는 글자를 윤곽선으로 내보내 고칠 수 없다. 그래서 선은 DXF에서, 글자는 같은 도면의 PDF에서
위치와 크기를 읽어 진짜 TEXT로 다시 쓴다. 화살표와 얇은 단면은 채워 넣고, 중심선은 A3에 맞는 일점쇄선으로 바꾼다.
"""
import math

import ezdxf
import pymupdf
from ezdxf.addons.importer import Importer
from ezdxf.enums import TextEntityAlignment

MM = 25.4 / 72
SHEET_W, SHEET_H = 420., 297.
STEP_X, STEP_Y, COLUMNS = 450., 330., 4
STYLE, FONT_FILE, FONT_NAME = "KOR", "malgun.ttf", "Malgun Gothic"
NOTE_TITLE, NOTE_CAP = "주기", 3.2          # 모든 부품 도면에 있는 글자와 그 높이. PDF 글자 크기를 CAD 글자 높이로 바꾸는 기준


def text_runs(page):
    """(글자, 시작점, 크기, 방향). 빈칸 없이 떨어진 글자는 따로 나눈다."""
    for block in page.get_text("rawdict")["blocks"]:
        for line in block.get("lines", []):
            dx, dy = line["dir"]
            for span in line["spans"]:
                run, end = [], None
                for c in span["chars"]:
                    start = c["origin"][0] * dx + c["origin"][1] * dy
                    if run and start - end > .18 * span["size"] and c["c"] != " " and run[-1]["c"] != " ":
                        yield "".join(q["c"] for q in run), run[0]["origin"], span["size"], (dx, dy)
                        run = []
                    run.append(c)
                    b = c["bbox"]
                    end = max(x * dx + y * dy for x in (b[0], b[2]) for y in (b[1], b[3]))
                if run:
                    yield "".join(q["c"] for q in run), run[0]["origin"], span["size"], (dx, dy)


def closed_loops(outlines):
    """채움 윤곽선을 닫힌 다각형으로. 끊긴 것은 파일 순서대로 끝과 시작을 잇는다."""
    near = lambda a, b: math.dist(a, b) < .02
    loops, run = [], []
    for e in outlines:
        P = [(float(q[0]), float(q[1])) for q in e.get_points()]
        if e.closed:
            loops.append(P)
            continue
        if run and not near(run[-1], P[0]):
            P, run = (P[::-1], run) if near(run[-1], P[-1]) else (P, [])
        run = run + (P[1:] if run else P)
        if len(run) > 2 and near(run[0], run[-1]):
            loops.append(run[:-1])
            run = []
    return loops


def merge(pdf_path, dxf_paths, out_path):
    doc = ezdxf.new("R2010", setup=False)
    doc.header["$INSUNITS"], doc.header["$MEASUREMENT"], doc.header["$LTSCALE"] = 4, 1, 1.
    doc.linetypes.add("CENTER", [9.4, 6., -1.2, 1., -1.2], description="Center ____ _ ____ _ ____")
    doc.styles.add(STYLE, font=FONT_FILE).set_extended_font_data(family=FONT_NAME)
    space, pdf = doc.modelspace(), pymupdf.open(pdf_path)
    cap = next(NOTE_CAP / size for page in pdf for t, _, size, _ in text_runs(page) if t.strip() == NOTE_TITLE)
    for i, path in enumerate(dxf_paths):
        src = ezdxf.readfile(path)
        ox, oy, first = (i % COLUMNS) * STEP_X, -(i // COLUMNS) * STEP_Y, len(space)
        im = Importer(src, doc)
        im.import_entities([e for e in src.modelspace() if e.dxf.layer not in ("TEXT", "FILL")], space)
        im.import_table("layers", [q.dxf.name for q in src.layers if q.dxf.name not in ("0", "Defpoints")])
        im.finalize()
        doc.layers.get("DASHED").dxf.linetype = "CENTER"
        for e in list(space)[first:]:
            if e.dxf.layer == "DASHED":
                e.dxf.discard("linetype")
            e.translate(ox, oy, 0)
        fills = src.modelspace().query('*[layer=="FILL"]')
        area = []
        for P in closed_loops([e for e in fills if e.dxftype() == "LWPOLYLINE"]):
            P = [(x + ox, y + oy) for x, y in P]
            if len(P) == 3:                                                 # 화살표
                space.add_solid([P[0], P[1], P[2], P[2]], dxfattribs=dict(layer="FILL"))
            else:
                area.append(P)
        circles = [e for e in fills if e.dxftype() == "CIRCLE"]
        if area or circles:
            hatch = space.add_hatch(color=256, dxfattribs=dict(layer="FILL", hatch_style=0))
            for P in area:
                hatch.paths.add_polyline_path(P, is_closed=True)
            for c in circles:
                hatch.paths.add_edge_path().add_arc((c.dxf.center.x + ox, c.dxf.center.y + oy), c.dxf.radius, 0, 360)
        for text, (x, y), size, (dx, dy) in text_runs(pdf[i]):
            if text.strip():
                space.add_text(text.rstrip(), height=round(size * cap, 2), rotation=round(math.degrees(math.atan2(-dy, dx)), 3),
                               dxfattribs=dict(layer="TEXT", style=STYLE, width=.95)).set_placement(
                    (x * MM + ox, SHEET_H - y * MM + oy), align=TextEntityAlignment.LEFT)
    width, low = (min(COLUMNS, len(dxf_paths)) - 1) * STEP_X + SHEET_W, -((len(dxf_paths) - 1) // COLUMNS) * STEP_Y
    doc.header["$EXTMIN"], doc.header["$EXTMAX"] = (0, low, 0), (width, SHEET_H, 0)
    doc.set_modelspace_vport(height=(SHEET_H - low) * 1.05, center=(width / 2, (SHEET_H + low) / 2))
    doc.saveas(out_path)
    return len(space)
