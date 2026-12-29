"""3단계: SolidCraft 모델과 STEP을 만든다. 결과는 build/<버전>/cad/."""
import time

import blade
import parts
import settings as st
from cad import Batch, session


def main():
    blade.load()
    st.folders()
    t0 = time.time()
    with session() as d:
        b = Batch(d)
        b("file.new", name="동축반전 프로펠러")
        parts.parameters(b)
        for name, make in parts.PRINTED:
            t = time.time()
            make(b)
            b.flush()
            print(f"{name:12s} {time.time() - t:4.1f}초")
        parts.purchased(b)
        parts.assemble(b)
        parts.colors(b)
        parts.joints(b)
        parts.explode(b)
        for body, point in parts.BED_FACES.items():
            b("body.print_face", body=body, point=list(point))
        b.flush()

        lost = [f["body"] for f in d.call("body.print_faces")["bodies"] if f["status"] == "lost"]
        if lost:
            print("베드에 놓는 면을 못 찾은 부품:", lost)
        q = d.inspect_design(measure=False, timeline="summary", bodies=False, joints=False)
        errors = [f for f in q["timeline"] if f.get("error")]
        if errors:
            raise SystemExit("형상 오류: " + "; ".join(f"{f['name']}: {f['error']}" for f in errors[:5]))
        shown = [s["id"] for s in q["sketches"] if s.get("visible")]
        if shown:
            d.call("browser.visibility", items=shown, visible=False)
        bodies = d.measure()["bodies"]
        broken = [x["name"] for x in bodies if not x["closed"]]
        if broken:
            raise SystemExit(f"닫히지 않은 바디: {broken}")
        d.call("file.save", path=str(st.MODEL))
        d.call("file.export", path=str(st.STEP))
        print(f"\n바디 {len(bodies)}개, 형상 {len(q['timeline'])}개, 오류 없음. {time.time() - t0:.0f}초")
    print(st.MODEL.relative_to(st.REPO), st.STEP.relative_to(st.REPO), sep="\n")


if __name__ == "__main__":
    main()
