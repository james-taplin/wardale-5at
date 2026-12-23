"""5AT running-gear kinematics (pure Python, no Blender).

Side-elevation plane: u = along loco (+ = FORWARD), v = height above rail.
Origin u=0 at the driving axle. Units: mm, radians.
Wheel rolls forward => crank angle theta DECREASES with time.
Right-hand crank leads: theta_left = theta_right + pi/2.

Valve gear: Walschaerts, inside admission (radius rod at top of the
combination lever, valve spindle below it), as on the drawing.
"""
from math import sin, cos, atan2, hypot, pi, sqrt, asin, degrees, radians

# ---- fixed geometry (see DIMENSION_SHEET.md) ----
G = dict(
    r=400.0,            # crank throw (stroke 800 / 2)
    R_drv=940.0,        # coupled wheel radius (1880 dia)
    L=3195.0,           # connecting rod centres
    alpha=atan2(1073 - 940, 3150),  # cylinder axis incline (through driving axle)
    K=1470.0,           # inferred crosshead pin -> piston centre; swept-bogie clearance
    cylinder_offset=320.0, # concealed cylinder shifted along its axis, keeping bore/stroke/wheelbase
    xh_arm=420.0,       # crosshead pin -> crosshead-arm pin (perpendicular, downward)
    l_union=180.0,      # union link
    a_cl=169.0,         # comb. lever: radius-rod pin -> valve pin
    b_cl=1000.0,        # comb. lever: radius-rod pin -> union-link pin
    trunnion=(1590.0, 1552.0),  # expansion link trunnion
    f_foot=560.0,       # trunnion -> eccentric-rod pin on link tail (along arc)
    Rr=1770.0,          # radius rod: die -> comb-lever top (also link arc radius)
    e_ret=230.0,        # return crank throw (from axle centre)
    weighshaft=(1158.0, 1884.0),
    l_arm=741.0,        # reverse (weighshaft) arm
    l_lift=353.0,       # lifting link
    q_lift=250.0,       # lifting link pin, forward of die along radius rod
    lap=65.0, lead=7.0, exh_lap=18.0,
    axles={'lead': 2134.0, 'drv': 0.0, 'trail': -2578.0},
    bogie_axles=(5715.0, 3810.0), bogie_pivot=4763.0, R_bogie=457.0,
)
A = (0.0, G['R_drv'])           # driving axle centre
CA, SA = cos(G['alpha']), sin(G['alpha'])
AX = (CA, SA)                   # cylinder axis unit (forward/up)
NX = (-SA, CA)                  # normal (up)


def add(p, q, k=1.0):
    return (p[0] + k * q[0], p[1] + k * q[1])


def sub(p, q):
    return (p[0] - q[0], p[1] - q[1])


def ang(p, q):
    """angle of vector p->q in the (u,v) plane"""
    return atan2(q[1] - p[1], q[0] - p[0])


def crosshead_s(theta):
    """distance of crosshead pin from driving axle along the cylinder axis"""
    t = theta - G['alpha']
    r, L = G['r'], G['L']
    return r * cos(t) + sqrt(L * L - (r * sin(t)) ** 2)


def link_point(phi, d):
    """point on the curved expansion link at arc length d below trunnion
    (d<0 = above), link rotated by phi about trunnion. Arc centre lies
    FORWARD of the link (towards the combination lever) at radius Rr."""
    Rr = G['Rr']
    lx = Rr - Rr * cos(d / Rr)       # local forward
    ly = -Rr * sin(d / Rr)           # local up
    c, s = cos(phi), sin(phi)
    T = G['trunnion']
    return (T[0] + c * lx - s * ly, T[1] + s * lx + c * ly)


def newton(f, x0, tol=1e-9, it=300):
    x = list(x0)
    n = len(x)
    for _ in range(it):
        F = f(x)
        if max(abs(v) for v in F) < tol:
            return x
        J = []
        for j in range(n):
            h = 1e-6 * max(1.0, abs(x[j]))
            xp = x[:]
            xp[j] += h
            Fp = f(xp)
            J.append([(Fp[i] - F[i]) / h for i in range(n)])
        # J is column-major list; solve J^T-ish system via Gaussian elimination
        M = [[J[j][i] for j in range(n)] + [-F[i]] for i in range(n)]
        for c in range(n):
            p = max(range(c, n), key=lambda r_: abs(M[r_][c]))
            M[c], M[p] = M[p], M[c]
            for r_ in range(n):
                if r_ != c:
                    k = M[r_][c] / M[c][c]
                    for cc in range(c, n + 1):
                        M[r_][cc] -= k * M[c][cc]
        dx = [M[i][n] / M[i][i] for i in range(n)]
        # damp big steps so we stay on the physical branch
        big = max(abs(v) for v in dx)
        k = 1.0 if big < 50.0 else 50.0 / big
        x = [x[i] + k * dx[i] for i in range(n)]
    raise RuntimeError('newton failed: %r' % (f(x),))


class Gear:
    """Solves one side for a given reverser setting (arm angle gamma)."""

    def __init__(self, beta, gamma, valve_line=None):
        self.beta = beta          # return crank angle relative to main crank
        self.gamma = gamma        # reverse arm angle (0 = pointing forward)
        self.valve_line = valve_line  # (point, unit dir) of valve spindle path
        self._guess = None

    def W(self):
        S = G['weighshaft']
        return (S[0] + G['l_arm'] * cos(self.gamma), S[1] + G['l_arm'] * sin(self.gamma))

    def solve(self, theta):
        g = G
        C = (A[0] + g['r'] * cos(theta), A[1] + g['r'] * sin(theta))
        s = crosshead_s(theta)
        P = add(A, AX, s)                         # crosshead pin
        H = add(P, NX, -g['xh_arm'])              # crosshead arm pin
        E = (A[0] + g['e_ret'] * cos(theta + self.beta), A[1] + g['e_ret'] * sin(theta + self.beta))

        # link angle phi from eccentric rod (length fixed at mid position)
        def f_phi(x):
            F = link_point(x[0], g['f_foot'])
            return [hypot(*sub(F, E)) - self.l_ecc]
        phi = newton(f_phi, [self._guess[0] if self._guess else 0.0])[0]
        Wp = self.W()

        # unknowns: d (die arc pos), psi (comb lever angle), Tc(u,v)
        def f_all(x):
            d, psi, tu, tv = x
            D = link_point(phi, d)
            Tc = (tu, tv)
            dirl = (sin(psi), -cos(psi))          # down the comb. lever
            V = add(Tc, dirl, g['a_cl'])
            U = add(Tc, dirl, g['b_cl'])
            rr = sub(Tc, D)
            rrn = hypot(*rr)
            Q = add(D, (rr[0] / rrn, rr[1] / rrn), g['q_lift'])
            p0, vd = self.valve_line
            w = sub(V, p0)
            return [rrn - g['Rr'],
                    hypot(*sub(U, H)) - g['l_union'],
                    w[0] * vd[1] - w[1] * vd[0],      # V on valve line
                    hypot(*sub(Q, Wp)) - g['l_lift']]
        x0 = self._guess[1:] if self._guess else self.x0
        sol = newton(f_all, x0)
        self._guess = [phi] + sol
        d, psi, tu, tv = sol
        D = link_point(phi, d)
        Tc = (tu, tv)
        dirl = (sin(psi), -cos(psi))
        V = add(Tc, dirl, g['a_cl'])
        U = add(Tc, dirl, g['b_cl'])
        rr = sub(Tc, D)
        Q = add(D, (rr[0] / hypot(*rr), rr[1] / hypot(*rr)), g['q_lift'])
        p0, vd = self.valve_line
        xv = (V[0] - p0[0]) * vd[0] + (V[1] - p0[1]) * vd[1]   # valve displacement (+fwd)
        return dict(theta=theta, C=C, s=s, P=P, H=H, E=E, phi=phi, d=d, D=D,
                    Tc=Tc, V=V, U=U, Q=Q, W=Wp, psi=psi, xv=xv,
                    piston_s=s + g['K'],
                    rod_ang=ang(P, C), ecc_ang=ang(E, link_point(phi, g['f_foot'])),
                    rr_ang=ang(D, Tc), union_ang=ang(H, U), lift_ang=ang(Wp, Q),
                    F=link_point(phi, g['f_foot']))


def build_gear(beta, d_mid, gamma=None):
    """Create a Gear whose fixed lengths are set from the drawing pose:
    eccentric rod length from mid-swing, valve line through V at mid stroke.
    d_mid = die position used to choose the reverse-arm angle."""
    g = G
    # eccentric rod length: foot at phi=0 vs return-crank pin at theta = -pi/2
    # (main crank down = drawn pose) -> choose so link is central there
    th0 = -pi / 2 - 0.0
    E0 = (A[0] + g['e_ret'] * cos(th0 + beta), A[1] + g['e_ret'] * sin(th0 + beta))
    # centre the link swing: average over a revolution of the ideal length
    F0 = link_point(0.0, g['f_foot'])
    # use the mean of max/min E distance so swing is symmetric
    ds = []
    for k in range(360):
        th = radians(k)
        Ek = (A[0] + g['e_ret'] * cos(th + beta), A[1] + g['e_ret'] * sin(th + beta))
        ds.append(hypot(*sub(F0, Ek)))
    l_ecc = 0.5 * (max(ds) + min(ds))
    # valve line: through mean V position, parallel to cylinder axis.
    # Mean comb-lever top: radius rod from die (d_mid) at phi=0.
    D0 = link_point(0.0, d_mid)
    s_mid = sqrt(g['L'] ** 2 - g['r'] ** 2)
    P0 = add(A, AX, s_mid)
    H0 = add(P0, NX, -g['xh_arm'])
    U0 = (H0[0] + g['l_union'], H0[1] - 31.0)
    Tc0 = (U0[0], U0[1] + g['b_cl'])
    V0 = (U0[0], U0[1] + g['b_cl'] - g['a_cl'])
    gear = Gear(beta, 0.0, valve_line=(V0, AX))
    gear.l_ecc = l_ecc
    # reverse arm angle: lifting link must reach Q for d_mid at phi=0
    rr = sub(Tc0, D0)
    Q0 = add(D0, (rr[0] / hypot(*rr), rr[1] / hypot(*rr)), g['q_lift'])
    if gamma is None:
        # W = intersection of circle(weighshaft, l_arm) and circle(Q0, l_lift), the one above Q
        S = g['weighshaft']
        dx, dy = Q0[0] - S[0], Q0[1] - S[1]
        dd = hypot(dx, dy)
        r0, r1 = g['l_arm'], g['l_lift']
        aa = (r0 * r0 - r1 * r1 + dd * dd) / (2 * dd)
        hh = sqrt(max(0.0, r0 * r0 - aa * aa))
        mx, my = S[0] + aa * dx / dd, S[1] + aa * dy / dd
        cands = [(mx + hh * dy / dd, my - hh * dx / dd), (mx - hh * dy / dd, my + hh * dx / dd)]
        Wb = max(cands, key=lambda w: w[1])
        gamma = atan2(Wb[1] - S[1], Wb[0] - S[0])
    gear.gamma = gamma
    psi0 = atan2(Tc0[0] - U0[0], -(Tc0[1] - U0[1])) if False else 0.0
    gear.x0 = [d_mid, psi0, Tc0[0], Tc0[1]]
    return gear


def gear_at(d, valve_line):
    """gear at die position d (+ forward / - reverse) sharing a fixed valve line"""
    beta = pi / 2 - G['alpha']
    g = build_gear(beta, d)
    g.valve_line = valve_line
    return g


def events(gear, n=720, direction=1):
    """Simulate one revolution (forward running, theta decreasing).
    Returns valve displacement list and front/back cut-off fractions."""
    g = G
    rows = []
    th_start = g['alpha'] - pi / 2   # mid-stroke, crank down: matches the seed pose
    gear._guess = None
    for k in range(n + 1):
        th = th_start - direction * 2 * pi * k / n
        r_ = gear.solve(th)
        assert r_['U'][0] > r_['H'][0], 'union link flipped at k=%d' % k
        assert abs(r_['psi']) < radians(35), 'comb. lever leaning %.0f deg at k=%d' % (degrees(r_['psi']), k)
        rows.append(r_)
    s_max = max(r['s'] for r in rows)
    s_min = min(r['s'] for r in rows)
    stroke = s_max - s_min
    # inside admission: front port open to steam when xv > lap; back port when xv < -lap
    out = {}
    lap = g['lap']
    # front stroke: piston moving back from FDC (s max) -> cut-off when xv drops below lap
    for name, sign, start_at_max in (('front', +1, True), ('back', -1, False)):
        # find index of dead centre
        idx = max(range(len(rows)), key=lambda i: rows[i]['s']) if start_at_max else \
            min(range(len(rows)), key=lambda i: rows[i]['s'])
        lead = sign * rows[idx]['xv'] - lap
        cut = None
        for j in range(1, n // 2 + 20):
            r_ = rows[(idx + j) % (n + 1)]
            if sign * r_['xv'] < lap:
                travel = (s_max - r_['s']) if start_at_max else (r_['s'] - s_min)
                cut = travel / stroke
                break
        out[name] = dict(lead=lead, cutoff=cut)
    out['travel'] = max(r['xv'] for r in rows) - min(r['xv'] for r in rows)
    out['d_range'] = (min(r['d'] for r in rows), max(r['d'] for r in rows))
    out['phi_amp_deg'] = degrees(max(abs(r['phi']) for r in rows))
    out['rows'] = rows
    out['xv_mean'] = sum(r['xv'] for r in rows) / len(rows)
    return out


def centred_gear(beta, d_mid):
    """Build gear, then shift the valve line origin so the valve travel is
    centred (valve-chest centre = mean spindle position)."""
    gear = build_gear(beta, d_mid)
    m = events(gear, 180)['xv_mean']
    p0, vd = gear.valve_line
    gear.valve_line = ((p0[0] + m * vd[0], p0[1] + m * vd[1]), vd)
    return gear


if __name__ == '__main__':
    for beta in (pi / 2 - G['alpha'], -pi / 2 - G['alpha']):
        for d_mid in (300.0, -300.0):
            try:
                gear = centred_gear(beta, d_mid)
                ev = events(gear)
                print('beta=%+.0f d=%+.0f  front lead %.1f cut %s | back lead %.1f cut %s | travel %.0f phi %.1f d %s' % (
                    degrees(beta), d_mid, ev['front']['lead'], ev['front']['cutoff'] and round(ev['front']['cutoff'], 3),
                    ev['back']['lead'], ev['back']['cutoff'] and round(ev['back']['cutoff'], 3),
                    ev['travel'], ev['phi_amp_deg'], tuple(round(x) for x in ev['d_range'])))
            except Exception as ex:
                print('beta', degrees(beta), 'd', d_mid, 'FAILED', ex)
