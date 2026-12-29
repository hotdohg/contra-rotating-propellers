"""2단계: 블레이드 성능표. 속도별 최대 추력, 4종 고정익에 달았을 때, 모터 KV별 스로틀 한계, 기어 이에 걸리는 힘.

모두 계산값이다. design_blade.py를 먼저 돌려야 한다.
"""
import numpy as np

import aero
import blade
import config as cfg

G0 = aero.G0
SPEEDS = (0, 6, 8, 10, 11, 12, 13, 14, 16)
PLANES = ((1.5, .32), (1.8, .36), (2.0, .38))       # 이륙 무게(kg), 날개 면적(m²)
CD0, ASPECT, OSWALD, CL_STALL = .045, 7., .75, 1.2  # 기체 항력계수, 가로세로비, 스팬 효율, 실속 양력계수
BATTERY_WH, USABLE, ESC, AVIONICS_W = cfg.VOLTAGE * 5., .8, .95, 5.     # 5,000 mAh, 80%까지 사용, 변속기 효율, 수신기·서보


def plane_drag(mass, V, area):
    q = .5 * aero.RHO * V * V
    cl = mass * G0 / (q * area)
    return q * area * (CD0 + cl ** 2 / (np.pi * ASPECT * OSWALD))


def performance_map():
    pair = aero.Pair(2 * blade.R / 1000)
    c, t, b = blade.aero_inputs(pair)
    return aero.Map(pair, c, t, b, SPEEDS)


def static_limit():
    """전류와 전압 한계 안에서 최대 정지 추력(g)과 그때의 전류(A). 도면 제원표에 쓰인다."""
    T, _, current, _ = performance_map().limit(0, cfg.KV, cfg.MOTOR_R, cfg.MAX_CURRENT, cfg.VOLTAGE)
    return T / G0 * 1000, current


def main():
    d = blade.load()
    m = performance_map()
    lim = {V: m.limit(V, cfg.KV, cfg.MOTOR_R, cfg.MAX_CURRENT, cfg.VOLTAGE) for V in SPEEDS}
    print(f"{cfg.DIAMETER_IN:g} × {d['pitch_in']:.1f}인치, {cfg.KV:,}KV, {cfg.VOLTAGE:g} V, {cfg.MAX_CURRENT:g} A 이하\n")
    print("속도별 최대 추력")
    for V, (T, n, I, U) in lim.items():
        print(f"  시속 {V * 3.6:3.0f} km  {T / G0 * 1000:4.0f} g  {n:4.0f} rpm  {I:4.1f} A  스로틀 {U / cfg.VOLTAGE * 100:3.0f}%")
    if any(n >= m.rpm[-1] for _, n, _, _ in lim.values()):
        print(f"  계산 범위가 {m.rpm[-1]:.0f} rpm까지라서, 그 회전수로 나온 줄은 실제 한계가 더 높다")

    for label, kT, kD in (("계산 그대로", 1., 1.), ("추력 15% 낮고 항력 30% 높을 때", .85, 1.3)):
        print(f"\n고정익 1대에 유닛 1개 ({label})")
        for mass, area in PLANES:
            stall = np.sqrt(2 * mass * G0 / (aero.RHO * area * CL_STALL))
            rows = []
            for V in SPEEDS:
                if V < 1.15 * stall:
                    continue
                D = plane_drag(mass, V, area) * kD
                climb = (lim[V][0] * kT - D) * V / (mass * G0)
                lv = m.level(V, D / kT, cfg.KV, cfg.MOTOR_R)
                if lv is None or lv[1] > cfg.MAX_CURRENT:
                    continue
                rows.append((V, climb, lv[1], BATTERY_WH * USABLE / (lv[2] / ESC + AVIONICS_W) * 60))
            if not rows:
                print(f"  {mass} kg, 날개 {area} m²: {cfg.MAX_CURRENT:g} A 안에서는 수평 비행이 안 됨")
                continue
            print(f"  {mass} kg, 날개 {area} m²: 추력/무게 {lim[0][0] * kT / (mass * G0):.2f}, 실속 시속 {stall * 3.6:.0f} km, "
                  f"최대 상승 {max(r[1] for r in rows):.1f} m/s")
            for V, climb, I, mins in rows:
                print(f"    시속 {V * 3.6:2.0f} km  순항 {I:4.1f} A  {mins:3.0f}분  상승 {climb:4.1f} m/s")

    # 모터 토크(= 발열과 기어 부담)를 기준 모터의 한계와 같게 두고 KV만 바꿨을 때, 가장 불리한 속도에서
    q_sun = np.interp(lim[0][1], m.rpm, m.Q[0]) / aero.GEAR / aero.GEAR_EFF
    print(f"\nKV별 스로틀 한계 ({cfg.KV:,}KV에서 {lim[0][2]:.0f} A일 때와 같은 모터 토크)")
    for kv in sorted({1750, 1950, 2450} - {cfg.KV}):
        R, worst = cfg.MOTOR_R * (cfg.KV / kv) ** 2, 1.
        for V in SPEEDS:
            U = aero.motor(m.Q[V], m.rpm, kv, R)[1]
            over = np.where(m.Q[V] / aero.GEAR / aero.GEAR_EFF > q_sun * 1.002)[0]
            worst = min(worst, U[over[0]] / cfg.VOLTAGE if len(over) else 1.)
        print(f"  {kv:,}KV  약 {round(worst * 20) * 5}%")

    # 기어 이뿌리 굽힘: 한 맞물림에 토크의 45%가 몰리는 경우
    print("\n기어 이에 걸리는 힘 (정지 추력 한계)")
    Qp = [np.interp(lim[0][1], m.rpm, m.Q[0]) / 2] * 2
    for name, torque, radius, face, form in (("선기어-별기어", q_sun, 9.6, 7, .36), ("별기어-링기어", Qp[1], 28.8, 7, .36),
                                              ("별기어 12T-36T", Qp[0], 14.4, 6, .30)):
        F = torque * .45 / (radius / 1000)
        print(f"  {name}: {F:.1f} N, 이뿌리 {F / (face * .8 * form):.1f} MPa")


if __name__ == "__main__":
    main()
