// lay.cpp : lays the tracks of the Power card at right angles (31.12.2026).  lay IN.txt OUT.txt SECONDS SEED
// Whole nets are lifted and laid again by A* on a 0.05 mm grid, F and B only (In2 where a net asks for it). Turns are dear, a run shorter than 0.6 mm
// dearer still, a course right beside a neighbour is cheaper, so lines gather in bundles. Collisions are allowed at first and get dearer each round.
#include <bits/stdc++.h>
using namespace std; typedef float F; typedef unsigned U32;
const double G = .05; const int K = 12, NL = 3; static double X0, Y0; static int NX, NY, N; static F TURN = 1.6, VIA = 3.0, JOG = 6, HUG = .82, STEPB = 1;
struct Ob { int mask, net; double ct, cv; int own; vector<array<double, 2>> p; double x0, y0, x1, y1; };
struct Area { int mask, net; double c; vector<array<double, 2>> p; };
struct Pin { double x, y; int mask; };
struct Net { int id; string name; int kind, layers; double maxr; vector<Pin> pins; vector<vector<array<int, 3>>> path; vector<array<int, 2>> vias; vector<array<int, 3>> nodes; double cost = 0; bool done = false; vector<array<int, 7>> nt; F len = 1, sens = 1; bool loud = false; };
static vector<Ob> O; static map<int, vector<char>> VO, VI; static vector<array<double, 6>> FR; static vector<Area> A; static vector<Net> M;
struct Cell { F hist = 0, area = 0; short hb = 0, oT = 0; signed char hug[2] = {0, 0}; };      // all maps of one node side by side: one memory access
static vector<Cell> CE[NL]; static vector<short> NZ[NL]; static vector<int> hv; static vector<F> hisv; static vector<short> oV;
static bool inside(const vector<array<double, 2>>& p, double x, double y) { bool r = false; for (size_t i = 0, j = p.size() - 1; i < p.size(); j = i++) if ((p[i][1] > y) != (p[j][1] > y) && x < (p[j][0] - p[i][0]) * (y - p[i][1]) / (p[j][1] - p[i][1]) + p[i][0]) r = !r; return r; }
static double dist(const vector<array<double, 2>>& p, double x, double y) { if (inside(p, x, y)) return 0; double b = 1e9; for (size_t i = 0, j = p.size() - 1; i < p.size(); j = i++) { double dx = p[j][0] - p[i][0], dy = p[j][1] - p[i][1], L = dx * dx + dy * dy, t = L > 0 ? max(0., min(1., ((x - p[i][0]) * dx + (y - p[i][1]) * dy) / L)) : 0; b = min(b, hypot(x - p[i][0] - t * dx, y - p[i][1] - t * dy)); } return b; }
static F PEN = 1, WGT = 1.3f; static const int DX[4] = {1, 0, -1, 0}, DY[4] = {0, 1, 0, -1};
static inline int id(int x, int y) { return y * NX + x; }
template <class I> static void own(I& h, int net) { if (h == 0) h = net + 1; else if (h != net + 1) h = -1; }

template <class T> static void ball(int x, int y, double r, T f) { int k = int(r / G + 1e-6); for (int j = -k; j <= k; j++) { int yy = y + j; if (yy < 0 || yy >= NY) continue; int w = int(sqrt(max(0., r * r / G / G - j * j)) + 1e-6); for (int i = max(0, x - w); i <= min(NX - 1, x + w); i++) f(id(i, yy)); } }
// what a net leaves on the maps
static const double RT = .449, RTV = .649, RVV = .849;       // track-track, track-via, via-via, centre to centre
static void mark(Net& n, int s) {
    for (auto& p : n.path) for (size_t q = 0; q + 1 < p.size(); q++) { auto a = p[q], b = p[q + 1]; if (a[0] != b[0]) continue; int l = a[0]; int x0 = min(a[1], b[1]), x1 = max(a[1], b[1]), y0 = min(a[2], b[2]), y1 = max(a[2], b[2]); bool hor = y0 == y1;
        auto rect = [&](double r, auto f) { int k = int(r / G + 1e-6); for (int y = max(0, y0 - k); y <= min(NY - 1, y1 + k); y++) for (int x = max(0, x0 - k); x <= min(NX - 1, x1 + k); x++) f(id(x, y)); };
        rect(RT, [&](int i) { CE[l][i].oT += s; }); rect(RTV, [&](int i) { int x = i % NX, y = i / NX, dx = max({x0 - x, 0, x - x1}), dy = max({y0 - y, 0, y - y1}); if (dx * dx + dy * dy <= RTV * RTV / G / G + 1e-6) oV[i] += s; });
        for (int o : {-11, -10, -9, 9, 10, 11}) for (int t = 0; t <= (hor ? x1 - x0 : y1 - y0); t++) { int x = hor ? x0 + t : x0 + o, y = hor ? y0 + o : y0 + t; if (x >= 0 && y >= 0 && x < NX && y < NY) CE[l][id(x, y)].hug[hor ? 0 : 1] += s; } }
    if (n.loud) for (auto& p : n.path) for (size_t q = 0; q + 1 < p.size(); q++) if (p[q][0] == p[q + 1][0]) { auto a = p[q], b = p[q + 1]; int k = int(.8 / G); for (int y = max(0, min(a[2], b[2]) - k); y <= min(NY - 1, max(a[2], b[2]) + k); y++) for (int x = max(0, min(a[1], b[1]) - k); x <= min(NX - 1, max(a[1], b[1]) + k); x++) NZ[a[0]][id(x, y)] += s; }      // switching lines: others keep .8 mm away
    for (auto& v : n.vias) { ball(v[0], v[1], RTV, [&](int i) { for (int l = 0; l < NL; l++) CE[l][i].oT += s; }); ball(v[0], v[1], RVV, [&](int i) { oV[i] += s; }); }
}
static vector<char> sv;                 // a via this near to another via of the same net: the holes would touch
static map<int, vector<int>> SAME;      // pieces of one net do not disturb each other
struct State { F g; U32 par; U32 st : 24; int aux : 8; }; static vector<State> SS; static U32 ep = 0;
static vector<short> gm; static vector<int> gset; static mt19937 rng;
static inline int sid(int n, int l, int d) { return (n * NL + l) * 5 + d; }
static const int Q4 = 4; static int CX, CY; static vector<F> cc[NL], cd[NL]; static vector<char> cv; static int WX0, WY0, WX1, WY1; static double MARG = 8;
// what is left of the way, on blocks of 4 x 4 nodes: to cross a block sideways a line has to pass every one of its columns, so the dearest column counts, not the cheapest node
static vector<F> ch[NL], cw[NL], cz;
static void coarse(Net& n, const vector<array<int, 3>>& goals) {      // goals: x y layermask
    int nn = n.id; CX = NX / Q4 + 1; CY = NY / Q4 + 1; cz.assign(CX * CY, 1e9f); const F INF = 1e9f; int bx0 = WX0 / Q4, bx1 = WX1 / Q4, by0 = WY0 / Q4, by1 = WY1 / Q4;
    for (int l = 0; l < NL; l++) { cd[l].assign(CX * CY, INF); if (!(n.layers >> l & 1)) { cc[l].clear(); continue; } cc[l].assign(CX * CY, INF); ch[l].assign(CX * CY, INF); cw[l].assign(CX * CY, INF);
        for (int by = by0; by <= by1; by++) for (int bx = bx0; bx <= bx1; bx++) { F col[Q4], row[Q4], low = INF; for (int k = 0; k < Q4; k++) col[k] = row[k] = INF;
            for (int v = 0; v < Q4; v++) { int y = by * Q4 + v; if (y > WY1 || y < WY0) continue; for (int u = 0; u < Q4; u++) { int x = bx * Q4 + u; if (x > WX1 || x < WX0) continue; int i = y * NX + x; const Cell& q = CE[l][i]; if (q.hb && q.hb != nn + 1) continue; F c = n.len + q.hist + (!n.loud && NZ[l][i] > 0 ? 2 * n.sens : 0) + q.area + (q.oT > 0 ? PEN * q.oT : 0); if (c < col[u]) col[u] = c; if (c < row[v]) row[v] = c; if (c < low) low = c; } }
            if (low > 1e8) continue; int j = by * CX + bx; cc[l][j] = low; F a = 0, b = 0; for (int k = 0; k < Q4; k++) { a += col[k]; b += row[k]; } cw[l][j] = a; ch[l][j] = b; } }
    for (int y = WY0; y <= WY1; y++) for (int x = WX0; x <= WX1; x++) { int i = y * NX + x, h = hv[i]; if (h == 0 || h == nn + 1) { F c = PEN * .3f * oV[i] + hisv[i]; F& q = cz[y / Q4 * CX + x / Q4]; if (c < q) q = c; } }
    typedef pair<F, int> E; priority_queue<E, vector<E>, greater<E>> q; for (auto& g : goals) for (int l = 0; l < NL; l++) if (g[2] >> l & 1) { int c = g[1] / Q4 * CX + g[0] / Q4; cd[l][c] = 0; q.push({0, c * NL + l}); }
    while (!q.empty()) { auto [d, k] = q.top(); q.pop(); int l = k % NL, c = k / NL; if (d > cd[l][c]) continue; int x = c % CX, y = c / CX; if (cc[l].empty()) continue;
        for (int t = 0; t < 4; t++) { int a = x + DX[t], b = y + DY[t]; if (a < 0 || b < 0 || a >= CX || b >= CY) continue; int j = b * CX + a; if (cc[l][j] > 1e8) continue; auto& m = t & 1 ? ch[l] : cw[l]; auto one = [&](int z) { return m[z] < 1e8f ? m[z] : Q4 * cc[l][z] + 20; }; F e = d + G * HUG * (one(c) + one(j)) / 2; if (e < cd[l][j]) { cd[l][j] = e; q.push({e, j * NL + l}); } }
        if (cz[c] < 1e8) for (int m = 0; m < NL; m++) if (m != l && (n.layers >> m & 1) && d + VIA + cz[c] < cd[m][c]) { cd[m][c] = d + VIA + cz[c]; q.push({cd[m][c], c * NL + m}); } } }
static F NTC = getenv("NTC") ? atof(getenv("NTC")) : 5;           // a turn close to a pad of the net itself: the way out should be straight
static F ntb(const Net& n, int l, int x, int y) { for (auto& r : n.nt) if (r[0] == l && x >= r[3] && x <= r[5] && y >= r[4] && y <= r[6] && (abs(x - r[1]) > 1 || abs(y - r[2]) > 1)) return NTC; return 0; }
static int POPS = 2000000;                                     // a search that takes longer is given up
static double lay(Net& n) {                                   // returns the cost, <0 = no way
    n.path.clear(); n.vias.clear(); int P = n.pins.size(); vector<char> got(P, 0); vector<array<int, 3>> tree; double tot = 0; int nn = n.id;
    auto node = [&](Pin& p) { return array<int, 2>{int(lround((p.x - X0) / G)), int(lround((p.y - Y0) / G))}; };
    auto pas = [&](int l, int i) { int h = CE[l][i].hb; return h == 0 || h == nn + 1; };
    int cur = n.kind == 1 ? 0 : uniform_int_distribution<int>(0, P - 1)(rng); if (n.kind == 2) cur = 0; got[cur] = 1; { auto q = node(n.pins[cur]); for (int l = 0; l < NL; l++) if (n.pins[cur].mask >> l & 1) tree.push_back({l, q[0], q[1]}); }
    int need = n.kind == 1 ? 1 : P - 1; { WX0 = WY0 = INT_MAX; WX1 = WY1 = 0; for (auto& p : n.pins) { auto q = node(p); WX0 = min(WX0, q[0]); WX1 = max(WX1, q[0]); WY0 = min(WY0, q[1]); WY1 = max(WY1, q[1]); } int m = int(MARG / G); WX0 = max(0, WX0 - m); WY0 = max(0, WY0 - m); WX1 = min(NX - 1, WX1 + m); WY1 = min(NY - 1, WY1 + m); }
    for (int step = 0; step < need; step++) {
        ep++; typedef pair<F, int> Q; priority_queue<Q, vector<Q>, greater<Q>> pq; vector<array<int, 3>> gl; for (int q : gset) gm[q] = 0; gset.clear(); bool anyg = false;
        if (n.kind != 1) for (int i = 0; i < P; i++) if (!got[i]) { auto q = node(n.pins[i]); gl.push_back({q[0], q[1], i}); for (int l = 0; l < NL; l++) if (n.pins[i].mask >> l & 1) { int z = id(q[0], q[1]) * NL + l; gm[z] = i + 1; gset.push_back(z); anyg = true; } }
        vector<array<int, 3>> cg; if (n.kind != 1) { for (int i = 0; i < P; i++) if (!got[i]) { auto q = node(n.pins[i]); cg.push_back({q[0], q[1], n.pins[i].mask}); } coarse(n, cg); }
        auto H = [&](int x, int y, int l) { if (gl.empty()) return 0.f; F h = max(0.f, cd[l][y / Q4 * CX + x / Q4] - .2f); if (gl.empty()) return 0.f; int b = INT_MAX; for (auto& g : gl) { int dx = abs(x - g[0]), dy = abs(y - g[1]), d = (dx + dy) * 100 + (dx && dy ? int(TURN / G * 100) : 0); b = min(b, d); } return max(h, F(b * G / 100 * HUG)) * WGT; };
        auto push = [&](int s, F g, int from, int a, int x, int y) { if (n.kind != 1 && (x < WX0 || x > WX1 || y < WY0 || y > WY1 || cd[s / 5 % NL][y / Q4 * CX + x / Q4] > 1e8)) return; if (SS[s].st != ep || g < SS[s].g - 1e-6f) { SS[s].st = ep; SS[s].g = g; SS[s].par = from; SS[s].aux = a; pq.push({g + H(x, y, s / 5 % NL), s}); } };
        for (auto& t : tree) push(sid(id(t[1], t[2]), t[0], 4), 0, -1, 0, t[1], t[2]);
        auto step1 = [&](int l, int i, int ax) -> F { if (!pas(l, i)) return -1; F c = G * (n.len + CE[l][i].hist); if (!n.loud && NZ[l][i] > 0) c += G * 2 * n.sens; if (CE[l][i].area > 0) c += G * CE[l][i].area; if (CE[l][i].oT > 0) c += G * PEN * CE[l][i].oT; else if (CE[l][i].hug[ax] > 0) c *= HUG; return c; };
        int end = -1, hit = -1; double sx = n.pins[0].x, sy = n.pins[0].y;
        int pops = 0; while (!pq.empty() && ++pops < POPS) {
            auto [f, s] = pq.top(); pq.pop(); int d = s % 5, l = s / 5 % NL, i = s / 5 / NL, x = i % NX, y = i / NX; F g = SS[s].g; if (SS[s].st != ep || f > g + H(x, y, l) + 1e-3f) continue;
            if (n.kind == 1) { if (d != 4 && d >= 0 && !sv[i] && (hv[i] == 0 || hv[i] == nn + 1)) { // a place for the via of a plane
                    bool ok = oV[i] == 0 || PEN < 50; if (VO.count(nn) && VO[nn][i]) ok = false; if (VI.count(nn) && !VI[nn][i]) ok = false; if (ok && SS[s].par != U32(-1) && SS[s].aux != 99) { F c = VIA * .2 + PEN * .3 * oV[i] + hisv[i]; U32 e = sid(i, l, 4); if (SS[e].st != ep || g + c < SS[e].g) { SS[e].st = ep; SS[e].g = g + c; SS[e].par = s; SS[e].aux = 99; pq.push({g + c, int(e)}); } } }
                if (SS[s].aux == 99 && d == 4) { end = s; break; } if (g > n.maxr) break; }
            else { int z = gm[i * NL + l]; if (z) { end = s; hit = z - 1; break; } }
            if (SS[s].aux == 99 && d == 4 && n.kind == 1) continue;
            auto go = [&](int dd, F base, int minrun, int a) {  // a straight piece of at least minrun nodes; a goal inside it ends it
                F c = g + base; int cx = x, cy = y; for (int k = 1; k <= minrun; k++) { cx += DX[dd]; cy += DY[dd]; if (cx < 0 || cy < 0 || cx >= NX || cy >= NY) return; int j = id(cx, cy); F q = step1(l, j, dd & 1); if (q < 0) return; c += q; if (k < minrun && anyg) { if (gm[j * NL + l]) { push(sid(j, l, dd), c + (k < 6 ? JOG : 0), s, a, cx, cy); return; } } }
                push(sid(id(cx, cy), l, dd), c, s, a, cx, cy); };
            if (d < 4) { F nb = ntb(n, l, x, y); go(d, 0, 1, 0); go((d + 1) & 3, TURN + nb, K, 0); go((d + 3) & 3, TURN + nb, K, 0);
                unsigned want = 0; { int ax = x + DX[d], ay = y + DY[d]; bool stop = ax < 0 || ay < 0 || ax >= NX || ay >= NY; if (!stop) { int j = id(ax, ay); stop = !pas(l, j) || CE[l][j].oT > 0; } if (stop) want = ~0u; else for (auto& q : gl) { int o = d & 1 ? abs(q[0] - x) : abs(q[1] - y); if (o > 0 && o < K) want |= 1u << o; } }
                if (want) for (int sg : {1, 3}) { int dd = (d + sg) & 3; F c = TURN * 1.2 + JOG + nb; int cx = x, cy = y; for (int k = 1; k < K; k++) { cx += DX[dd]; cy += DY[dd]; if (cx < 0 || cy < 0 || cx >= NX || cy >= NY) break; F q = step1(l, id(cx, cy), dd & 1); if (q < 0) break; c += q; if (!(want >> k & 1)) continue; F c2 = c; int ex = cx, ey = cy; bool ok = true, g1 = false; for (int m = 0; m < 6 && ok; m++) { ex += DX[d]; ey += DY[d]; if (ex < 0 || ey < 0 || ex >= NX || ey >= NY) { ok = false; break; } q = step1(l, id(ex, ey), d & 1); if (q < 0) { ok = false; break; } c2 += q; if (gm[id(ex, ey) * NL + l]) { g1 = true; break; } } if (ok || g1) push(sid(id(ex, ey), l, d), g + c2, s, sg == 1 ? k : -k, ex, ey); } } }
            else { F nb = SS[s].par == U32(-1) ? ntb(n, l, x, y) : 0; for (int dd = 0; dd < 4; dd++) { go(dd, nb + (nb > 0 ? 0 : 1.5), 6, 0); go(dd, nb, K, 0); } }
            if (n.kind != 1 && d < 4 && !sv[i] && (hv[i] == 0 || hv[i] == nn + 1)) { F c = VIA + PEN * .3 * oV[i] + hisv[i]; for (int m = 0; m < NL; m++) if (m != l && (n.layers >> m & 1)) push(sid(i, m, 4), g + c, s, 98, x, y); }
        }
        if (end < 0) { n.done = false; return -1; }
        // back along the parents
        vector<array<int, 3>> r; int s = end; tot += SS[end].g;
        auto add = [&](int l, int x, int y) { if (r.empty() || r.back() != array<int, 3>{l, x, y}) r.push_back({l, x, y}); };
        while (true) { int l = s / 5 % NL, i = s / 5 / NL, x = i % NX, y = i / NX, d = s % 5; add(l, x, y); int a = SS[s].aux; U32 p = SS[s].par; if (a == 99) n.vias.push_back({x, y}); if (a == 98) n.vias.push_back({x, y});
            if (p == U32(-1)) break; if (a && abs(a) < 90) { int i0 = p / 5 / NL, px = i0 % NX, py = i0 / NX; int dd = a > 0 ? (d + 1) & 3 : (d + 3) & 3; int cx = px + DX[dd] * abs(a), cy = py + DY[dd] * abs(a); add(l, cx, cy); } s = p; }
        reverse(r.begin(), r.end()); vector<array<int, 3>> c; for (auto& q : r) { while (c.size() > 1) { auto &a = c[c.size() - 2], &b = c.back(); if (a[0] == b[0] && b[0] == q[0] && ((a[1] == b[1] && b[1] == q[1]) || (a[2] == b[2] && b[2] == q[2]))) c.pop_back(); else break; } c.push_back(q); }
        n.path.push_back(c); if (hit >= 0) got[hit] = 1;
        for (size_t q = 0; q < c.size(); q++) { tree.push_back(c[q]); if (q && c[q][0] == c[q - 1][0]) { int dx = (c[q][1] > c[q - 1][1]) - (c[q][1] < c[q - 1][1]), dy = (c[q][2] > c[q - 1][2]) - (c[q][2] < c[q - 1][2]); for (int x = c[q - 1][1], y = c[q - 1][2]; x != c[q][1] || y != c[q][2]; x += dx, y += dy) tree.push_back({c[q][0], x, y}); } }
        if (hit >= 0) { auto q = node(n.pins[hit]); for (int l = 0; l < NL; l++) if (n.pins[hit].mask >> l & 1) tree.push_back({l, q[0], q[1]}); }
        if (n.kind == 2) break;
    }
    n.done = true; return tot;
}
static void aside(Net& n, int s) { for (int j : SAME[n.id]) if (&M[j] != &n) mark(M[j], s); }
static void near(Net& n, int s) { for (int j : SAME[n.id]) if (&M[j] != &n) for (auto& v : M[j].vias) ball(v[0], v[1], .699, [&](int i) { sv[i] += s; }); if (s > 0) for (int j : SAME[n.id]) if (&M[j] != &n) for (auto& v : M[j].vias) sv[id(v[0], v[1])] = 0; if (s < 0) for (int j : SAME[n.id]) if (&M[j] != &n) for (auto& v : M[j].vias) ball(v[0], v[1], .699, [&](int i) { sv[i] = 0; }); }
// first close to its own pins, then anywhere; a long line that is given up because of the collisions on its way is laid greedily: a bad line can be made better in the next rounds, a missing one cannot
static double lay2(Net& n) { near(n, 1); MARG = 8; POPS = 1200000; double c = lay(n); if (!n.done && n.kind != 1) { F w = WGT; MARG = 30; WGT = w * 1.8f; c = lay(n); if (!n.done) { MARG = 200; WGT = w * 4; POPS = 8000000; c = lay(n); } WGT = w; } near(n, -1); return c; }
static F PMAX = getenv("PMAX") ? atof(getenv("PMAX")) : 40, LRN = getenv("LRN") ? atof(getenv("LRN")) : 1;
static F GROW = getenv("GROW") ? atof(getenv("GROW")) : 1.04;      // how much dearer a collision gets every round
static bool AR = true;      // the first rounds also lift what lies across a supply zone
static int AC = 0;          // the part that only comes from zones
static int clash(Net& n, bool learn) { int c = 0; AC = 0; near(n, 1); for (auto& v : n.vias) { if (sv[id(v[0], v[1])]) c += 10; if (oV[id(v[0], v[1])] > 0) c += 10; } near(n, -1); for (auto& p : n.path) for (size_t q = 0; q + 1 < p.size(); q++) { auto a = p[q], b = p[q + 1]; if (a[0] != b[0]) continue; int dx = (b[1] > a[1]) - (b[1] < a[1]), dy = (b[2] > a[2]) - (b[2] < a[2]); for (int x = a[1], y = a[2];; x += dx, y += dy) { int hh = CE[a[0]][id(x, y)].hb; if (hh && hh != n.id + 1) c += 3; if (AR && CE[a[0]][id(x, y)].area > 50) c++, AC++; if (CE[a[0]][id(x, y)].oT > 0) { c++; if (learn) CE[a[0]][id(x, y)].hist += LRN; } if (x == b[1] && y == b[2]) break; } }
    for (auto& v : n.vias) if (int hh = hv[id(v[0], v[1])]; oV[id(v[0], v[1])] > 0 || (hh && hh != n.id + 1)) { c += 10; if (learn) hisv[id(v[0], v[1])] += 1; } return c; }
// what a finished line costs to the eye and to the zones: length, corners, vias, small steps
static double worth(Net& n) { double w = n.vias.size() * VIA; for (auto& p : n.path) { vector<int> k; for (size_t q = 1; q + 1 < p.size(); q++) if (p[q - 1][0] == p[q][0] && p[q][0] == p[q + 1][0]) w += ntb(n, p[q][0], p[q][1], p[q][2]); if (p.size() > 1) w += ntb(n, p[0][0], p[0][1], p[0][2]); if (p.size() > 2 && p[0][0] == p[1][0] && p[1][0] == p[2][0] && abs(p[0][1] - p[1][1]) + abs(p[0][2] - p[1][2]) < K) w += 1.5; for (size_t q = 0; q + 1 < p.size(); q++) { auto a = p[q], b = p[q + 1]; if (a[0] != b[0]) { k.push_back(0); continue; } int L = abs(a[1] - b[1]) + abs(a[2] - b[2]); if (!L) continue; k.push_back(L); int dx = (b[1] > a[1]) - (b[1] < a[1]), dy = (b[2] > a[2]) - (b[2] < a[2]); for (int s = 1; s <= L; s++) { auto& c = CE[a[0]][id(a[1] + dx * s, a[2] + dy * s)]; w += G * (n.len + max(0.f, c.area) + (!n.loud && NZ[a[0]][id(a[1] + dx * s, a[2] + dy * s)] > 0 ? 2 * n.sens : 0)); } } for (size_t q = 0; q + 1 < k.size(); q++) if (k[q] && k[q + 1]) w += TURN; for (size_t q = 1; q + 1 < k.size(); q++) if (k[q] && k[q - 1] && k[q + 1] && k[q] * G < .7) w += JOG; } return w; }
// a small step between two parallel runs: one of the runs is shifted onto the line of the other; taken only if nobody is touched and the line gets better
static bool hangs(const Net& n, size_t pi, array<int, 3> a, array<int, 3> b, bool ea, bool eb) {      // does a branch, a pin or a via of the net sit on the run a-b (ends excepted where they may go along)
    int x0 = min(a[1], b[1]), x1 = max(a[1], b[1]), y0 = min(a[2], b[2]), y1 = max(a[2], b[2]);
    auto on = [&](int l, int x, int y) { if (l != a[0] || x < x0 || x > x1 || y < y0 || y > y1) return false; return true; };
    for (size_t k = 0; k < n.path.size(); k++) { auto& p = n.path[k]; for (size_t q : {size_t(0), p.size() - 1}) { if (k == pi) continue; for (int l = 0; l < NL; l++) if (l == p[q][0] && on(l, p[q][1], p[q][2])) return true; } if (k != pi) for (auto& z : n.path[pi]) (void)z; }
    for (auto& p : n.pins) for (int l = 0; l < NL; l++) if (p.mask >> l & 1) { int x = lround((p.x - X0) / G), y = lround((p.y - Y0) / G); if (on(l, x, y)) return true; }
    // ends of this very path that hang on other paths
    auto& me = n.path[pi]; for (size_t q : {size_t(0), me.size() - 1}) if ((ea && me[q] == a) || (eb && me[q] == b)) return true;
    return false; }
static int unjog(Net& n) {
    int done = 0; bool go = true;
    while (go) { go = false;
        for (size_t pi = 0; pi < n.path.size() && !go; pi++) for (size_t i = 1; i + 2 < n.path[pi].size() && !go; i++) { auto p = n.path[pi]; auto a = p[i - 1], b = p[i], c = p[i + 1], d = p[i + 2]; if (a[0] != b[0] || b[0] != c[0] || c[0] != d[0]) continue;
            int s = abs(b[1] - c[1]) + abs(b[2] - c[2]); if (s < 1 || s > int(1.2 / G)) continue; int ux = b[1] - a[1], uy = b[2] - a[2], vx = d[1] - c[1], vy = d[2] - c[2]; if (ux * vx + uy * vy <= 0) continue; int sx = c[1] - b[1], sy = c[2] - b[2]; if (hangs(n, pi, b, c, false, false)) continue;      // another line of the net joins the small step itself
            for (int side = 0; side < 2 && !go; side++) {
                auto q = p; bool bad = false;
                if (side == 0) { if (hangs(n, pi, a, b, true, false)) continue; q[i - 1] = {a[0], a[1] + sx, a[2] + sy}; q[i] = c; if (i >= 2) { auto& e = p[i - 2]; if (e[0] != a[0]) { q[i - 2] = {e[0], a[1] + sx, a[2] + sy}; if (i < 3) bad = true; else { auto& h = p[i - 3]; if (h[0] != e[0] || (sx ? h[2] != e[2] : h[1] != e[1])) bad = true; } } else if (sx ? e[2] != a[2] : e[1] != a[1]) bad = true; } else bad = true; }
                else { if (hangs(n, pi, c, d, false, true)) continue; q[i + 1] = b; q[i + 2] = {d[0], d[1] - sx, d[2] - sy}; if (i + 3 < p.size()) { auto& e = p[i + 3]; if (e[0] != d[0]) { q[i + 3] = {e[0], d[1] - sx, d[2] - sy}; if (i + 4 >= p.size()) bad = true; else { auto& h = p[i + 4]; if (h[0] != e[0] || (sx ? h[2] != e[2] : h[1] != e[1])) bad = true; } } else if (sx ? e[2] != d[2] : e[1] != d[1]) bad = true; } else bad = true; }
                if (bad) continue;
                Net m = n; vector<array<int, 3>> r; for (auto& z : q) if (r.empty() || r.back() != z) r.push_back(z);
                for (size_t k = 1; k + 1 < r.size();) { auto &x = r[k - 1], &y = r[k], &z = r[k + 1]; if (x[0] == y[0] && y[0] == z[0] && ((x[1] == y[1] && y[1] == z[1]) || (x[2] == y[2] && y[2] == z[2]))) r.erase(r.begin() + k); else k++; }
                m.path[pi] = r; auto vx2 = [&](const vector<array<int, 3>>& w, vector<array<int, 2>>& o) { for (size_t k = 0; k + 1 < w.size(); k++) if (w[k][0] != w[k + 1][0]) o.push_back({w[k][1], w[k][2]}); };
                vector<array<int, 2>> ov, nv; vx2(p, ov); vx2(r, nv); for (auto& z : ov) { auto t = find(m.vias.begin(), m.vias.end(), z); if (t != m.vias.end()) m.vias.erase(t); } for (auto& z : nv) if (find(m.vias.begin(), m.vias.end(), z) == m.vias.end()) m.vias.push_back(z);
                int c0 = clash(n, false); c0 -= AC; int c1 = clash(m, false); c1 -= AC; if (c1 > c0 || worth(m) >= worth(n) - 1e-6) continue;
                bool ok = true; for (auto& z : r) if (hv[id(z[1], z[2])] == -99) ok = false; for (size_t k = 0; k + 1 < r.size() && ok; k++) if (r[k][0] != r[k + 1][0]) { int h = hv[id(r[k][1], r[k][2])]; if (h && h != n.id + 1) ok = false; } else { int dx = (r[k + 1][1] > r[k][1]) - (r[k + 1][1] < r[k][1]), dy = (r[k + 1][2] > r[k][2]) - (r[k + 1][2] < r[k][2]); for (int x = r[k][1], y = r[k][2];; x += dx, y += dy) { int h = CE[r[k][0]][id(x, y)].hb; if (h && h != n.id + 1) { ok = false; break; } if (x == r[k + 1][1] && y == r[k + 1][2]) break; } }
                if (!ok) continue; n = m; done++; go = true; } } }
    return done; }
int main(int, char** v) {
    auto t0 = chrono::steady_clock::now(); ifstream f(v[1]); string w; double T = atof(v[3]); rng.seed(atoi(v[4])); f >> X0 >> Y0 >> NX >> NY; N = NX * NY; for (auto& z : NZ) z.assign(N, 0); if (getenv("VIA")) VIA = atof(getenv("VIA")); if (getenv("WGT")) WGT = atof(getenv("WGT")); if (getenv("TURN")) TURN = atof(getenv("TURN"));
    while (f >> w) { if (w == "ob") { Ob o; int k; f >> o.mask >> o.net >> o.ct >> o.cv >> o.own >> k; o.p.resize(k); for (auto& q : o.p) f >> q[0] >> q[1]; O.push_back(o); }
        else if (w == "class") { int a; f >> M.back().len >> M.back().sens >> a; M.back().loud = a; }
        else if (w == "noisy") { int m; double q[4]; f >> m; for (auto& z : q) f >> z; for (int l = 0; l < NL; l++) { NZ[l].resize(N); if (m >> l & 1) for (int y = max(0, int((q[1] - Y0) / G)); y <= min(NY - 1, int((q[3] - Y0) / G)); y++) for (int x = max(0, int((q[0] - X0) / G)); x <= min(NX - 1, int((q[2] - X0) / G)); x++) NZ[l][id(x, y)]++; } }
        else if (w == "area") { Area a; int k; f >> a.mask >> a.net >> a.c >> k; a.p.resize(k); for (auto& q : a.p) f >> q[0] >> q[1]; A.push_back(a); }
        else if (w == "viaout" || w == "viain") { int n, k; f >> n >> k; vector<array<double, 2>> p(k); for (auto& q : p) f >> q[0] >> q[1]; auto& m = (w == "viain" ? VI : VO)[n]; if (m.empty()) m.assign(N, 0); for (int y = 0; y < NY; y++) for (int x = 0; x < NX; x++) if (inside(p, X0 + x * G, Y0 + y * G)) m[id(x, y)] = 1; }
        else if (w == "free") { array<double, 6> q; for (auto& z : q) f >> z; FR.push_back(q); }
        else if (w == "nt") { int l; double a[6]; f >> l; for (auto& z : a) f >> z; auto gx = [&](double t) { return int(lround((t - X0) / G)); }; auto gy = [&](double t) { return int(lround((t - Y0) / G)); }; M.back().nt.push_back({l, gx(a[0]), gy(a[1]), gx(a[2]), gy(a[3]), gx(a[4]), gy(a[5])}); }
        else if (w == "net") { Net n; int k; f >> n.id >> n.name >> n.kind >> n.layers >> n.maxr >> k; n.pins.resize(k); for (auto& p : n.pins) f >> p.x >> p.y >> p.mask; M.push_back(n); } }
    for (int l = 0; l < NL; l++) { CE[l].assign(N, Cell()); } hv.assign(N, 0); hisv.assign(N, 0); oV.assign(N, 0); sv.assign(N, 0);
    for (auto& o : O) { o.x0 = o.y0 = 1e9; o.x1 = o.y1 = -1e9; for (auto& q : o.p) { o.x0 = min(o.x0, q[0]); o.x1 = max(o.x1, q[0]); o.y0 = min(o.y0, q[1]); o.y1 = max(o.y1, q[1]); } double m = max(o.ct, o.cv);
        for (int y = max(0, int((o.y0 - m - Y0) / G)); y <= min(NY - 1, int((o.y1 + m - Y0) / G) + 1); y++) for (int x = max(0, int((o.x0 - m - X0) / G)); x <= min(NX - 1, int((o.x1 + m - X0) / G) + 1); x++) { double d = dist(o.p, X0 + x * G, Y0 + y * G); int i = id(x, y);
            if (d < o.ct - 1e-6) for (int l = 0; l < NL; l++) if (o.mask >> l & 1) own(CE[l][i].hb, o.net); if (d < o.cv - 1e-6) { if (o.own) hv[i] = -1; else own(hv[i], o.net); } } }
    for (auto& q : FR) for (int y = 0; y < NY; y++) for (int x = 0; x < NX; x++) { double X = X0 + x * G, Y = Y0 + y * G; if (X > q[2] && X < q[4] && Y > q[3] && Y < q[5]) for (int l = 0; l < 2; l++) if (CE[l][id(x, y)].hb == int(q[0]) + 1) CE[l][id(x, y)].hb = int(q[1]) + 1; }      // a measuring line may enter the pad of its shunt
    for (auto& a : A) { double x0 = 1e9, y0 = 1e9, x1 = -1e9, y1 = -1e9; for (auto& q : a.p) { x0 = min(x0, q[0]); x1 = max(x1, q[0]); y0 = min(y0, q[1]); y1 = max(y1, q[1]); } for (int y = max(0, int((y0 - Y0) / G)); y <= min(NY - 1, int((y1 - Y0) / G) + 1); y++) for (int x = max(0, int((x0 - X0) / G)); x <= min(NX - 1, int((x1 - X0) / G) + 1); x++) if (inside(a.p, X0 + x * G, Y0 + y * G)) for (int l = 0; l < NL; l++) if (a.mask >> l & 1) CE[l][id(x, y)].area += a.c; }
    size_t S = size_t(N) * NL * 5; SS.assign(S, State{0, 0, 0, 0}); gm.assign(size_t(N) * NL, 0);
    auto el = [&] { return chrono::duration<double>(chrono::steady_clock::now() - t0).count(); };
    vector<int> ord(M.size()); iota(ord.begin(), ord.end(), 0); auto span = [&](int i) { double x0 = 1e9, x1 = -1e9, y0 = 1e9, y1 = -1e9; for (auto& p : M[i].pins) { x0 = min(x0, p.x); x1 = max(x1, p.x); y0 = min(y0, p.y); y1 = max(y1, p.y); } return x1 - x0 + y1 - y0; };
    vector<double> key(M.size()); for (size_t i = 0; i < M.size(); i++) key[i] = (M[i].kind == 1 ? 1000 : span(i)) * uniform_real_distribution<double>(.8, 1.25)(rng); sort(ord.begin(), ord.end(), [&](int a, int b) { return key[a] < key[b]; });
    PEN = getenv("PEN0") ? atof(getenv("PEN0")) : 2; fprintf(stderr, "maps %.1f s\n", el()); for (size_t i = 0; i < M.size(); i++) SAME[M[i].id].push_back(i); 
    if (getenv("INIT")) { ifstream q(getenv("INIT")); string l; int cu = -1; while (getline(q, l)) { istringstream z(l); string k; z >> k; if (k == "net") { int ok; string nm; z >> cu >> nm >> ok; cu = -1; for (size_t i = 0; i < M.size(); i++) if (M[i].name == nm && M[i].path.empty()) cu = i; if (cu >= 0) M[cu].done = ok; } else if (cu < 0) continue; else if (k == "path") { int c; z >> c; vector<array<int, 3>> p(c); for (auto& a : p) { double x, y; z >> a[0] >> x >> y; a[1] = lround((x - X0) / G); a[2] = lround((y - Y0) / G); } M[cu].path.push_back(p); } else { double x, y; z >> x >> y; M[cu].vias.push_back({int(lround((x - X0) / G)), int(lround((y - Y0) / G))}); } } for (auto& n : M) { bool ok = n.done; for (auto& p : n.pins) { int x = lround((p.x - X0) / G), y = lround((p.y - Y0) / G); bool on = false; for (auto& q : n.path) for (size_t k = 0; k + 1 < q.size(); k++) if (min(q[k][1], q[k + 1][1]) <= x && x <= max(q[k][1], q[k + 1][1]) && min(q[k][2], q[k + 1][2]) <= y && y <= max(q[k][2], q[k + 1][2])) on = true; ok &= on; } if (!ok) { n.path.clear(); n.vias.clear(); n.done = false; } } for (auto& n : M) mark(n, 1); ord.clear(); PEN = getenv("PEN") ? atof(getenv("PEN")) : 20; }
    for (int i : ord) { double t = el(); aside(M[i], -1); M[i].cost = lay2(M[i]); aside(M[i], 1); mark(M[i], 1); if (el() - t > 1 || !M[i].done) fprintf(stderr, "%s %.1f s %s\n", M[i].name.c_str(), el() - t, M[i].done ? "" : "NO WAY"); }
    vector<Net> best; double bc = 1e18; int polish = 0; int round = 0; set<string> bad;
    while (el() < T) { round++; AR = true; double tot = 0; int cl = 0, fail = 0, ov = 0, acp = 0; vector<int> R; vector<int> cc(M.size()), za(M.size()); static vector<int> stall; stall.resize(M.size()); for (size_t i = 0; i < M.size(); i++) { mark(M[i], -1); aside(M[i], -1); cc[i] = clash(M[i], true); za[i] = cc[i] == AC; acp = AC; aside(M[i], 1); mark(M[i], 1); if (!M[i].done) fail++; cl += cc[i]; ov += cc[i] - acp; }
        for (auto& n : M) { tot += n.vias.size() * VIA; for (auto& p : n.path) for (size_t q = 0; q + 1 < p.size(); q++) if (p[q][0] == p[q + 1][0]) tot += G * (abs(p[q][1] - p[q + 1][1]) + abs(p[q][2] - p[q + 1][2])) + TURN; }
        double score = 1e4 * fail + 50 * ov; for (auto& n : M) score += worth(n); if (score < bc) { bc = score; best = M; }
        if (polish && round < 12 && getenv("DBG")) { fprintf(stderr, "r%d ov %d score %.0f best %.0f", round, ov, score, bc); for (size_t i = 0; i < M.size(); i++) if (cc[i] - 0 && !za[i]) fprintf(stderr, " %s:%d", M[i].name.c_str(), cc[i]); fprintf(stderr, "\n"); }
        if (round % 10 == 1) { fprintf(stderr, "seed %s round %d t %.0f clash %d fail %d cost %.0f pen %.0f\n", v[4], round, el(), cl, fail, tot, PEN); if (fail) { for (auto& n : M) if (!n.done) fprintf(stderr, " %s", n.name.c_str()); fprintf(stderr, "\n"); } }
        if (ov || fail) { PEN = min<F>(PEN * GROW, PMAX); for (size_t i = 0; i < M.size(); i++) if (!M[i].done || (cc[i] && !za[i]) || (cc[i] && uniform_int_distribution<int>(0, stall[i]++)(rng) == 0)) R.push_back(i); shuffle(R.begin(), R.end(), rng); if (R.size() > 12 && round % 3) R.resize(R.size() * 2 / 3); }
        else { PEN = 90; if (!polish++) fprintf(stderr, "no overlaps from round %d, t %.0f, cost %.0f\n", round, el(), tot); for (int l = 0; l < NL; l++) for (auto& h : CE[l]) h.hist = 0; for (auto& h : hisv) h = 0; R.resize(M.size()); iota(R.begin(), R.end(), 0); shuffle(R.begin(), R.end(), rng); R.resize(max<size_t>(8, R.size() / 4)); }
        for (int i : R) { double tt = el(); mark(M[i], -1); auto old = M[i]; aside(M[i], -1); M[i].cost = lay2(M[i]); aside(M[i], 1); if (getenv("SLOW") && el() - tt > atof(getenv("SLOW"))) fprintf(stderr, "r%d %s %.1f s done %d\n", round, M[i].name.c_str(), el() - tt, int(M[i].done)); if (!M[i].done && old.done) M[i] = old; if (polish) { aside(M[i], -1); int c1 = clash(M[i], false); c1 -= AC; swap(M[i], old); int c0 = clash(M[i], false); c0 -= AC; swap(M[i], old); aside(M[i], 1); if (c1 > c0 || (c1 == c0 && worth(M[i]) >= worth(old) - 1e-6)) M[i] = old; } mark(M[i], 1); if (el() > T) break; }
    }
    ofstream o(v[2]); M = best; for (int l = 0; l < NL; l++) for (auto& h : CE[l]) h.oT = 0; fill(oV.begin(), oV.end(), 0); for (auto& n : M) mark(n, 1); int cl = 0, fail = 0; if (getenv("JOG")) { int k = 0; for (int t = 0; t < 4; t++) for (auto& n : M) { mark(n, -1); aside(n, -1); k += unjog(n); aside(n, 1); mark(n, 1); } fprintf(stderr, "small steps taken out %d\n", k); }
    o << fixed << setprecision(3); for (size_t i = 0; i < M.size(); i++) { auto& n = M[i]; mark(n, -1); aside(n, -1); int c = clash(n, false); aside(n, 1); mark(n, 1); cl += c; fail += !n.done; o << "net " << i << " " << n.name << " " << n.done << " " << c - AC << "/" << AC << " " << n.path.size() << " " << n.vias.size() << "\n"; for (auto& p : n.path) { o << "path " << p.size(); for (auto& q : p) o << " " << q[0] << " " << X0 + q[1] * G << " " << Y0 + q[2] * G; o << "\n"; } for (auto& q : n.vias) o << "via " << X0 + q[0] * G << " " << Y0 + q[1] * G << "\n"; }
    fprintf(stderr, "seed %s END cost %.0f clash %d fail %d rounds %d\n", v[4], bc, cl, fail, round);
}
