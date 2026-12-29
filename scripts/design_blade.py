"""1단계: config.py의 지름, 순항 속도, 추력에 맞는 블레이드 비틀림을 계산해 build/<버전>/work/blade.json에 저장한다."""
import aero
import blade
import config as cfg


def twist_for(rpm, it=220, rx=.22):
    """설계점에서 추력이 맞는 양력계수를 찾고 그때의 비틀림을 돌려준다."""
    pair = aero.Pair(2 * blade.R / 1000)
    c, t, _ = blade.aero_inputs(pair)
    lo, hi = .05, 1.
    for _ in range(14):
        cl = .5 * (lo + hi)
        s = pair.solve(cfg.DESIGN_SPEED, rpm, c, t, cl=[cl + .05 - .1 * pair.x] * 2, it=it, rx=rx)
        lo, hi = (lo, cl) if s["T"] > cfg.DESIGN_THRUST else (cl, hi)
    if abs(s["T"] / cfg.DESIGN_THRUST - 1) > .02:
        raise SystemExit(f"{rpm:.0f} rpm에서는 {cfg.DESIGN_THRUST} N이 나오지 않습니다 ({s['T']:.2f} N). 지름, 시위, 회전수를 키우세요.")
    return pair, c, t, s, cl


def rpm_for_pitch(target):
    lo, hi = 1400., 6000.
    for _ in range(13):
        rpm = .5 * (lo + hi)
        pair, _, _, s, _ = twist_for(rpm, it=110, rx=.3)
        lo, hi = (rpm, hi) if blade.pitch_inch(s["beta"], pair) > target else (lo, rpm)
    return round(rpm / 10) * 10


def main():
    rpm = cfg.DESIGN_RPM if cfg.PITCH_IN is None else rpm_for_pitch(cfg.PITCH_IN)
    pair, c, t, s, cl = twist_for(rpm)
    front, rear = s["beta"]
    d = pair.balance(c, t, cfg.DESIGN_SPEED, rpm, front, rear)
    r = pair.r * 1000
    blade.twist.update(f=blade.fit_twist(r, front + d), r=blade.fit_twist(r, rear - d))
    pitch = blade.pitch_inch(blade.aero_inputs(pair)[2], pair)
    print(f"블레이드 {cfg.DIAMETER_IN:g} × {pitch:.1f}인치 (지름 {2 * blade.R:.1f} mm), 날 3장씩 앞뒤")
    print(f"설계점: 시속 {cfg.DESIGN_SPEED * 3.6:.0f} km, 추력 {cfg.DESIGN_THRUST:g} N, {rpm:.0f} rpm, 양력계수 {cl:.2f}, 효율 {s['eta']:.2f}")
    print("\n반지름    시위   두께   피치각 앞 / 뒤")
    for q in blade.TABLE:
        w = blade.chord(q)
        print(f"{q:7.1f} {w:7.1f} {w * blade.thickness_ratio(q):6.2f} {blade.beta(q, 'f'):9.1f} / {blade.beta(q, 'r'):.1f}")
    print()
    loads = {}
    for n, V in ((3600, 0.), (5000, 20.)):
        mpa, at, g = blade.stress(n, V, pair)
        loads[n] = round(mpa, 1)
        print(f"응력: {n} rpm, {V:.0f} m/s에서 최대 {mpa:.1f} MPa (반지름 {at:.0f} mm)")
    print("비교 기준인 v1.1(12×13인치)은 각각 7.8 MPa와 13.3 MPa. 이보다 크게 높으면 시위나 두께를 키울 것")
    blade.save(dict(rpm=float(rpm), pitch_in=round(float(pitch), 2), cl=round(float(cl), 3), stress=loads))


if __name__ == "__main__":
    main()
