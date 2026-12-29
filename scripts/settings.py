"""config.py에서 계산되는 값과 결과 파일 위치."""
import datetime
import os
import re
import sys
from pathlib import Path

import config as cfg

for _s in (sys.stdout, sys.stderr):         # Windows 콘솔에서도 한글과 기호가 깨지지 않게
    if hasattr(_s, "reconfigure"):
        _s.reconfigure(encoding="utf-8", line_buffering=True)

REPO = Path(__file__).resolve().parent.parent
BUILD = REPO / "build" / cfg.VERSION        # 결과는 여기에만 쓴다. 저장소의 cad/, docs/, 출력/은 건드리지 않음
CAD, DOCS, PRINT, WORK = (BUILD / d for d in ("cad", "docs", "출력", "work"))
NAME = f"동축반전_{cfg.VERSION}"

MODEL = CAD / f"{NAME}.sc"
STEP = CAD / f"{NAME}.step"
BLADE = WORK / "blade.json"
STL = WORK / "stl"

RADIUS = cfg.DIAMETER_IN * 25.4 / 2         # 블레이드 끝 반지름 (mm)
BELL_BORE = round(cfg.MOTOR_OD + 2.4, 3)    # 모터가 들어가는 구멍 지름
FLOOR = -cfg.MOTOR_H                        # 모터 바닥면의 z (z=0은 프로펠러 안착면)
BOTTOM = -(cfg.MOTOR_H + cfg.BASE_T)        # 케이지 밑면의 z
DATE = cfg.DATE or datetime.date.today().isoformat()
CELLS = round(cfg.VOLTAGE / 3.7)            # 배터리 직렬 수. 도면 제원표에 "2S"처럼 적음
PART_NO = "CRP" + "".join(re.findall(r"\d+", cfg.VERSION))      # 도번 앞자리. v1.1 → CRP11
FONT = "Malgun Gothic" if os.name == "nt" else "Noto Sans CJK KR"

if not 17 <= cfg.MOTOR_H <= 25:
    raise SystemExit(f"MOTOR_H {cfg.MOTOR_H}: 케이지는 17~25 mm 높이에 맞춰져 있습니다. 벗어나면 parts.py의 cage()를 고쳐야 합니다.")
if BELL_BORE > 33.5:
    raise SystemExit(f"MOTOR_OD {cfg.MOTOR_OD}: 케이지 바깥지름 37 mm에 비해 벽이 너무 얇아집니다. parts.py의 cage()를 고쳐야 합니다.")


def folders():
    for p in (CAD, DOCS, PRINT, WORK, STL):
        p.mkdir(parents=True, exist_ok=True)
