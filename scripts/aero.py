"""동축반전 프로펠러 공력 계산과 모터 모델 (SI 단위).

블레이드를 반지름 방향으로 잘라 날개요소 이론과 운동량 이론을 함께 푼다. 앞뒤 프로펠러가 서로에게 주는
유도속도는 와류 원통 근사로 넣고, 뒤 프로펠러에는 앞 프로펠러가 만든 회전 흐름을 더한다.
날개꼴 특성은 레이놀즈 수 4만~9만, FDM 표면을 가정한 근사식이다. 실측으로 맞춘 값이 아니다.
"""
import numpy as np

RHO, NU, G0 = 1.225, 1.5e-5, 9.80665
HUB_R, BLADES, SPACING = 0.030, 3, 0.0265       # 허브 반지름, 날 수, 앞뒤 프로펠러 간격 (m)
GEAR, GEAR_EFF = 3.0, 0.96                      # 감속비, 기어 효율
ALPHA0, SLOPE = np.radians(-3.6), 5.4           # 영양력 받음각, 양력 기울기 (1/rad)
CL_MAX = 1.15


def lift(alpha):
    cl = SLOPE * (alpha - ALPHA0)
    cl = np.where(cl > .8, .8 + (CL_MAX - .8) * np.tanh((cl - .8) / (CL_MAX - .8)), cl)
    stall = np.radians(14)
    cl = np.where(alpha > stall, np.maximum(cl - 1.2 * (alpha - stall), .75), cl)
    return np.maximum(cl, -.5)


def drag(cl, re, tc, alpha):
    k = np.clip((re / 60000.) ** -.45, .75, 2.)
    return (.024 * k + .020 * (cl - .5) ** 2 + .10 * np.maximum(tc - .12, 0)
            + 3. * np.maximum(alpha - np.radians(10), 0) ** 1.5)


class Pair:
    """지름 D(m)인 동축반전 한 쌍. x는 허브 0, 끝 1인 반지름 위치."""

    def __init__(self, D, n=50):
        self.R = D / 2
        e = np.linspace(HUB_R, self.R, n + 1)
        self.r, self.dr = .5 * (e[1:] + e[:-1]), np.diff(e)
        self.x = (self.r - HUB_R) / (self.R - HUB_R)
        k = (SPACING / self.R) / np.sqrt(1 + (SPACING / self.R) ** 2)
        self.k_rear, self.k_front = 1 - k, 1 + k    # 앞에서 본 뒤쪽 유도속도, 뒤에서 본 앞쪽 유도속도

    def tip_loss(self, phi):
        s = np.maximum(np.abs(np.sin(phi)), .02)
        tip = BLADES / 2 * (self.R - self.r) / (self.r * s)
        hub = BLADES / 2 * (self.r - HUB_R * .85) / (self.r * s)
        return np.maximum(4 / np.pi ** 2 * np.arccos(np.exp(-tip)) * np.arccos(np.exp(-hub)), .03)

    def solve(self, V, rpm, chord, tc, beta=None, cl=None, it=500, rx=.12):
        """속도 V(m/s), 회전수 rpm에서 추력과 토크.
        beta [앞, 뒤]를 주면 그 블레이드를 평가하고, cl [앞, 뒤]를 주면 그 양력계수가 나오는 비틀림을 돌려준다."""
        om, r = rpm * 2 * np.pi / 60, self.r
        v = [np.full_like(r, 1.), np.full_like(r, 1.)]      # 축방향 유도속도
        w = [0 * r, 0 * r]                                  # 회전방향 유도속도
        out, angle = [None] * 2, [None] * 2
        for _ in range(it):
            for i in (0, 1):
                axial = V + (v[0] + self.k_rear * v[1] if i == 0 else v[1] + self.k_front * v[0])
                tang = om * r - w[i] + (2 * w[0] if i else 0)
                phi, W = np.arctan2(axial, tang), np.hypot(axial, tang)
                if beta is None:
                    alpha = cl[i] / SLOPE + ALPHA0
                    angle[i] = phi + alpha
                else:
                    alpha = beta[i] - phi
                C = lift(alpha)
                re = W * chord / NU
                Cd = drag(C, re, tc, alpha)
                q = .5 * RHO * W * W * chord * BLADES
                dT = q * (C * np.cos(phi) - Cd * np.sin(phi))
                dQ = q * (C * np.sin(phi) + Cd * np.cos(phi)) * r
                den = 4 * np.pi * r * RHO * np.maximum(np.abs(axial), .6) * self.tip_loss(phi)
                v[i] = (1 - rx) * v[i] + rx * np.clip(dT / den, -20, 25)
                w[i] = (1 - rx) * w[i] + rx * np.clip(dQ / (den * r), -20, 20)
                out[i] = dict(T=(dT * self.dr).sum(), Q=(dQ * self.dr).sum(), dT=dT, dQ=dQ, cl=C, re=re)
        T, Q = out[0]["T"] + out[1]["T"], out[0]["Q"] + out[1]["Q"]
        P = Q * om
        return dict(T=T, Q=Q, P=P, eta=T * V / P if P > 0 else 0, rotor=out, beta=angle)

    def balance(self, chord, tc, V, rpm, front, rear):
        """앞뒤 토크가 같아지도록 피치를 앞은 +d, 뒤는 -d만큼 옮긴다. d(rad)를 돌려준다."""
        lo, hi = -.05, .06
        for _ in range(14):
            d = .5 * (lo + hi)
            s = self.solve(V, rpm, chord, tc, beta=[front + d, rear - d], it=300, rx=.15)["rotor"]
            lo, hi = (d, hi) if s[0]["Q"] < s[1]["Q"] else (lo, d)
        return d


def motor(q_prop, rpm_prop, kv, resistance):
    """프로펠러 토크 합(N·m)과 회전수에서 전류, 필요한 전압, 전력."""
    rpm = rpm_prop * GEAR
    current = q_prop / GEAR / GEAR_EFF * kv / 9.549 + .6 + .6 * rpm / 15000.
    volts = rpm / kv + current * resistance
    return current, volts, current * volts


class Map:
    """속도마다 회전수를 바꿔 가며 푼 추력·토크를 3차식으로 이은 성능표."""
    RPM = np.array([1500, 2100, 2700, 3300, 3900, 4500.])

    def __init__(self, pair, chord, tc, beta, speeds):
        self.speeds, self.rpm = list(speeds), np.linspace(self.RPM[0], self.RPM[-1], 601)
        self.T, self.Q = {}, {}
        for V in self.speeds:
            s = [pair.solve(V, n, chord, tc, beta=beta, it=260, rx=.15) for n in self.RPM]
            self.T[V], self.Q[V] = (np.polyval(np.polyfit(self.RPM, [q[k] for q in s], 3), self.rpm) for k in "TQ")

    def limit(self, V, kv, resistance, amps, volts):
        """전류와 전압 한계 안에서 낼 수 있는 최대 추력과 그때의 회전수, 전류, 전압."""
        I, U, _ = motor(self.Q[V], self.rpm, kv, resistance)
        ok = np.where((I <= amps) & (U <= volts))[0]
        if not len(ok):
            raise SystemExit(f"{volts:g} V, {amps:g} A로는 프로펠러를 {self.rpm[0]:.0f} rpm까지도 돌리지 못합니다. KV, VOLTAGE, MAX_CURRENT를 확인하세요.")
        j = ok[np.argmax(self.T[V][ok])]
        return self.T[V][j], self.rpm[j], I[j], U[j]

    def level(self, V, thrust, kv, resistance):
        """추력이 thrust(N)가 되는 회전수, 전류, 전력."""
        j = np.where(self.T[V] > thrust)[0]
        if not len(j):
            return None
        I, _, P = motor(self.Q[V], self.rpm, kv, resistance)
        return self.rpm[j[0]], I[j[0]], P[j[0]]
