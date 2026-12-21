#!/usr/bin/env python3
"""fastgrid.py : the search of gridroute.astar_n compiled with numba (same moves, costs and result).
State = (layer, ix, iy, direction 0..7 or 8 = none). Used automatically by gridroute.astar_n when numba is installed."""
import heapq
import numpy as np
from numba import njit

DX = np.array([1, 1, 0, -1, -1, -1, 0, 1], np.int64); DY = np.array([0, 1, 1, 1, 0, -1, -1, -1], np.int64)


@njit(cache=True)
def core(blocked, starts, tgt, ta, tb, tmask, tcost, H, s, bend, limit, dx, dy):
    L, ny, nx = blocked.shape; n = L * ny * nx * 9
    best = np.full(n, 1e18); prev = np.full(n, -1, np.int64)
    heap = [(0.0, 0)]; heap.pop()
    for i in range(starts.shape[0]):
        li, ix, iy = starts[i, 0], starts[i, 1], starts[i, 2]; u = ((li * ny + iy) * nx + ix) * 9 + 8
        best[u] = 0.0; heapq.heappush(heap, (H[iy, ix], u))
    done = -1; pops = 0
    while len(heap) > 0:
        f, u = heapq.heappop(heap)
        d = u % 9; c = u // 9; ix = c % nx; c //= nx; iy = c % ny; li = c // ny
        g = best[u]
        if f - H[iy, ix] > g + 1e-9: continue
        if tgt[li, iy, ix]:
            done = u; break
        pops += 1
        if pops > limit: break
        for k in range(8):
            turn = 0
            if d != 8:
                turn = min((k - d) % 8, (d - k) % 8)
                if turn > 2: continue
            jx = ix + dx[k]; jy = iy + dy[k]
            if jx < 0 or jx >= nx or jy < 0 or jy >= ny or blocked[li, jy, jx]: continue
            step = s * (1.4142 if (dx[k] != 0 and dy[k] != 0) else 1.0)
            ng = g + step + bend * turn
            v = ((li * ny + jy) * nx + jx) * 9 + k
            if ng < best[v]:
                best[v] = ng; prev[v] = u; heapq.heappush(heap, (ng + H[jy, jx], v))
        for t in range(ta.shape[0]):
            if ta[t] == li: lb = tb[t]
            elif tb[t] == li: lb = ta[t]
            else: continue
            if tmask[t, iy, ix] or blocked[lb, iy, ix]: continue
            v = ((lb * ny + iy) * nx + ix) * 9 + 8; ng = g + tcost[t]
            if ng < best[v]:
                best[v] = ng; prev[v] = u; heapq.heappush(heap, (ng + H[iy, ix], v))
    if done < 0: return -1.0, np.zeros((0, 3), np.int64)
    cnt = 0; u = done
    while u >= 0:
        cnt += 1; u = prev[u]
    path = np.zeros((cnt, 3), np.int64); u = done; i = cnt - 1
    while u >= 0:
        c = u // 9; ix = c % nx; c //= nx; iy = c % ny; li = c // ny
        path[i, 0] = li; path[i, 1] = ix; path[i, 2] = iy; i -= 1; u = prev[u]
    return best[done], path


def astar_n_fast(W, blocked, starts, tgt, trans, hmap=None, bend=0.3, limit=4000000):
    """blocked: list of 2D maps; tgt: list of 2D target maps; trans: [(la, lb, mask, cost)]"""
    bl = np.ascontiguousarray(np.stack(blocked)); tg = np.ascontiguousarray(np.stack(tgt))
    st = np.array(starts, np.int64).reshape(-1, 3)
    ta = np.array([t[0] for t in trans], np.int64); tb = np.array([t[1] for t in trans], np.int64)
    tm = np.ascontiguousarray(np.stack([t[2] for t in trans])); tc = np.array([t[3] for t in trans], np.float64)
    H = np.zeros(bl.shape[1:]) if hmap is None else np.ascontiguousarray(hmap, dtype=np.float64)
    cost, path = core(bl, st, tg, ta, tb, tm, tc, H, float(W.s), float(bend), int(limit), DX, DY)
    if cost < 0: return None
    return cost, [(int(a), int(b_), int(c)) for a, b_, c in path]
