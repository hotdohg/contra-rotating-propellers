# 스크립트로 다시 만들기

`config.py`에 적은 값으로 블레이드를 계산하고 SolidCraft 모델, STEP, 3MF, 설계도까지 만듭니다. 지금 들어 있는 값은 v1.1이고, 그대로 돌리면 `cad/동축반전_v1.1.sc`와 같은 형상이 나옵니다.

## 준비

Python 3.10 이상이 필요합니다. SolidCraft 앱은 없어도 됩니다. 처음 한 번은 CAD 엔진(약 155 MB)을 자동으로 내려받으므로 인터넷에 연결되어 있어야 합니다.

```
cd scripts
pip install -r requirements.txt
```

## 실행

```
python run_all.py                 # 전부, 약 5분
python run_all.py --no-drawings   # 설계도는 빼고, 약 2분
python run_all.py --blade         # 블레이드 계산과 성능표만, 몇 초
```

결과는 `build/<버전>/`에만 생깁니다. 저장소에 올려 둔 `cad/`, `docs/`, `출력/`은 바뀌지 않습니다.

## 크기나 피치 바꾸기

1. `config.py`에서 값을 고칩니다. 결과 폴더와 파일 이름, 도번에 쓰이는 `VERSION`도 새 이름으로 바꿉니다. `DATE`를 `None`으로 두면 도면에 오늘 날짜가 들어갑니다.
2. `python run_all.py --blade`로 추력, 전류, 응력을 먼저 봅니다.
3. 괜찮으면 `python run_all.py`로 나머지를 만듭니다. 검사에 걸리면 무엇이 걸렸는지 적고 멈춥니다.
4. 쓰기로 했으면 `build/<버전>/` 안의 `cad`, `docs`, `출력`을 저장소의 같은 이름 폴더로 복사합니다. `work`는 중간 파일이라 필요 없습니다.

| 바꿀 것 | `config.py`의 값 |
| --- | --- |
| 지름 | `DIAMETER_IN` |
| 피치 | `PITCH_IN`에 인치로 적음. `None`이면 `DESIGN_RPM`이 피치를 정하고, 회전수를 낮출수록 피치가 커짐 |
| 순항 속도와 필요한 추력 | `DESIGN_SPEED`, `DESIGN_THRUST` |
| 블레이드 폭 | `MAX_CHORD` |
| 실측한 모터 치수 | `MOTOR_H`, `MOTOR_OD` |
| 모터와 배터리 | `KV`, `MOTOR_R`, `VOLTAGE`, `MAX_CURRENT` |
| 케이지 바닥 두께와 끼움 여유 | `BASE_T`, `BRG_FIT`, `SHAFT_FIT`, `PIN_D`, `INS_D` |

## 순서와 파일

| 순서 | 파일 | 하는 일 |
| --- | --- | --- |
| 1 | `design_blade.py` | 순항 속도에서 필요한 추력이 나오는 블레이드 비틀림과 응력 계산 |
| 2 | `performance.py` | 속도별 추력과 전류, 고정익에 달았을 때 상승률과 비행시간 |
| 3 | `build_model.py` | SolidCraft 모델과 STEP |
| 4 | `check_model.py` | 간섭, 한 바퀴 회전, 분해 경로, 칼라 나사에 공구가 닿는지 검사 |
| 5 | `make_plates.py` | 220×220 베드에 맞춘 3MF 3개 |
| 6 | `make_drawings.py` | 설계도 16장(PDF, DXF)과 도면이 든 SolidCraft 파일 |

부품 형상은 `parts.py`, 블레이드 단면은 `blade.py`, 공력 계산은 `aero.py`, 도면 내용은 `drawings/`에 있습니다. `parts.py`의 형상을 고치면 `drawings/`의 치수도 함께 고쳐야 합니다.

## 알아둘 점

- 추력, 전류, 비행시간, 응력은 모두 계산값입니다. 실물로 재서 맞춘 값이 아닙니다.
- 지름 10, 11, 12, 13인치로 끝까지 돌려 검사가 통과하는 것을 확인했습니다. 이 범위를 벗어나면 도면 배치가 어긋날 수 있습니다.
- 모터 높이는 17~25 mm, 외경은 31 mm까지 받습니다. 벗어나면 `parts.py`의 케이지를 고쳐야 합니다.
- 부품표(`docs/BOM.md`와 엑셀), 분해도 그림, 작동 GIF, v1의 10인치 블레이드는 여기서 만들지 않습니다. 크기를 바꾸면 부품표의 블레이드 규격, 케이지 높이, 무게, 출력 시간은 직접 고쳐야 합니다.
- SolidCraft 명령이 버전에 따라 달라질 수 있어 `solidcraft==0.65.0`으로 고정했습니다.
- Linux에서만 돌려 봤습니다. Windows에서도 명령은 같지만 아직 확인하지 못했습니다.
