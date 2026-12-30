// ortho.cpp : lays the signal units of dump.py again with as few corners and diagonals as possible (30.12.2026, asked by the project manager).
// ortho IN.txt OUT.txt SECONDS THREADS [SEED]
// One move: a unit is lifted and laid by A* on a 0.05 mm grid (5 copper layers, 8 directions, vias), other units are soft; every unit it runs into
// is lifted and laid again in turn. The move is kept only if nothing collides at the end and the sum of the costs went down.
// Cost, mm: length + diagonals DQ per mm on top + corners + vias; a course right beside a neighbour is a little cheaper, so lines gather in bundles.
#include <bits/stdc++.h>
#include <thread>
#include <mutex>
using namespace std; typedef double D; const D G = .05; const int NL = 5; const D EPS = 2e-4;
static D T90 = 1.2, T45 = 1.3, DQ = 1.8, VT = 6, VM = 3, HUG = .9, SOFT = .3, WH = 1.1;
struct Pt { D x, y; };
struct Ob { int type; Pt a, b; D r; vector<Pt> z; int mask, net, kind, via, pad, u201, adc; D x0, y0, x1, y1; };
struct Leg { int l; Pt p; };                              // corners of the course; a change of layer between two equal points = via
struct Un { int net, kind; D w; Pt A, B; int am, bm; vector<Leg> old; D ea[4], eb[4]; bool pa, pb; };
typedef shared_ptr<vector<Leg>> Path;
static vector<Ob> O; static vector<Un> U; static D UB[4], EB[4]; static vector<vector<int>> BK; static int BX, BY; static const D BS = 2;
static D segd(Pt p, Pt a, Pt b) { D dx = b.x - a.x, dy = b.y - a.y, L = dx * dx + dy * dy, t = L > 0 ? max(0., min(1., ((p.x - a.x) * dx + (p.y - a.y) * dy) / L)) : 0; return hypot(p.x - a.x - t * dx, p.y - a.y - t * dy); }
static D cr(Pt a, Pt b, Pt c) { return (b.x - a.x) * (c.y - a.y) - (b.y - a.y) * (c.x - a.x); }
static D ss(Pt a, Pt b, Pt c, Pt d) { D p = cr(a, b, c), q = cr(a, b, d), r = cr(c, d, a), s = cr(c, d, b); if (((p > 0) != (q > 0)) && ((r > 0) != (s > 0)) && fabs(p) + fabs(q) > 1e-12) return 0; return min(min(segd(c, a, b), segd(d, a, b)), min(segd(a, c, d), segd(b, c, d))); }
static bool inpoly(const vector<Pt> &z, Pt p) { bool in = false; for (size_t i = 0, j = z.size() - 1; i < z.size(); j = i++) if ((z[i].y > p.y) != (z[j].y > p.y) && p.x < (z[j].x - z[i].x) * (p.y - z[i].y) / (z[j].y - z[i].y) + z[i].x) in = !in; return in; }
static D obd(const Ob &o, Pt a, Pt b) {                 // distance from a segment to the copper of an obstacle
    if (o.type == 0) return ss(a, b, o.a, o.b) - o.r;
    if (o.type == 1) { if (min(a.x, b.x) >= o.a.x && max(a.x, b.x) <= o.b.x && min(a.y, b.y) >= o.a.y && max(a.y, b.y) <= o.b.y) return -1; Pt c[4] = {o.a, {o.b.x, o.a.y}, o.b, {o.a.x, o.b.y}}; D m = 1e9; for (int i = 0; i < 4; i++) m = min(m, ss(a, b, c[i], c[(i + 1) % 4])); return m - o.r; }
    if (inpoly(o.z, a)) return -1; D m = 1e9; for (size_t i = 0; i < o.z.size(); i++) m = min(m, ss(a, b, o.z[i], o.z[(i + 1) % o.z.size()])); return m;
}
static bool inU(Pt p) { return p.x > UB[0] && p.x < UB[2] && p.y > UB[1] && p.y < UB[3]; }
static bool segU(Pt a, Pt b, D r = 0) { return max(a.x, b.x) + r > UB[0] && min(a.x, b.x) - r < UB[2] && max(a.y, b.y) + r > UB[1] && min(a.y, b.y) - r < UB[3]; }
static vector<vector<Pt>> AD;     // fast ADCs and DACs: a through via there keeps 0.1 mm to copper, 0.2 mm from its hole
static bool inA(Pt p) { for (auto &q : AD) { if (fabs(p.x - q[0].x) > 15 || fabs(p.y - q[0].y) > 15) continue; if (inpoly(q, p)) return true; for (size_t i = 0; i < q.size(); i++) if (segd(p, q[i], q[(i + 1) % q.size()]) < .185) return true; } return false; }
static D inner(int m1, int m2) { return m1 == 1 || m2 == 1 ? .15 : m1 == 2 || m2 == 2 ? .13 : .1; }   // under the FPGA: 0.1 mm, holes 0.2 mm
// gap a piece of a unit needs to an obstacle. mv: 0 track, 1 through via, 2 microvia
static D need(int kind, int mv, bool mineU, const Ob &o, bool mineA = false) {
    if (o.kind == 1) return .5; if (mineU && o.u201) return inner(mv, o.via); if ((o.adc && o.via == 1) || (mv == 1 && mineA)) return .15;
    if ((kind == 3 || o.kind == 3) && mv == 0 && !o.via && !o.pad && o.type == 0 && o.net >= 0) return .28; return .2; }
static D need2(int k1, int m1, int k2, int m2, bool bothU, bool ad = false) { if (bothU) return inner(m1, m2); if (ad) return .15; if ((k1 == 3 || k2 == 3) && !m1 && !m2) return .28; return .2; }
struct Piece { int m; Pt a, b; D r; int mask; };           // m 0 track 1 through 2 micro
static void pieces(const vector<Leg> &p, D w, vector<Piece> &out) {
    out.clear(); for (size_t i = 0; i + 1 < p.size(); i++) {
        if (p[i].l == p[i + 1].l) { if (hypot(p[i].p.x - p[i + 1].p.x, p[i].p.y - p[i + 1].p.y) > 1e-6) out.push_back({0, p[i].p, p[i + 1].p, w / 2, 1 << p[i].l}); }
        else { int a = min(p[i].l, p[i + 1].l), b = max(p[i].l, p[i + 1].l); bool mi = (a == 0 && b == 1) || (a == 3 && b == 4); out.push_back({mi ? 2 : 1, p[i].p, p[i].p, mi ? .125 : .2, mi ? (1 << a | 1 << b) : 31}); } } }
static D cost(const vector<Leg> &p) {
    D c = 0; int pd = -1; Pt q{0, 0}; D ux = 0, uy = 0; bool have = false;
    for (size_t i = 0; i + 1 < p.size(); i++) {
        if (p[i].l != p[i + 1].l) { int a = min(p[i].l, p[i + 1].l), b = max(p[i].l, p[i + 1].l); c += ((a == 0 && b == 1) || (a == 3 && b == 4)) ? VM : VT; have = false; continue; }
        D dx = p[i + 1].p.x - p[i].p.x, dy = p[i + 1].p.y - p[i].p.y, L = hypot(dx, dy); if (L < 1e-3) continue; dx /= L; dy /= L; c += L;
        D s = min(fabs(dx), fabs(dy)); if (s > .06) c += L * DQ; 
        if (have) { D an = fabs(atan2(ux * dy - uy * dx, ux * dx + uy * dy)) * 180 / M_PI; if (an > 3) c += an < 60 ? T45 : T90 * max(1., an / 90) + (L < .25 ? .4 : 0); }
        ux = dx; uy = dy; have = true; }
    (void)pd; (void)q; return c; }
static bool clashUU(int i, const vector<Piece> &a, int j, const vector<Piece> &b, D tol = EPS) {
    bool same = U[i].net == U[j].net; if (same) return false;
    for (auto &p : a) for (auto &q : b) if (p.mask & q.mask) {
        D n = need2(U[i].kind, p.m, U[j].kind, q.m, segU(p.a, p.b, p.r) && segU(q.a, q.b, q.r), (p.m == 1 && inA(p.a)) || (q.m == 1 && inA(q.a))) + p.r + q.r - tol;
        if (min(p.a.x, p.b.x) - max(q.a.x, q.b.x) > n || min(q.a.x, q.b.x) - max(p.a.x, p.b.x) > n || min(p.a.y, p.b.y) - max(q.a.y, q.b.y) > n || min(q.a.y, q.b.y) - max(p.a.y, p.b.y) > n) continue;
        if (ss(p.a, p.b, q.a, q.b) < n) return true; }
    return false; }
static vector<char> NU; static vector<const void *> ORIG;      // units laid from nothing: until then nobody sees them
struct Near { vector<int> id; };
static void around(D x0, D y0, D x1, D y1, vector<int> &out, vector<int> &st, int &sv) {
    sv++; out.clear(); for (int i = max(0, (int)(x0 / BS)); i <= min(BX - 1, (int)(x1 / BS)); i++) for (int j = max(0, (int)(y0 / BS)); j <= min(BY - 1, (int)(y1 / BS)); j++) for (int k : BK[j * BX + i]) if (st[k] != sv) { st[k] = sv; if (O[k].x1 >= x0 && O[k].x0 <= x1 && O[k].y1 >= y0 && O[k].y0 <= y1) out.push_back(k); } }
static const int DX[8] = {1, 1, 0, -1, -1, -1, 0, 1}, DY[8] = {0, 1, 1, 1, 0, -1, -1, -1};
struct Eng {
    mt19937 rng; vector<int> st; int sv = 0; int W = 0, H = 0; int X0, Y0; size_t cap = 0;
    vector<float> soft[NL], vsoft[3], g; vector<float> pre[NL][4]; vector<int> blk[NL][4]; vector<vector<unsigned>> bq, bh; vector<float> lb; vector<unsigned char> hard[NL], vhard[3], hug[NL]; vector<int> stamp[NL], from, ver; vector<char> opn; int cv = 0; vector<int> near; long pops = 0;
    Eng(int s) : rng(s), st(O.size(), 0) {}
    void dilate(const function<D(Pt)> &dist, D x0, D y0, D x1, D y1, D R, const function<void(int, Pt)> &f) {
        int i0 = max(0, (int)ceil((x0 - R) / G) - X0), i1 = min(W - 1, (int)floor((x1 + R) / G) - X0), j0 = max(0, (int)ceil((y0 - R) / G) - Y0), j1 = min(H - 1, (int)floor((y1 + R) / G) - Y0);
        for (int j = j0; j <= j1; j++) for (int i = i0; i <= i1; i++) { Pt p{(i + X0) * G, (j + Y0) * G}; if (dist(p) < R) f(j * W + i, p); } }
    void capsule(Pt a, Pt b, D R, const function<void(int, Pt)> &f) {
        D L = hypot(a.x - b.x, a.y - b.y); int n = (min(fabs(a.x - b.x), fabs(a.y - b.y)) < .05) ? 1 : max(1, (int)ceil(L / 1.)); for (int k = 0; k < n; k++) { Pt p{a.x + (b.x - a.x) * k / n, a.y + (b.y - a.y) * k / n}, q{a.x + (b.x - a.x) * (k + 1) / n, a.y + (b.y - a.y) * (k + 1) / n};
            dilate([&](Pt z) { return segd(z, p, q); }, min(p.x, q.x), min(p.y, q.y), max(p.x, q.x), max(p.y, q.y), R - EPS, f); } }
    void hugmark(Pt a, Pt b, D off, int l) {
        if (hypot(a.x - b.x, a.y - b.y) < .6) return; bool h = fabs(a.y - b.y) < .004, v = fabs(a.x - b.x) < .004; if (!h && !v) return;
        for (int s = -1; s <= 1; s += 2) { if (h) { D y = a.y + s * off; int j = (s > 0 ? (int)ceil(y / G - .02) : (int)floor(y / G + .02)) - Y0; if (j < 0 || j >= H) continue; for (int i = max(0, (int)ceil(min(a.x, b.x) / G) - X0); i <= min(W - 1, (int)floor(max(a.x, b.x) / G) - X0); i++) hug[l][j * W + i] |= 1; }
            else { D x = a.x + s * off; int i = (s > 0 ? (int)ceil(x / G - .02) : (int)floor(x / G + .02)) - X0; if (i < 0 || i >= W) continue; for (int j = max(0, (int)ceil(min(a.y, b.y) / G) - Y0); j <= min(H - 1, (int)floor(max(a.y, b.y) / G) - Y0); j++) hug[l][j * W + i] |= 2; } } }
    // lays unit u; others[i] = course of unit i, heavy[i] = how much dearer it is to run into it
    bool route(int u, const vector<Path> &cur, const vector<float> &heavy, D margin, D marg, D top, vector<Leg> &out) {
        const Un &n = U[u]; D x0 = min(n.A.x, n.B.x), x1 = max(n.A.x, n.B.x), y0 = min(n.A.y, n.B.y), y1 = max(n.A.y, n.B.y);
        if (cur[u]) for (auto &q : *cur[u]) x0 = min(x0, q.p.x), x1 = max(x1, q.p.x), y0 = min(y0, q.p.y), y1 = max(y1, q.p.y);
        x0 = max(EB[0] + .4, x0 - margin); x1 = min(EB[2] - .4, x1 + margin); y0 = max(EB[1] + .4, y0 - margin); y1 = min(EB[3] - .4, y1 + margin);
        X0 = (int)floor(x0 / G); Y0 = (int)floor(y0 / G); W = (int)ceil(x1 / G) - X0 + 1; H = (int)ceil(y1 / G) - Y0 + 1; size_t S = (size_t)W * H; if (S > 2600000) return false;
        for (int l = 0; l < NL; l++) { soft[l].assign(S, 0); hard[l].assign(S, 0); hug[l].assign(S, 0); stamp[l].assign(S, -1); } for (int k = 0; k < 3; k++) { vsoft[k].assign(S, 0); vhard[k].assign(S, 0); }
        around(x0 - .8, y0 - .8, x1 + .8, y1 + .8, near, st, sv); D hw = n.w / 2; const D VR[3] = {.2, .125, .125}; const int VK[3] = {31, 3, 24};
        for (int k : near) { const Ob &o = O[k]; auto box = [&](D R, const function<void(int, Pt)> &f) { if (o.type == 0) capsule(o.a, o.b, o.r + R, f); else if (o.type == 1) dilate([&](Pt z) { return max(0., hypot(max({o.a.x - z.x, 0., z.x - o.b.x}), max({o.a.y - z.y, 0., z.y - o.b.y})) - o.r); }, o.a.x - o.r, o.a.y - o.r, o.b.x + o.r, o.b.y + o.r, R - EPS, f); else dilate([&](Pt z) { return obd(o, z, z); }, o.x0, o.y0, o.x1, o.y1, R - EPS, f); };
            if (o.net == n.net) {                            // own copper: no second track along it, no via on it
                if (o.pad) { box(.02, [&](int c, Pt) { for (int q = 0; q < 3; q++) if (o.mask & VK[q]) vhard[q][c] = 1; }); continue; }
                box(o.via ? .02 : hw, [&](int c, Pt) { for (int l = 0; l < NL; l++) if (o.mask >> l & 1) soft[l][c] += .25; for (int q = 0; q < 3; q++) if (o.mask & VK[q]) vhard[q][c] = 1; }); continue; }
            D far = need(n.kind, 0, false, o), nr = need(n.kind, 0, true, o); for (int l = 0; l < NL; l++) if (o.mask >> l & 1) {
                auto *h = &hard[l][0]; if (far == nr) box(far + hw + marg, [&](int c, Pt) { h[c] = 1; }); else box(far + hw + marg, [&](int c, Pt p) { if (!h[c]) { if (!inU(p)) h[c] = 1; else if (obd(o, p, p) < nr + hw + marg - EPS) h[c] = 1; } });
                if (o.type == 0 && !o.via && !o.pad) hugmark(o.a, o.b, far + hw + o.r, l); }
            for (int q = 0; q < 3; q++) if (o.mask & VK[q]) { D f = need(n.kind, q ? 2 : 1, false, o), m = need(n.kind, q ? 2 : 1, true, o); auto *h = &vhard[q][0]; box(f + VR[q], [&](int c, Pt p) { if (!h[c]) { D w = 9; if (inU(p)) w = min(w, m); if (!q && f < .3 && inA(p)) w = min(w, .15); if (w > 8 || obd(o, p, p) < w + VR[q] - EPS) h[c] = 1; } }); } }
        vector<Piece> pc; for (size_t j = 0; j < U.size(); j++) { if ((int)j == u || !cur[j] || (NU[j] && cur[j].get() == ORIG[j])) continue; auto &q = *cur[j]; D a = 1e9, b = 1e9, c = -1e9, d = -1e9; for (auto &z : q) a = min(a, z.p.x), b = min(b, z.p.y), c = max(c, z.p.x), d = max(d, z.p.y);
            if (a > x1 + .8 || c < x0 - .8 || b > y1 + .8 || d < y0 - .8) continue; pieces(q, U[j].w, pc); bool same = U[j].net == n.net; float P = SOFT * heavy[j]; int sid = (int)j;
            for (auto &z : pc) { bool zu = segU(z.a, z.b); D f = same ? 0 : need2(n.kind, 0, U[j].kind, z.m, false);
                if (same) { D ex = .45; for (int l = 0; l < NL; l++) if (z.mask >> l & 1) capsule(z.a, z.b, z.r + hw, [&](int c, Pt p) { if (hypot(p.x - n.A.x, p.y - n.A.y) > ex && hypot(p.x - n.B.x, p.y - n.B.y) > ex && stamp[l][c] != sid) { stamp[l][c] = sid; soft[l][c] += .5; } }); for (int k = 0; k < 3; k++) if (z.mask & VK[k]) capsule(z.a, z.b, z.r + VR[k] + (z.m ? .2 : 0), [&](int c, Pt) { vhard[k][c] = 1; }); continue; }
                for (int l = 0; l < NL; l++) if (z.mask >> l & 1) { capsule(z.a, z.b, z.r + hw + f, [&](int c, Pt p) { if (stamp[l][c] != sid && (!zu || !inU(p) || segd(p, z.a, z.b) < z.r + hw + inner(0, z.m) - EPS)) { stamp[l][c] = sid; soft[l][c] += P; } }); if (!z.m) hugmark(z.a, z.b, f + hw + z.r, l); }
                for (int k = 0; k < 3; k++) if (z.mask & VK[k]) capsule(z.a, z.b, z.r + VR[k] + .2, [&](int c, Pt p) { if (!zu || !inU(p) || segd(p, z.a, z.b) < z.r + VR[k] + .15 - EPS) vsoft[k][c] += 12 * P; }); } }
        size_t N = S * NL * 8; if (N > cap) { cap = N; g.assign(N, 0); from.assign(N, 0); ver.assign(N, 0); cv = 0; opn.assign(N, 0); } cv++;
        auto cell = [&](Pt p) { return pair<int, int>((int)lround(p.x / G) - X0, (int)lround(p.y / G) - Y0); }; auto a = cell(n.A), b = cell(n.B); if (a == b) return false;
        int qi = 0; const float QS = 20; for (auto &z : bq) z.clear(); if (bq.size() < 40) bq.resize(40); int bx = b.first, by = b.second; const int m1 = (int)(.4 / G + .5);
        // lower bound: the way to the goal on all layers without the price of corners
        int bq0 = b.second * W + b.first; { size_t M = S * NL; if (lb.size() < M) lb.resize(M); fill(lb.begin(), lb.begin() + M, 1e9f); const float QS = 20; for (auto &z : bh) z.clear(); auto pu = [&](size_t s, float c) { if (c >= lb[s] - 1e-5f || c > top) return; lb[s] = c; size_t k = (size_t)(c * QS); if (k >= bh.size()) bh.resize(k + 64); bh[k].push_back((unsigned)s); };
            for (int l = 0; l < NL; l++) if (n.bm >> l & 1) pu((size_t)bq0 * NL + l, 0); if (n.pb && (n.bm & 3) == 1) pu((size_t)bq0 * NL + 1, VM); if (n.pb && (n.bm & 24) == 16) pu((size_t)bq0 * NL + 3, VM);
            for (size_t k = 0; k < bh.size(); k++) for (size_t z = 0; z < bh[k].size(); z++) { unsigned s = bh[k][z]; float c = lb[s]; if ((size_t)(c * QS) < k) continue; int l = s % NL; size_t o = s / NL; int x = o % W, y = o / W; if (hard[l][o] && (int)o != bq0) continue; float en = soft[l][o]; for (int d = 0; d < 8; d++) { int ex = x + DX[d], ey = y + DY[d]; if (ex < 0 || ey < 0 || ex >= W || ey >= H) continue; pu(((size_t)ey * W + ex) * NL + l, c + en + (float)(d & 1 ? G * 1.41421356 * (1 + DQ) : G * .98)); }
                if (!vhard[0][o]) for (int m = 0; m < NL; m++) if (m != l) pu(o * NL + m, c + VT + vsoft[0][o]); if (l < 2 && !vhard[1][o]) pu(o * NL + 1 - l, c + VM + vsoft[1][o]); if (l > 2 && !vhard[2][o]) pu(o * NL + 7 - l, c + VM + vsoft[2][o]); } }
        auto he = [&](int x, int y, int l) { return lb[((size_t)y * W + x) * NL + l]; };
        // run of k cells from (x, y) on layer l in direction d; < 0 = blocked. near a terminal pad the first cells are free of the own pad only
        // running sums along the four axes: cost and number of blocked cells, so that a run of any length is one subtraction
        for (int l = 0; l < NL; l++) for (int z = 0; z < 4; z++) { auto &A = pre[l][z]; auto &B = blk[l][z]; if (A.size() < S) A.resize(S), B.resize(S); int dx = DX[z], dy = DY[z]; D u = G * (z & 1 ? 1.41421356 * (1 + DQ) : 1); int hb = z == 0 ? 1 : z == 2 ? 2 : 0; long of = (long)dy * W + dx;
            for (int y = 0; y < H; y++) for (int q = 0; q < W; q++) { int x = z == 3 ? W - 1 - q : q; size_t o = (size_t)y * W + x; bool in = x - dx >= 0 && x - dx < W && y - dy >= 0; A[o] = (in ? A[o - of] : 0) + (float)((hug[l][o] & hb ? HUG * u : u) + soft[l][o]); B[o] = (in ? B[o - of] : 0) + hard[l][o]; } }
        auto run = [&](int x, int y, int l, int d, int k) -> D { int dx = DX[d], dy = DY[d], ex = x + dx * k, ey = y + dy * k; if (ex < 0 || ey < 0 || ex >= W || ey >= H) return -1; size_t o = (size_t)y * W + x, e = (size_t)ey * W + ex; int z = d & 3; if (d < 4) return blk[l][z][e] != blk[l][z][o] ? -1 : pre[l][z][e] - pre[l][z][o]; long of = (long)DY[z] * W + DX[z]; bool a = ex - DX[z] >= 0 && ex - DX[z] < W && ey - DY[z] >= 0; int be = a ? blk[l][z][e - of] : 0; D pe = a ? pre[l][z][e - of] : 0; return blk[l][z][o - of] != be ? -1 : pre[l][z][o - of] - pe; };
        const D WX = hypot(n.A.x - n.B.x, n.A.y - n.B.y) > 22 ? WH + .1 : (D)WH;
        auto push = [&](int x, int y, int l, int d, float c, int fr) { size_t s = (((size_t)y * W + x) * NL + l) * 8 + d; if (ver[s] == cv && g[s] <= c) return; float f = c + he(x, y, l); if (f > top) return; ver[s] = cv; g[s] = c; from[s] = fr; opn[s] = 1; size_t k = (size_t)((c + WX * (f - c)) * QS); if ((int)k < qi) k = qi; if (k >= bq.size()) bq.resize(k + 64); bq[k].push_back((unsigned)s); };
        auto cells = [&](D mm) { return max(1, (int)ceil(mm / G - 1e-6)); };
        auto startl = [&](int x, int y, int l, D c0, int code) { for (int d = 0; d < 8; d += 2) { int k = cells(n.ea[d / 2]); D r = run(x, y, l, d, k); if (r >= 0) push(x + DX[d] * k, y + DY[d] * k, l, d, c0 + r, code); } };
        size_t ac = (size_t)a.second * W + a.first, bc = (size_t)b.second * W + b.first; bool mA[2] = {n.pa && (n.am & 3) == 1 && !viaown(n, n.A, 0), n.pa && (n.am & 24) == 16 && !viaown(n, n.A, 1)}, mB[2] = {n.pb && (n.bm & 3) == 1 && !viaown(n, n.B, 0), n.pb && (n.bm & 24) == 16 && !viaown(n, n.B, 1)};
        for (int l = 0; l < NL; l++) if (n.am >> l & 1) startl(a.first, a.second, l, 0, -1 - l); if (mA[0]) startl(a.first, a.second, 1, VM, -11); if (mA[1]) startl(a.first, a.second, 3, VM, -13);
        float best = 1e9; int bs = -1; int gl = n.bm | (mB[0] ? 2 : 0) | (mB[1] ? 8 : 0); long lim = 700000 + (long)(1.5e5 * max(0., hypot(n.A.x - n.B.x, n.A.y - n.B.y) - 10)), cnt = 0;
        while (true) { while (qi < (int)bq.size() && bq[qi].empty()) qi++; if (qi >= (int)bq.size() || bs >= 0) break; unsigned s = bq[qi].back(); bq[qi].pop_back(); if (g[s] < 0) continue; if (++cnt > lim) { pops += cnt; return false; } int d = s & 7, l = (s >> 3) % NL; size_t c = (s >> 3) / NL; int x = c % W, y = c / W; float gc = g[s]; if (!opn[s]) continue; opn[s] = 0; if (from[s] < -20) continue;
            if (c == bc) { if ((gl >> l & 1) && !(d & 1)) { float t = gc + (n.bm >> l & 1 ? 0 : VM); if (t < best) best = t, bs = s; } continue; }
            D r = run(x, y, l, d, 1); if (r >= 0) push(x + DX[d], y + DY[d], l, d, gc + r, s);
            for (int z = -2; z <= 2; z++) if (z) { int e = (d + z) & 7; int k = m1; if (abs(x - bx) <= k && abs(y - by) <= k && e % 2 == 0) { int q = (e == 0 ? bx - x : e == 4 ? x - bx : e == 2 ? by - y : y - by); bool on = (e & 3) == 0 ? y == by : x == bx; if (on && q > 0 && q < k && q >= cells(n.eb[((e + 4) & 7) / 2])) k = q; } D q = run(x, y, l, e, k); if (q >= 0) push(x + DX[e] * k, y + DY[e] * k, l, e, gc + q + (abs(z) == 1 ? T45 : T90), s); }
            auto via = [&](int k, int l2, D vc) { if (vhard[k][c]) return; D w = vc + vsoft[k][c]; for (int e = 0; e < 8; e += 2) { int m = cells(.4); D q = run(x, y, l2, e, m); if (q >= 0) push(x + DX[e] * m, y + DY[e] * m, l2, e, gc + w + q + (e == d ? 0 : .35), s); } };
            if (!(d & 1)) { for (int l2 = 0; l2 < NL; l2++) if (l2 != l) { int k = l + l2 == 1 ? 1 : l + l2 == 7 ? 2 : 0; if (k) via(k, l2, VM); else via(0, l2, VT); } } }
        pops += cnt; if (bs < 0) return false; (void)ac;
        // back along the states
        vector<Leg> p; auto at = [&](size_t s) { size_t c = (s >> 3) / NL; return Leg{(int)((s >> 3) % NL), {((int)(c % W) + X0) * G, ((int)(c / W) + Y0) * G}}; };
        int s = bs; Leg e = at(s); if (!(n.bm >> e.l & 1)) p.push_back({e.l == 1 ? 0 : 4, n.B}); p.push_back(e); int sd = s & 7; (void)sd;
        while (true) { int f = from[s]; Leg c = at(s); if (f < 0) { int l = f <= -10 ? (f == -11 ? 1 : 3) : -1 - f; p.push_back({l, {(a.first + X0) * G, (a.second + Y0) * G}}); if (f <= -10) p.push_back({l == 1 ? 0 : 4, n.A}); break; } Leg q = at(f); if (q.l != c.l) p.push_back({c.l, q.p}); p.push_back(q); s = f; }
        reverse(p.begin(), p.end()); tidy(p); fit(p, n.A, n.B); out = p; return true; }
    static bool viaown(const Un &n, Pt p, int side) { for (int i = max(0, (int)(p.x / BS) - 1); i <= min(BX - 1, (int)(p.x / BS) + 1); i++) for (int j = max(0, (int)(p.y / BS) - 1); j <= min(BY - 1, (int)(p.y / BS) + 1); j++) for (int k : BK[j * BX + i]) { const Ob &o = O[k]; int m = side ? 24 : 3; if (!(o.mask & m)) continue; if (o.net == n.net) { if (o.via && hypot(o.a.x - p.x, o.a.y - p.y) < .55) return true; continue; } if (obd(o, p, p) < need(n.kind, 2, inU(p), o) + .125 - EPS && (o.mask & (side ? 8 : 2))) return true; } return false; }
    static void tidy(vector<Leg> &p) { vector<Leg> o; for (auto &q : p) { if (!o.empty() && o.back().l == q.l && hypot(o.back().p.x - q.p.x, o.back().p.y - q.p.y) < 1e-7) continue; while (o.size() >= 2 && o.back().l == q.l && o[o.size() - 2].l == q.l) { Pt a = o[o.size() - 2].p, b = o.back().p; D L = hypot(b.x - a.x, b.y - a.y) * hypot(q.p.x - b.x, q.p.y - b.y); if (fabs(cr(a, b, q.p)) < 1e-6 * max(L, 1.) && (b.x - a.x) * (q.p.x - b.x) + (b.y - a.y) * (q.p.y - b.y) >= 0) o.pop_back(); else break; } o.push_back(q); } p = o; }
    static void fit(vector<Leg> &p, Pt A, Pt B) {            // the ends stand off the grid by up to half a cell: first and last leg go through them
        auto slide = [&](size_t i, size_t j, size_t k, Pt T) {   // leg i-j now runs through T; corner j moves along leg j-k
            D dx = p[j].p.x - p[i].p.x, dy = p[j].p.y - p[i].p.y; bool last = (k >= p.size()) || p[k].l != p[j].l; if (fabs(dx) > fabs(dy) * 50) { D s = T.y - p[j].p.y; if (last || fabs(s) < 1e-9) return; D ex = p[k].p.x - p[j].p.x, ey = p[k].p.y - p[j].p.y; if (fabs(ey) > 1e-9) { p[j].p.x += ex / ey * s; p[j].p.y += s; } }
            else if (fabs(dy) > fabs(dx) * 50) { D s = T.x - p[j].p.x; if (last || fabs(s) < 1e-9) return; D ex = p[k].p.x - p[j].p.x, ey = p[k].p.y - p[j].p.y; if (fabs(ex) > 1e-9) { p[j].p.y += ey / ex * s; p[j].p.x += s; } } };
        size_t i = 0; while (i + 1 < p.size() && p[i].l != p[i + 1].l) { p[i].p = A; i++; } if (i + 2 < p.size() && p[i + 1].l == p[i].l) slide(i, i + 1, i + 2, A); p[i].p = A;
        reverse(p.begin(), p.end()); i = 0; while (i + 1 < p.size() && p[i].l != p[i + 1].l) { p[i].p = B; i++; } if (i + 2 < p.size() && p[i + 1].l == p[i].l) slide(i, i + 1, i + 2, B); p[i].p = B; reverse(p.begin(), p.end()); }
    bool legal(int u, const vector<Leg> &p, D tol = 3e-4, int *cnt = nullptr) { vector<Piece> pc; pieces(p, U[u].w, pc); for (auto &z : pc) { around(min(z.a.x, z.b.x) - .9, min(z.a.y, z.b.y) - .9, max(z.a.x, z.b.x) + .9, max(z.a.y, z.b.y) + .9, near, st, sv); for (int k : near) { const Ob &o = O[k]; if (!(o.mask & z.mask) || o.net == U[u].net) continue; if (obd(o, z.a, z.b) - z.r < need(U[u].kind, z.m, segU(z.a, z.b, z.r), o, z.m == 1 && inA(z.a)) - tol) { if (!cnt) return false; if (o.type != 2) ++*cnt; } } } return true; }
};
static vector<Path> C; static mutex MX; static atomic<long> tries(0), wins(0);
static const D BADC = 400; static vector<char> BAD, HBAD, IGN;          // BAD: the course collides now (lines in the way of a course drawn by hand); laying it again is worth BADC
static bool overlapBox(const vector<Leg> &a, const vector<Leg> &b) { D x0 = 1e9, y0 = 1e9, x1 = -1e9, y1 = -1e9, u0 = 1e9, v0 = 1e9, u1 = -1e9, v1 = -1e9; for (auto &q : a) x0 = min(x0, q.p.x), y0 = min(y0, q.p.y), x1 = max(x1, q.p.x), y1 = max(y1, q.p.y); for (auto &q : b) u0 = min(u0, q.p.x), v0 = min(v0, q.p.y), u1 = max(u1, q.p.x), v1 = max(v1, q.p.y); return x0 - 1 < u1 && u0 - 1 < x1 && y0 - 1 < v1 && v0 - 1 < y1; }
static void rebad(int i) { if (IGN[i]) { BAD[i] = 0; return; } vector<Piece> a, b; char z = HBAD[i]; pieces(*C[i], U[i].w, a); for (size_t j = 0; j < U.size() && !z; j++) if ((int)j != i && U[j].net != U[i].net && !(NU[j] && C[j].get() == ORIG[j]) && overlapBox(*C[i], *C[j])) { pieces(*C[j], U[j].w, b); if (clashUU(i, a, j, b, .03)) z = 1; } BAD[i] = z; }
static bool trial(Eng &E, int u0, int maxk, D margin) {
    vector<Path> cur; vector<char> bad; { lock_guard<mutex> k(MX); cur = C; bad = BAD; } vector<Path> base = cur; vector<float> heavy(U.size(), 1); uniform_real_distribution<D> R(.6, 1.8); for (auto &h : heavy) h = R(E.rng); map<int, int> done; deque<int> q{u0}; D gain = 0; int steps = 0; vector<Piece> a, b;
    // units already colliding with others stay allowed to do so only with what they collided with before: here all start clean
    while (!q.empty()) { int v = q.front(); q.pop_front(); if (++steps > maxk * 3 || (int)done.size() > maxk || done[v] >= 3) return false; vector<Leg> p; gain += cost(*cur[v]); if (cur[v] == base[v] && bad[v]) gain += BADC;
        D top = gain + 2 + 1.5 * maxk; bool ok = E.route(v, cur, heavy, margin, 0, top, p); if (ok && !E.legal(v, p)) { ok = E.route(v, cur, heavy, margin, .026, top, p) && E.legal(v, p); } if (!ok) return false; done[v]++; heavy[v] *= 4; gain -= cost(p); cur[v] = make_shared<vector<Leg>>(p);
        if (gain < -14 - 2 * maxk) return false; pieces(p, U[v].w, a); for (size_t j = 0; j < U.size(); j++) if ((int)j != v && U[j].net != U[v].net && !(NU[j] && cur[j].get() == ORIG[j]) && overlapBox(p, *cur[j])) { pieces(*cur[j], U[j].w, b); if (clashUU(v, a, j, b)) { if (find(q.begin(), q.end(), (int)j) == q.end()) q.push_back(j); } } }
    if (gain < .25) return false;
    lock_guard<mutex> k(MX); vector<int> ch; for (auto &z : done) ch.push_back(z.first); for (int v : ch) if (C[v] != base[v]) return false;
    for (size_t j = 0; j < U.size(); j++) if (C[j] != base[j]) for (int v : ch) if (U[v].net != U[j].net && overlapBox(*cur[v], *C[j])) { pieces(*cur[v], U[v].w, a); pieces(*C[j], U[j].w, b); if (clashUU(v, a, j, b)) return false; }
    for (int v : ch) C[v] = cur[v], HBAD[v] = 0, IGN[v] = 0; for (int v : ch) rebad(v); for (size_t j = 0; j < U.size(); j++) if (BAD[j]) rebad(j); wins++; return true; }
int main(int argc, char **argv) {
    ifstream f(argv[1]); D secs = atof(argv[3]); int nt = atoi(argv[4]), seed = argc > 5 ? atoi(argv[5]) : 1; string t; for (auto [n, v] : vector<pair<const char *, D *>>{{"T90", &T90}, {"T45", &T45}, {"DQ", &DQ}, {"VT", &VT}, {"VM", &VM}, {"HUG", &HUG}, {"SOFT", &SOFT}, {"WH", &WH}}) if (getenv(n)) *v = atof(getenv(n));
    while (f >> t) {
        if (t == "U201") f >> UB[0] >> UB[1] >> UB[2] >> UB[3]; else if (t == "ADC") { int k; f >> k; vector<Pt> q(k); for (auto &z : q) f >> z.x >> z.y; AD.push_back(q); } else if (t == "EDGE") f >> EB[0] >> EB[1] >> EB[2] >> EB[3];
        else if (t == "N") { Un n; int k; f >> n.net >> n.w >> n.kind >> n.A.x >> n.A.y >> n.am >> n.B.x >> n.B.y >> n.bm >> k; n.old.resize(k); for (auto &q : n.old) f >> q.l >> q.p.x >> q.p.y; f >> k; for (int i = 0; i < k; i++) { D z; f >> z >> z >> z >> z; } U.push_back(n); }
        else { Ob o; o.type = t == "C" ? 0 : t == "R" ? 1 : 2; f >> o.mask >> o.net >> o.kind >> o.via >> o.pad >> o.u201 >> o.adc; o.r = 0; if (o.type < 2) { f >> o.a.x >> o.a.y >> o.b.x >> o.b.y >> o.r; o.x0 = min(o.a.x, o.b.x) - o.r; o.x1 = max(o.a.x, o.b.x) + o.r; o.y0 = min(o.a.y, o.b.y) - o.r; o.y1 = max(o.a.y, o.b.y) + o.r; } else { int k; f >> k; o.z.resize(k); o.x0 = o.y0 = 1e9; o.x1 = o.y1 = -1e9; for (auto &q : o.z) { f >> q.x >> q.y; o.x0 = min(o.x0, q.x); o.x1 = max(o.x1, q.x); o.y0 = min(o.y0, q.y); o.y1 = max(o.y1, q.y); } } O.push_back(o); } }
    BX = 90; BY = 60; BK.resize(BX * BY); for (size_t k = 0; k < O.size(); k++) for (int i = max(0, (int)(O[k].x0 / BS)); i <= min(BX - 1, (int)(O[k].x1 / BS)); i++) for (int j = max(0, (int)(O[k].y0 / BS)); j <= min(BY - 1, (int)(O[k].y1 / BS)); j++) BK[j * BX + i].push_back(k);
    for (auto &n : U) for (int e = 0; e < 2; e++) { Pt p = e ? n.B : n.A; D *m = e ? n.eb : n.ea; bool pd = false; for (int i = 0; i < 4; i++) m[i] = .3; for (int k : BK[min(BY - 1, (int)(p.y / BS)) * BX + min(BX - 1, (int)(p.x / BS))]) { const Ob &o = O[k]; if (o.pad && o.net == n.net && (o.mask & (e ? n.bm : n.am)) && p.x >= o.x0 && p.x <= o.x1 && p.y >= o.y0 && p.y <= o.y1) { pd = true; m[0] = max(m[0], o.x1 - p.x + .25); m[2] = max(m[2], p.x - o.x0 + .25); m[1] = max(m[1], o.y1 - p.y + .25); m[3] = max(m[3], p.y - o.y0 + .25); } } (e ? n.pb : n.pa) = pd; }
    D c0 = 0; vector<D> w0; for (auto &n : U) { auto p = make_shared<vector<Leg>>(n.old); Eng::tidy(*p); C.push_back(p); c0 += cost(*p); }
    NU.assign(U.size(), 0); for (auto &p : C) ORIG.push_back(p.get()); if (getenv("NEWU")) { ifstream g(getenv("NEWU")); int i; while (g >> i) NU[i] = 1; } vector<char> given(U.size(), 0); if (getenv("START")) { ifstream g(getenv("START")); string ln; while (getline(g, ln)) { istringstream h(ln); size_t i; int c, k; h >> i >> c >> k; auto p = make_shared<vector<Leg>>(k); for (auto &z : *p) h >> z.l >> z.p.x >> z.p.y; if (c) C[i] = p, given[i] = 1; } }   // go on from an earlier result
    { Eng E(1); int bad = 0; vector<Piece> a, b; for (size_t i = 0; i < U.size(); i++) { if (!E.legal(i, *C[i])) bad++; } int cl = 0; for (size_t i = 0; i < U.size(); i++) { pieces(*C[i], U[i].w, a); for (size_t j = 0; j < i; j++) if (overlapBox(*C[i], *C[j])) { pieces(*C[j], U[j].w, b); if (clashUU(i, a, j, b)) { cl++; if (cl < 12) fprintf(stderr, "clash %zu %zu nets %d %d\n", i, j, U[i].net, U[j].net); } } } fprintf(stderr, "units %zu obstacles %zu cost %.0f, against my rules at the start: %d to obstacles, %d between units\n", U.size(), O.size(), c0, bad, cl); }
    { Eng E(1); IGN.assign(U.size(), 0); if (getenv("IGN")) { ifstream g(getenv("IGN")); int i; while (g >> i) IGN[i] = 1; } vector<int> NB(U.size(), 0); BAD.assign(U.size(), 0); HBAD.assign(U.size(), 0); int n = 0; for (size_t i = 0; i < U.size(); i++) { int k = 0; E.legal(i, *C[i], .03, &k); HBAD[i] = k > 0; if (given[i]) IGN[i] = 0; if (NU[i] && C[i].get() == ORIG[i]) k = HBAD[i] = 1; NB[i] = k; vector<Piece> a, b; pieces(*C[i], U[i].w, a); for (size_t j = 0; j < U.size(); j++) if (j != i && U[j].net != U[i].net && !NU[j] && overlapBox(*C[i], *C[j])) { pieces(*C[j], U[j].w, b); NB[i] += clashUU(i, a, j, b, .03); } } for (size_t i = 0; i < U.size(); i++) { rebad(i); n += BAD[i]; } fprintf(stderr, "to be laid again: %d\n", n); if (secs <= 0) { for (size_t i = 0; i < U.size(); i++) if (NB[i]) printf("%zu %d\n", i, NB[i]); return 0; } }
    if (getenv("SQUARE")) {      // last pass: slanted pieces become square corners where that is legal, whatever they cost
        Eng E(1); int done = 0; auto slant = [](const vector<Leg> &p) { D d = 0; for (size_t i = 1; i < p.size(); i++) if (D m = min(fabs(p[i].p.x - p[i - 1].p.x), fabs(p[i].p.y - p[i - 1].p.y)); p[i].l == p[i - 1].l && m > .09 && m > .15 * max(fabs(p[i].p.x - p[i - 1].p.x), fabs(p[i].p.y - p[i - 1].p.y))) d += hypot(p[i].p.x - p[i - 1].p.x, p[i].p.y - p[i - 1].p.y); return d; };
        auto len = [](const vector<Leg> &p) { D d = 0; for (size_t i = 1; i < p.size(); i++) d += hypot(p[i].p.x - p[i - 1].p.x, p[i].p.y - p[i - 1].p.y); return d; };
        auto tidy = [](vector<Leg> p) { vector<Leg> o; for (auto &q : p) { if (o.size() && o.back().l == q.l && hypot(o.back().p.x - q.p.x, o.back().p.y - q.p.y) < .0006) { o.back() = q; continue; } if (o.size() > 1 && o.back().l == q.l && o[o.size() - 2].l == q.l) { Pt a = o[o.size() - 2].p, c = o.back().p; if (fabs(cr(a, c, q.p)) < 1e-5 && (c.x - a.x) * (q.p.x - c.x) + (c.y - a.y) * (q.p.y - c.y) >= 0) { o.back() = q; continue; } } o.push_back(q); } return o; };
        for (int round = 0; round < 3; round++) for (size_t u = 0; u < U.size(); u++) { if (NU[u] && C[u].get() == ORIG[u]) continue; vector<Leg> cur = *C[u]; D s0 = slant(cur); if (s0 < .1) continue; bool go = true; while (go) { go = false; vector<Leg> best; D bv = 1e9;
            for (size_t i = 0; i + 1 < cur.size(); i++) for (size_t j = i + 1; j < cur.size() && j < i + 9; j++) { if (cur[j].l != cur[i].l) break; for (int k = 0; k < 3; k++) { vector<Leg> p(cur.begin(), cur.begin() + i + 1); Pt a = cur[i].p, c = cur[j].p; if (k < 2) p.push_back({cur[i].l, k ? Pt{a.x, c.y} : Pt{c.x, a.y}}); else if (min(fabs(a.x - c.x), fabs(a.y - c.y)) > .0006) continue; p.insert(p.end(), cur.begin() + j, cur.end()); p = tidy(p);
                D s1 = slant(p); if (s1 > s0 - .05 || len(p) > len(cur) + 1.2) continue; auto tiny = [](const vector<Leg> &q) { int n = 0; for (size_t z = 1; z < q.size(); z++) { D L = hypot(q[z].p.x - q[z - 1].p.x, q[z].p.y - q[z - 1].p.y); if (q[z].l == q[z - 1].l && (L < .2 || ((z == 1 || z + 1 == q.size()) && L < .4))) n++; } return n; }; if (tiny(p) > tiny(cur)) continue; D v = s1 * 10 + p.size() * .5 + len(p); for (size_t z = 1; z + 1 < p.size(); z++) if (p[z].l == p[z - 1].l && hypot(p[z].p.x - p[z - 1].p.x, p[z].p.y - p[z - 1].p.y) < .3) v += 1; if (v >= bv || !E.legal(u, p)) continue; vector<Piece> A, B; pieces(p, U[u].w, A); bool ok = true; for (size_t q = 0; q < U.size() && ok; q++) if (q != u && U[q].net != U[u].net) { pieces(*C[q], U[q].w, B); if (clashUU(u, A, q, B)) ok = false; } if (ok) bv = v, best = p; } }
            if (best.size()) { cur = best; s0 = slant(cur); C[u] = make_shared<vector<Leg>>(cur); done++; go = s0 > .1; } } }
        fprintf(stderr, "squared %d\n", done); secs = 0; }
    auto t0 = chrono::steady_clock::now(); auto el = [&] { return chrono::duration<D>(chrono::steady_clock::now() - t0).count(); }; vector<thread> th; vector<long> last(U.size(), -1000000); 
    for (int k = 0; k < nt; k++) th.emplace_back([&, k] { Eng E(seed * 100 + k); while (el() < secs) { vector<D> w(U.size()); { lock_guard<mutex> g(MX); for (size_t i = 0; i < U.size(); i++) { D mn = fabs(U[i].A.x - U[i].B.x) + fabs(U[i].A.y - U[i].B.y); w[i] = max(0., cost(*C[i]) - .85 * mn - .8 + (BAD[i] ? 60 : 0)) / (1 + .7 * max(0L, 1000000 + last[i])); } }
            discrete_distribution<int> dd(w.begin(), w.end()); int u = dd(E.rng); { lock_guard<mutex> g(MX); last[u] = max(-1000000L, last[u]) + 1; } int lv = 1000000 + last[u]; D mg = min(8., 1.5 + lv * .8); int mk = min(14, 2 + lv * 2); tries++; if (trial(E, u, mk, mg)) { lock_guard<mutex> g(MX); last[u] = -1000000; for (size_t j = 0; j < U.size(); j++) if (overlapBox(*C[u], *C[j])) last[j] = max(-1000000L, last[j] - 2); } } });
    thread rep([&] { D nx = 20; while (el() < secs) { this_thread::sleep_for(chrono::milliseconds(500)); if (el() > nx) { nx += 20; lock_guard<mutex> g(MX); D c = 0; for (auto &p : C) c += cost(*p); fprintf(stderr, "%4.0f s tries %ld wins %ld cost %.0f bad %d\n", el(), tries.load(), wins.load(), c, (int)count(BAD.begin(), BAD.end(), 1)); } } });
    for (auto &x : th) x.join(); rep.join(); ofstream o(argv[2]); o << setprecision(9); int ch = 0; for (size_t i = 0; i < U.size(); i++) { auto q = U[i].old; Eng::tidy(q); bool same = q.size() == C[i]->size(); for (size_t k = 0; same && k < q.size(); k++) same = q[k].l == (*C[i])[k].l && hypot(q[k].p.x - (*C[i])[k].p.x, q[k].p.y - (*C[i])[k].p.y) < 1e-6; if (NU[i] && C[i].get() != ORIG[i]) same = false; if (!same) ch++; o << i << " " << !same << " " << C[i]->size(); for (auto &z : *C[i]) o << " " << z.l << " " << z.p.x << " " << z.p.y; o << "\n"; }
    D c = 0; for (auto &p : C) c += cost(*p); for (size_t i = 0; i < U.size(); i++) if (BAD[i]) fprintf(stderr, "still bad: unit %zu\n", i); fprintf(stderr, "changed %d of %zu, cost %.0f -> %.0f, tries %ld wins %ld\n", ch, U.size(), c0, c, tries.load(), wins.load()); }
