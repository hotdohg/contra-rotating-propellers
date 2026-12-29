"""config.py의 값으로 처음부터 끝까지 만든다.

  python run_all.py                 전부 (블레이드 → 모델 → 검사 → 출력 파일 → 도면)
  python run_all.py --no-drawings   도면은 빼고
  python run_all.py --blade         블레이드 계산과 성능표만 (CAD 없이 몇 초)
"""
import argparse
import subprocess
import sys
import time
from pathlib import Path

import settings as st

STEPS = (("design_blade.py", "블레이드 계산"), ("performance.py", "성능표"), ("build_model.py", "모델과 STEP"), ("check_model.py", "간섭·회전·분해 검사"),
         ("make_plates.py", "출력 파일 3MF"), ("make_drawings.py", "설계도"))


def main():
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    a.add_argument("--no-drawings", action="store_true", help="도면을 만들지 않는다")
    a.add_argument("--blade", action="store_true", help="블레이드 계산과 성능표만")
    opt = a.parse_args()
    steps = STEPS[:2] if opt.blade else STEPS[:5] if opt.no_drawings else STEPS
    t0 = time.time()
    for i, (script, title) in enumerate(steps, 1):
        print(f"\n━━ {i}/{len(steps)} {title} ({script})", flush=True)
        if subprocess.run([sys.executable, str(Path(__file__).with_name(script))]).returncode:
            raise SystemExit(f"\n{script}에서 멈췄습니다. 위 메시지를 확인하세요.")
    took = time.time() - t0
    print(f"\n완료 ({took:.0f}초). 결과: {st.BUILD}" if took < 90 else f"\n완료 ({took / 60:.1f}분). 결과: {st.BUILD}")


if __name__ == "__main__":
    main()
