#!/usr/bin/env python
"""Certify lower bounds for A003829.  usage: verify.py config.json [...]  |  verify.py --selftest

A configuration file has "n", "circles" (claimed count) and "points" (floats); search
outputs of kind "formal" also have exact generators ("order", "angles", "coef").

Method A (Krawczyk, every file). From the numeric points, list the unit circles through >=3 of
them. Unknowns: all points and centres. Impose as EXACT linear relations over Q(omega) every
equality u_e = omega^k u_f between incidence vectors u = point - centre (omega = e^{i pi/3});
solve them exactly; each remaining vector class g gives one equation |u_g|^2 = 1. A Krawczyk
interval test (mpmath.iv) proves that this square system has a true solution in a tiny box; on
that box all points and all centres are proved pairwise distinct. So a real configuration
with at least that many circles exists.  (It does not depend on the floats being exact.)

Method B (exact, formal files with order 4 or 6). Coordinates are computed exactly in the
field spanned by square roots of squarefree integers; |a|^2|b|^2|c|^2 = 4 cross^2 (circumradius
1) is tested exactly for triples, and points are compared exactly.

Both also recount the circles from the points alone over all pairs at high precision.
Lower bounds only; no optimality is claimed."""
import sys, json, itertools, copy, math
from fractions import Fraction as Fr
import numpy as np, mpmath as mp
from mpmath import iv
mp.mp.dps = 80; iv.dps = 60

# ---------- numeric circle finding ----------
def circles_np(P, tol=1e-8):
    out = []
    for i, j in itertools.combinations(range(len(P)), 2):
        d = P[j] - P[i]; L = abs(d)
        if L > 2 + 1e-9 or L < 1e-9: continue
        m = (P[i] + P[j]) / 2; h = math.sqrt(max(0, 1 - L * L / 4)); nn = 1j * d / L
        for c in (m + h * nn, m - h * nn):
            if any(abs(c - x[0]) < 1e-6 for x in out): continue
            on = [k for k in range(len(P)) if abs(abs(P[k] - c) - 1) < tol]
            if len(on) >= 3: out.append((c, on))
    return out

def recount_mp(P):
    """P: list of mpc at high precision -> number of distinct unit circles through >=3 points"""
    found = []
    for i, j in itertools.combinations(range(len(P)), 2):
        d = P[j] - P[i]; L = abs(d)
        if L > 2 + mp.mpf('1e-30'): continue
        m = (P[i] + P[j]) / 2; q = 1 - L * L / 4; h = mp.sqrt(q) if q > 0 else 0; nn = d / L * 1j
        for c in (m + h * nn, m - h * nn):
            if abs(complex(c) - complex(P[i])) > 1.5: continue
            if sum(1 for p in P if abs(abs(complex(p) - complex(c)) - 1) < 1e-6) < 3: continue
            if sum(1 for p in P if abs(abs(p - c) - 1) < mp.mpf('1e-30')) < 3: continue
            if all(abs(c - x) > mp.mpf('1e-20') for x in found): found.append(c)
    return len(found)

# ---------- Q(omega), omega^2 = omega - 1 ----------
def qm(a, b): return (a[0]*b[0] - a[1]*b[1], a[0]*b[1] + a[1]*b[0] + a[1]*b[1])
def qinv(a):
    nrm = a[0]*a[0] + a[0]*a[1] + a[1]*a[1]
    return ((a[0] + a[1]) / nrm, -a[1] / nrm)
def qsub(a, b): return (a[0] - b[0], a[1] - b[1])
ROOT6 = [(1,0),(0,1),(-1,1),(-1,0),(0,-1),(1,-1)]
def rref(rows, ncol):
    piv = {}                              # column -> reduced row (dict col->coef)
    for r in rows:
        r = dict(r)
        for c in [c for c in r if c in piv]:
            f = r.get(c)
            if f is None: continue
            for k, v in piv[c].items():
                x = qsub(r.get(k, (0,0)), qm(f, v))
                if x == (0,0): r.pop(k, None)
                else: r[k] = x
        if not r: continue
        p = max(r); inv = qinv(r[p]); r = {k: qm(inv, v) for k, v in r.items()}
        for c, row in piv.items():
            f = row.get(p)
            if f:
                for k, v in r.items():
                    x = qsub(row.get(k, (0,0)), qm(f, v))
                    if x == (0,0): row.pop(k, None)
                    else: row[k] = x
        piv[p] = r
    return piv

def krawczyk(pts):
    P = [complex(*p) for p in pts]; n = len(P)
    cs = circles_np(P); m = len(cs); N = n + m
    val = P + [c for c, _ in cs]
    om = complex(0.5, math.sqrt(3) / 2)
    reps = []; rows = []
    for k, (c, on) in enumerate(cs):
        for p in on:
            u = P[p] - c
            for (rp, rk, ru) in reps:
                t = next((t for t in range(6) if abs(u - om**t * ru) < 1e-8), None)
                if t is not None:
                    a, b = ROOT6[t]; r = {}
                    for idx, co in ((p, (1,0)), (n+k, (-1,0)), (rp, (-a,-b)), (n+rk, (a,b))):
                        x = r.get(idx, (0,0)); r[idx] = (x[0]+co[0], x[1]+co[1])
                    rows.append({i: (Fr(v[0]), Fr(v[1])) for i, v in r.items() if v != (0,0)})
                    break
            else:
                reps.append((p, k, u))
    piv = rref(rows, N)
    free = [i for i in range(N) if i not in piv]; d = len(free); G = len(reps)
    om_mp = mp.mpc(0.5, mp.sqrt(3) / 2); om_iv = iv.mpc(0.5, iv.sqrt(3) / 2)
    # each variable as a combination of free ones
    comb = [{free.index(i): (Fr(1), Fr(0))} if i not in piv else
            {free.index(k): (-v[0], -v[1]) for k, v in piv[i].items() if k != i} for i in range(N)]
    L = []
    for p, k, _ in reps:
        r = dict(comb[p])
        for j, v in comb[n+k].items():
            x = qsub(r.get(j, (0,0)), v); r[j] = x
        L.append({j: v for j, v in r.items() if v != (0,0)})
    num = lambda f, ctx: ctx.mpf(f.numerator) / ctx.mpf(f.denominator)
    Lm = [{j: num(v[0], mp.mp) + num(v[1], mp.mp) * om_mp for j, v in r.items()} for r in L]
    x = []
    for i in free: x += [mp.mpf(val[i].real), mp.mpf(val[i].imag)]
    def F_J(x, rows_, zero):
        F = []; J = []
        for r in rows_:
            u = zero
            for j, a in r.items(): u += a * (x[2*j] + (x[2*j+1]) * (1j if zero.__class__ is mp.mpc else iv.mpc(0, 1)))
            F.append(u.real**2 + u.imag**2 - 1)
            g = {}
            for j, a in r.items():
                w = u.real * a.real + u.imag * a.imag; z = u.imag * a.real - u.real * a.imag
                g[2*j] = 2 * w; g[2*j+1] = 2 * z
            J.append(g)
        return F, J
    Fv, J = F_J(x, Lm, mp.mpc(0))
    Jd = np.zeros((G, 2*d))
    for i, g in enumerate(J):
        for j, v in g.items(): Jd[i, j] = float(v)
    # column pivoting: choose G variables to solve for
    A = Jd.copy(); sel = []
    for step in range(G):
        norms = (A**2).sum(0); j = int(np.argmax(norms))
        if norms[j] < 1e-12: return dict(ok=False, why="equations dependent (rank %d < %d)" % (step, G))
        q = A[:, j] / math.sqrt(norms[j]); A -= np.outer(q, q @ A); sel.append(j)
    def square(J):
        M = mp.zeros(G, G)
        for i, g in enumerate(J):
            for a, j in enumerate(sel):
                if j in g: M[i, a] = g[j]
        return M
    for it in range(8):
        Fv, J = F_J(x, Lm, mp.mpc(0))
        if max(abs(f) for f in Fv) < mp.mpf('1e-70'): break
        dx = mp.lu_solve(square(J), mp.matrix(Fv))
        for a, j in enumerate(sel): x[j] -= dx[a]
    Y = np.linalg.inv(np.array([[float(v) for v in row] for row in square(J).tolist()]))
    rad = mp.mpf('1e-40')
    Li = [{j: num(v[0], iv) + num(v[1], iv) * om_iv for j, v in r.items()} for r in L]
    selset = set(sel)
    xc = [iv.mpf(v) for v in x]
    X = [iv.mpf([v - rad, v + rad]) if i in selset else iv.mpf(v) for i, v in enumerate(x)]
    Fc, _ = F_J(xc, Li, iv.mpc(0)); _, JX = F_J(X, Li, iv.mpc(0))
    nz = [[(i, iv.mpf(float(Y[a, i]))) for i in np.flatnonzero(np.abs(Y[a]) > 1e-12)] for a in range(G)]
    pos = {j: a for a, j in enumerate(sel)}
    D = iv.mpf([-rad, rad])
    for a in range(G):
        yf = iv.mpf(0); row = {a: iv.mpf(1)}
        for i, y in nz[a]:
            yf += y * Fc[i]
            for j, v in JX[i].items():
                if j in pos: row[pos[j]] = row.get(pos[j], iv.mpf(0)) - y * v
        acc = -yf
        for v in row.values(): acc += v * D
        K = xc[sel[a]] + acc
        if not (K.a > X[sel[a]].a and K.b < X[sel[a]].b): return dict(ok=False, why="Krawczyk inclusion failed")
    z = [iv.mpc(X[2*j], X[2*j+1]) for j in range(d)]
    V = []
    for c in comb:
        s = iv.mpc(0)
        for j, v in c.items(): s += (num(v[0], iv) + num(v[1], iv) * om_iv) * z[j]
        V.append(s)
    def apart(a, b):
        u = a - b; return (u.real**2 + u.imag**2).a > mp.mpf('1e-12')
    for i, j in itertools.combinations(range(n), 2):
        if not apart(V[i], V[j]): return dict(ok=False, why="points not separated")
    for i, j in itertools.combinations(range(m), 2):
        if not apart(V[n+i], V[n+j]): return dict(ok=False, why="centres not separated")
    zm = [mp.mpc(x[2*j], x[2*j+1]) for j in range(d)]
    Pm = [mp.fsum([(num(v[0], mp.mp) + num(v[1], mp.mp) * om_mp) * zm[j] for j, v in comb[i].items()]) for i in range(n)]
    return dict(ok=True, circles=m, recount=recount_mp(Pm), vars=2*d, eqs=G)

# ---------- exact arithmetic in Q(sqrt m : m squarefree, possibly negative not used) ----------
def sqfree(k):
    s, r, p = 1, 1, 2
    while p * p <= k:
        e = 0
        while k % p == 0: k //= p; e += 1
        s *= p ** (e // 2)
        if e % 2: r *= p
        p += 1
    return s, r * k
class R:
    def __init__(s, d=None): s.d = {k: v for k, v in (d or {}).items() if v}
    @staticmethod
    def q(x): return R({1: Fr(x)})
    @staticmethod
    def sqrt(x):
        x = Fr(x); assert x >= 0
        if x == 0: return R()
        a, r = sqfree(x.numerator * x.denominator); return R({r: Fr(a, x.denominator)})
    def __add__(s, o):
        d = dict(s.d)
        for k, v in o.d.items(): d[k] = d.get(k, 0) + v
        return R(d)
    def __neg__(s): return R({k: -v for k, v in s.d.items()})
    def __sub__(s, o): return s + (-o)
    def __mul__(s, o):
        d = {}
        for a, x in s.d.items():
            for b, y in o.d.items():
                g = math.gcd(a, b); k = (a // g) * (b // g); d[k] = d.get(k, 0) + x * y * g
        return R(d)
    def zero(s): return not s.d
    def mpf(s): return mp.fsum([mp.mpf(v.numerator) / v.denominator * mp.sqrt(k) for k, v in s.d.items()])
def cm(a, b): return (a[0]*b[0] - a[1]*b[1], a[0]*b[1] + a[1]*b[0])

def exact_points(cfg):
    order = cfg['order']; assert order in (4, 6)
    zeta = (R.q(Fr(1,2)), R.sqrt(Fr(3,4))) if order == 6 else (R(), R.q(1))
    zpow = [(R.q(1), R())]
    for _ in range(order - 1): zpow.append(cm(zpow[-1], zeta))
    half = order == 6
    def lat(a): return (R.q(a[0]) + R.q(a[1]) * zeta[0], R.q(a[1]) * zeta[1])
    Z = [(R.q(1), R())]
    for g in cfg['angles']:
        a, b = lat(g['a']), lat(g['b'])
        na = (a[0]*a[0] + a[1]*a[1]).d.get(1, Fr(0)); nb = (b[0]*b[0] + b[1]*b[1]).d.get(1, Fr(0))
        t2 = Fr(int(g['t2'])); k = t2 - na - nb
        disc = 4*na*nb - k*k; assert disc >= 0
        # b z = a (k + i s sqrt(disc)) / (2 |a|^2), so |a + b z|^2 = t2
        w = (R.q(k / (2*na)), R.q(Fr(g['s'], 1) / (2*na)) * R.sqrt(disc))
        bz = cm(a, w); inv = (b[0] * R.q(1/nb), -b[1] * R.q(1/nb)); z = cm(bz, inv)
        assert (z[0]*z[0] + z[1]*z[1] - R.q(1)).zero()
        assert abs(mp.mpc(z[0].mpf(), z[1].mpf()) - mp.expj(g['theta'])) < 1e-9
        Z.append(z)
    pts = []
    for co in cfg['coef']:
        s = (R(), R())
        for t, c in enumerate(co):
            if c:
                v = cm(zpow[t % order], Z[t // order]); s = (s[0] + R.q(c)*v[0], s[1] + R.q(c)*v[1])
        pts.append(s)
    return pts

def exact(cfg):
    P = exact_points(cfg); n = len(P)
    Pm = [mp.mpc(x.mpf(), y.mpf()) for x, y in P]
    for i, j in itertools.combinations(range(n), 2):
        if (P[i][0]-P[j][0]).zero() and (P[i][1]-P[j][1]).zero(): return dict(ok=False, why="repeated point")
    d2 = lambda i, j: (lambda x, y: x*x + y*y)(P[i][0]-P[j][0], P[i][1]-P[j][1])
    Pc = [complex(p) for p in Pm]; cs = circles_np(Pc)
    for c, on in cs:
        i, j = on[0], on[1]
        for k in on[2:]:
            ux, uy = P[j][0]-P[i][0], P[j][1]-P[i][1]; vx, vy = P[k][0]-P[i][0], P[k][1]-P[i][1]
            cr = ux*vy - uy*vx
            if cr.zero() or not (d2(i,j)*d2(j,k)*d2(k,i) - R.q(4)*cr*cr).zero(): return dict(ok=False, why="triple %s not unit" % on)
    # distinct circles: centres of verified triples, computed at 80 digits, pairwise separated
    cen = []
    for c, on in cs:
        a, b, cc = (Pm[t] for t in on[:3]); u, v = b - a, cc - a
        den = 2 * (u.real*v.imag - u.imag*v.real)
        o = a + mp.mpc(v.imag*abs(u)**2 - u.imag*abs(v)**2, u.real*abs(v)**2 - v.real*abs(u)**2) / den
        cen.append(o)
    if any(abs(x-y) < mp.mpf('1e-20') for x, y in itertools.combinations(cen, 2)): return dict(ok=False, why="centres coincide")
    return dict(ok=True, circles=len(cs), recount=recount_mp(Pm))

def verify(cfg, verbose=''):
    res = {}
    if cfg.get('kind') == 'formal' and cfg.get('order') in (4, 6): res['exact'] = exact(cfg)
    res['krawczyk'] = krawczyk(cfg['points'])
    good = [r for r in res.values() if r['ok'] and r['circles'] >= cfg['circles'] and r['recount'] >= cfg['circles']]
    status = '+'.join(k for k, r in res.items() if r in good) or 'FAILED'
    if verbose: print(verbose, 'n=%d claimed=%d' % (len(cfg['points']), cfg['circles']), status, res, flush=True)
    return status

def selftest(files):
    for f in files:
        cfg = json.load(open(f)); assert len(cfg['points']) == 9 and cfg['circles'] == 20
        assert verify(cfg, 'selftest a(9)>=20:') != 'FAILED'
        bad = copy.deepcopy(cfg); bad['kind'] = 'float'; bad['points'][0][0] += 1e-3
        assert verify(bad, 'selftest perturbed (must FAIL):') == 'FAILED'
        over = copy.deepcopy(cfg); over['circles'] = 21
        assert verify(over, 'selftest overclaim (must FAIL):') == 'FAILED'
    print('selftest passed')

if __name__ == '__main__':
    if sys.argv[1] == '--selftest': selftest(sys.argv[2:] or [sys.path[0] + '/configurations/n9.json'])
    else:
        for f in sys.argv[1:]: verify(json.load(open(f)), f)
