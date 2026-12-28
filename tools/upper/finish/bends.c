/* fewest-bends course on a raster of free cells; used by unstep.py --deep, which compiles it into its cache.
   cost = length in mm + 2 per 45 degree bend + 3 per 90 degree bend; every leg has at least a given number of cells. */
#include <stdlib.h>
#include <math.h>
static const int DX[8] = {1, 1, 0, -1, -1, -1, 0, 1}, DY[8] = {0, 1, 1, 1, 0, -1, -1, -1};
static void scan(int nx, int ny, const unsigned char *fr, const float *E, int d, int m, float u, float *F, int *B, int *run) {
    int dx = DX[d], dy = DY[d], off = dy * nx + dx;
    for (int j = 0; j < ny; j++) {
        int y = dy >= 0 ? j : ny - 1 - j;
        for (int i = 0; i < nx; i++) {
            int x = dx >= 0 ? i : nx - 1 - i, q = y * nx + x, in = x - dx >= 0 && x - dx < nx && y - dy >= 0 && y - dy < ny;
            F[q] = INFINITY; B[q] = -1; run[q] = -1;
            if (!fr[q]) continue;
            run[q] = in ? run[q - off] + 1 : 0;
            if (in) { F[q] = F[q - off] + u; B[q] = B[q - off]; }
            if (run[q] >= m) { float c = E[q - m * off] + m * u; if (c < F[q]) { F[q] = c; B[q] = q - m * off; } }
        }
    }
}
/* m[8] cells for inner legs, me[8] for the first and last; da, dc = extra cost of the end directions (INFINITY = not allowed);
   out = x, y, direction of the leg that ends there; returns the number of corners with both ends, 0 = none */
int course(int nx, int ny, const unsigned char *fr, int ax, int ay, int cx, int cy, const float *da, const float *dc, const int *m, const int *me, float cell, int bends, int *out, float *cost) {
    size_t n = (size_t)nx * ny; int K = bends + 1, bk = -1, bd = -1, cnt = 0; float best = INFINITY;
    float *E = malloc(8 * n * sizeof(float)), *F = malloc(8 * n * sizeof(float)), *F2 = malloc(n * sizeof(float)); int *run = malloc(n * sizeof(int)), *B2 = malloc(n * sizeof(int));
    int **H = calloc(K, sizeof(int *)); unsigned char **D = calloc(K, sizeof(unsigned char *)); int last = -1;
    for (size_t i = 0; i < 8 * n; i++) E[i] = INFINITY;
    for (int d = 0; d < 8; d++) E[d * n + (size_t)ay * nx + ax] = da[d];
    size_t t = (size_t)cy * nx + cx;
    for (int k = 0; k < K; k++) {
        H[k] = malloc(8 * n * sizeof(int)); D[k] = malloc(8 * n);
        for (int d = 0; d < 8; d++) {
            float u = cell * (d & 1 ? 1.41421356f : 1.f);
            scan(nx, ny, fr, E + d * n, d, me[d], u, F2, B2, run);
            if (isfinite(dc[d]) && F2[t] + dc[d] < best) { best = F2[t] + dc[d]; bk = k; bd = d; last = B2[t]; }
            scan(nx, ny, fr, E + d * n, d, k ? m[d] : me[d], u, F + d * n, H[k] + d * n, run);
        }
        if (bk >= 0 && bk < k) break;
        if (k == K - 1) break;
        for (int d = 0; d < 8; d++) for (size_t i = 0; i < n; i++) {
            float b = INFINITY; int w = 0;
            for (int z = -2; z <= 2; z++) if (z) { int q = (d + z) & 7; float v = F[q * n + i] + (abs(z) == 1 ? 2.f : 3.f); if (v < b) { b = v; w = q; } }
            E[d * n + i] = b; D[k][d * n + i] = w;
        }
    }
    if (bk >= 0) {
        int k = bk, d = bd, i = last, r[64][3], c = 0; r[c][0] = cx; r[c][1] = cy; r[c++][2] = d;
        for (;;) {
            r[c][0] = i % nx; r[c][1] = i / nx;
            if (!k) { r[c++][2] = -1; break; }
            k--; d = D[k][d * n + i]; r[c++][2] = d; i = H[k][d * n + i];
        }
        for (int j = 0; j < c; j++) for (int z = 0; z < 3; z++) out[3 * j + z] = r[c - 1 - j][z];
        cnt = c; *cost = best;
    }
    for (int k = 0; k < K; k++) { free(H[k]); free(D[k]); }
    free(H); free(D); free(E); free(F); free(F2); free(run); free(B2); return cnt;
}
