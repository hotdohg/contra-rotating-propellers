"""6단계: 설계도 A3 16장을 PDF와 DXF로 뽑고, 도면이 든 모델(_도면.sc)을 저장한다. 결과는 build/<버전>/docs/, cad/."""
import time

import pymupdf

import blade
import config as cfg
import parts
import performance
import settings as st
from cad import session
from drawings import assembly, dxf, printed
from drawings.drawlib import Drawing
from drawings.items import items

PDF = st.DOCS / f"{st.NAME}_설계도.pdf"
DXF = st.DOCS / f"{st.NAME}_설계도.dxf"
MODEL = st.CAD / f"{st.NAME}_도면.sc"


def main():
    info = blade.load()
    info["static_g"], info["static_a"] = performance.static_limit()
    t0, one_sheet = time.time(), []
    with session(st.MODEL) as d:
        D = Drawing(d, items(info["pitch_in"]), info)
        D.set_part_numbers(parts.STATOR)
        D.create(f"동축반전 {cfg.VERSION} 설계도")
        for make in assembly.SHEETS + printed.SHEETS:
            t = time.time()
            make(D)
            print(f"{D.sheets[-1].name:22s} {time.time() - t:5.1f}초")
        # 34번 모터 고정 나사는 모델에 없으므로 풍선이 없다는 지적은 뺀다
        found = [f for s in D.sheets for f in s.check() if not f.endswith("no balloon points at row 34")]
        d.call("drawing.export", format="pdf", path=str(PDF), stamp=False)
        for i, s in enumerate(D.sheets):
            one_sheet.append(st.WORK / f"sheet{i + 1:02d}.dxf")
            d.call("drawing.export", sheet=s.id, format="dxf", path=str(one_sheet[-1]))
        d.call("drawing.set", font="Malgun Gothic")         # Windows에서 열 때 쓰는 글꼴
        d.call("file.save", path=str(MODEL))
        names, warnings = [s.name for s in D.sheets], D.warnings

    with pymupdf.open(PDF) as doc:                          # 시트 이름으로 책갈피
        doc.set_toc([[1, n, i + 1] for i, n in enumerate(names)])
        doc.set_metadata({**doc.metadata, "title": f"동축반전 프로펠러 {cfg.VERSION} 설계도"})
        data = doc.tobytes(garbage=3, deflate=True)
    PDF.write_bytes(data)
    n = dxf.merge(PDF, one_sheet, DXF)
    for p in one_sheet:
        p.unlink()
    print(f"\n시트 {len(names)}장, DXF 도형 {n}개, {time.time() - t0:.0f}초")
    print("도면 검사:", *(found or ["지적 없음"]), sep="\n  ")
    if warnings:
        raise SystemExit("고칠 것:\n  " + "\n  ".join(warnings))


if __name__ == "__main__":
    main()
