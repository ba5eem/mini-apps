/* The slow steps of pixels.py, for one processor.  pixels.py compiles this by itself if there is a compiler, and does the same
   in numpy if there is none.  Cells are numbered over the picture with a border of white cells round it, `wide` to a row.
   G[k][c][3 o + d]: how strongly colour c of cell k and colour d of the cell o further on are seen by the same pixels,
   o = 9 * rows down + columns across, from 0 (the cell itself) to 40 (4 down, 4 across). */
#include <math.h>
#include <stdlib.h>
#include <string.h>
#define GW 123

/* n pixels, each with C numbers: the cell it lies in, what the 5 x 5 cells round that one put into each number (h: C x n x 75), its trust w
   and the number y itself (C x n).  Pixels of one cell that come one after another are added up before they are put in their places. */
void gather(long n, int C, const int *home, const float *h, const float *w, const float *y, int wide, float *G, float *z)
{
    static float A[75][80] __attribute__((aligned(64)));
    for (long i = 0, j; i < n; i = j) {
        float b[80] __attribute__((aligned(64))) = { 0 };
        memset(A, 0, sizeof A);
        for (j = i; j < n && home[j] == home[i]; j++) for (int c = 0; c < C; c++) {
            float r[80] __attribute__((aligned(64))) = { 0 };
            const float trust = w[c * n + j], wy = trust * y[c * n + j];
            memcpy(r, h + (c * n + j) * 75, sizeof(float) * 75);
            for (int k = 0; k < 80; k++) b[k] += wy * r[k];
            for (int k = 0; k < 75; k++) {
                const float f = trust * r[k];
                float *to = A[k];
                for (int q = k / 3 * 3 / 16 * 16; q < 80; q++) to[q] += f * r[q];
            }
        }
        for (int a = 0; a < 25; a++) {
            const long k = home[i] + (a / 5 - 2) * wide + a % 5 - 2;
            for (int c = 0; c < 3; c++) {
                float *g = G + (k * 3 + c) * GW;
                const float *s = A[a * 3 + c];
                z[k * 3 + c] += b[a * 3 + c];
                for (int r = a / 5; r < 5; r++) {
                    const int first = r == a / 5 ? a % 5 : 0, len = (5 - first) * 3;
                    float *to = g + ((r - a / 5) * 9 + first - a % 5) * 3;
                    for (int q = 0; q < len; q++) to[q] += s[(r * 5 + first) * 3 + q];
                }
            }
        }
    }
}

/* q = G m, over all N cells */
void times(long N, int wide, const float *G, const float *m, float *q)
{
    memset(q, 0, sizeof(float) * N * 3);
    for (long k = 0; k < N; k++) for (int c = 0; c < 3; c++) {
        const float *g = G + (k * 3 + c) * GW, mk = m[k * 3 + c];
        if (g[c] == 0) continue;
        float t = 0;
        for (int i = 0; i < 5; i++) {
            const int o = i ? i * 9 - 4 : 0, len = i ? 27 : 15;
            const long at = (k + i * wide - (i ? 4 : 0)) * 3;
            if (at + len > N * 3) break;
            const float *s = g + o * 3, *mm = m + at;
            float *qq = q + at;
            for (int d = 0; d < len; d++) { t += s[d] * mm[d]; qq[d] += s[d] * mk; }
        }
        q[k * 3 + c] += t - g[c] * mk;                      /* the number with itself went in twice */
        for (int d = 0; d < 3; d++) if (d != c) q[k * 3 + d] -= g[d] * mk;     /* and so did its own other colours */
    }
}

/* For each of n cells: how far off each of its three numbers may be, if the 3 x 3 cells round it are as unsure as pi says and all
   others are known, leaving out what was known of the number itself. */
void window(long n, const int *cells, int wide, const float *G, const float *pi, float *s)
{
    enum { W = 9, J = 27 };
    static const int di[W] = { -1, -1, -1, 0, 0, 1, 1, 1, 0 }, dj[W] = { -1, 0, 1, -1, 1, -1, 0, 1, 0 };      /* the cell itself last */
    float A[J][J];
    for (long t = 0; t < n; t++) {
        const long k0 = cells[t];
        for (int a = 0; a < W; a++) {
            const long ka = k0 + di[a] * wide + dj[a];
            for (int b = a; b < W; b++) {
                const int o = (di[b] - di[a]) * 9 + dj[b] - dj[a];
                const long kb = k0 + di[b] * wide + dj[b];
                for (int c = 0; c < 3; c++) for (int d = 0; d < 3; d++)
                    A[a * 3 + c][b * 3 + d] = o >= 0 ? G[(ka * 3 + c) * GW + o * 3 + d] : G[(kb * 3 + d) * GW - o * 3 + c];
            }
            for (int c = 0; c < 3; c++) A[a * 3 + c][a * 3 + c] += pi[ka * 3 + c];
        }
        for (int j = 0; j < J - 3; j++) {                   /* take the others out, one after another */
            const float *u = A[j];
            const float d = 1.0f / (u[j] > 1e-9f ? u[j] : 1e-9f);
            for (int i = j + 1; i < J; i++) {
                const float f = u[i] * d;
                float *r = A[i];
                for (int p = i; p < J; p++) r[p] -= f * u[p];
            }
        }
        /* what is left is about the cell's own three numbers.  Each is judged without what was known of it before. */
        const float *a = A[J - 3] + J - 3, *b = A[J - 2] + J - 3, *c = A[J - 1] + J - 3;
        const double b0 = a[0], b1 = b[1], b2 = c[2], o1 = a[1], o2 = a[2], o3 = b[2], all = 2 * o1 * o2 * o3;
        s[t * 3] = 1 / (b0 - pi[k0 * 3] - (o1 * o1 * b2 - all + o2 * o2 * b1) / (b1 * b2 - o3 * o3));
        s[t * 3 + 1] = 1 / (b1 - pi[k0 * 3 + 1] - (o1 * o1 * b2 - all + o3 * o3 * b0) / (b0 * b2 - o2 * o2));
        s[t * 3 + 2] = 1 / (b2 - pi[k0 * 3 + 2] - (o2 * o2 * b1 - all + o3 * o3 * b0) / (b0 * b1 - o1 * o1));
    }
}

/* The weights of n pixels.  V places each way round the one a pixel lies in; ku, kv: how far off each is, as a step of the tables.
   T: the fine bumps by distance (F of them, 4 of which are not 0, from first[step] on), S: the coarse ones (K of them).
   W: (F down, 3 colours, F across), then if P is given 6 times (3 colours, K across, K down) for the slow changes P over the picture.
   h (n, V, V, 3): what each place's three colours put into the pixel. */
void weigh(long n, int V, int F, int K, const short *ku, const short *kv, const float *P, const float *T, const int *firstT,
           const float *S, const int *firstS, const float *W, float *h)
{
    const float *Wc = W + F * F * 3;
    float *turned = malloc(sizeof(float) * 6 * K * 3 * K), slow[1024];                  /* (term, down, colour, across) */
    for (int q = 0; q < 6; q++) for (int c = 0; c < 3; c++) for (int a = 0; a < K; a++) for (int d = 0; d < K; d++)
        turned[((q * K + d) * 3 + c) * K + a] = P ? Wc[((q * 3 + c) * K + a) * K + d] : 0;
    for (long i = 0; i < n; i++) {
        if (P) for (int k = 0; k < K * 3 * K; k++) {
            float t = 0;
            for (int q = 0; q < 6; q++) t += P[i * 6 + q] * turned[q * K * 3 * K + k];
            slow[k] = t;
        }
        for (int r = 0; r < V; r++, h += V * 3) {
            const int s = kv[i * V + r];
            const float *b = T + (long)s * F + firstT[s], *w = W + firstT[s] * 3 * F;
            const float *bs = S + (long)s * K + firstS[s], *ws = slow + firstS[s] * 3 * K;
            float row[96], rs[64];
            for (int k = 0; k < 3 * F; k++) row[k] = b[0] * w[k] + b[1] * w[k + 3 * F] + b[2] * w[k + 6 * F] + b[3] * w[k + 9 * F];
            if (P) for (int k = 0; k < 3 * K; k++) rs[k] = bs[0] * ws[k] + bs[1] * ws[k + 3 * K] + bs[2] * ws[k + 6 * K] + bs[3] * ws[k + 9 * K];
            for (int q = 0; q < V; q++) {
                const int s2 = ku[i * V + q];
                const float *a = T + (long)s2 * F + firstT[s2], *as = S + (long)s2 * K + firstS[s2];
                for (int c = 0; c < 3; c++) {
                    const float *x = row + c * F + firstT[s2], *y = rs + c * K + firstS[s2];
                    float t = a[0] * x[0] + a[1] * x[1] + a[2] * x[2] + a[3] * x[3];
                    if (P) t += as[0] * y[0] + as[1] * y[1] + as[2] * y[2] + as[3] * y[3];
                    h[q * 3 + c] = t;
                }
            }
        }
    }
    free(turned);
}

/* The other way: the numbers X (3 colours) of the V x V places round each pixel's own (seat, `across` to a row), each times its
   bumps and added up: f (n, all), in the order of W above. */
void bumps(long n, int V, int F, int K, const int *seat, int across, const float *X, const short *ku, const short *kv, const float *P,
           const float *T, const int *firstT, const float *S, const int *firstS, float *f, int all)
{
    const int R = V / 2;
    for (long i = 0; i < n; i++, f += all) {
        float down[16 * 45] = { 0 }, ds[16 * 45] = { 0 }, sl[1024] = { 0 };
        const int V3 = V * 3;
        memset(f, 0, sizeof(float) * all);
        for (int r = 0; r < V; r++) {
            const float *x = X + ((long)seat[i] + (long)(r - R) * across - R) * 3;
            const int s = kv[i * V + r];
            for (int e = 0; e < 4; e++) {
                const float b = T[(long)s * F + firstT[s] + e], bs = S[(long)s * K + firstS[s] + e];
                float *to = down + (firstT[s] + e) * V3, *ts = ds + (firstS[s] + e) * V3;
                for (int k = 0; k < V3; k++) to[k] += b * x[k];
                if (P) for (int k = 0; k < V3; k++) ts[k] += bs * x[k];
            }
        }
        for (int q = 0; q < V; q++) {
            const int s = ku[i * V + q];
            for (int e = 0; e < 4; e++) {
                const int a = firstT[s] + e, as = firstS[s] + e;
                const float b = T[(long)s * F + a], bs = S[(long)s * K + as];
                for (int d = 0; d < F; d++) for (int c = 0; c < 3; c++) f[(d * 3 + c) * F + a] += b * down[d * V3 + q * 3 + c];
                if (P) for (int c = 0; c < 3; c++) for (int d = 0; d < K; d++) sl[(c * K + as) * K + d] += bs * ds[d * V3 + q * 3 + c];
            }
        }
        if (P) for (int t = 0; t < 6; t++) for (int k = 0; k < 3 * K * K; k++) f[F * F * 3 + t * 3 * K * K + k] = P[i * 6 + t] * sl[k];
    }
}

/* From what n pixels see of a screen's real pixels to what they see of the cells.  h (n, V, V, 3) as above, over real pixels (seat,
   H to a row), each of which blends L x L cells from fd, fa on with the slopes s (glass.py).  X: the cells as guessed (in the picture with
   its border, `wide` to a row and `off` cells less of it than glass.py keeps).  out (n, 75); put: what the real pixels as guessed give;
   less: the same less what the cells as guessed give through `out`; more: the spread that no straight line in the cells explains. */
void through(long n, int V, const int *seat, int H, const int *home, int wide, int off, const float *h, const float *mean, const float *rest,
             const float *s, const int *fd, const int *fa, int L, const float *X, float *out, float *put, float *less, float *more)
{
    const int R = V / 2;
    memset(out, 0, sizeof(float) * n * 75);
    for (long i = 0; i < n; i++, out += 75) {
        const int y0 = seat[i] / H - R, x0 = seat[i] % H - R, cy = home[i] / wide + off - 2, cx = home[i] % wide + off - 2;
        float a = 0, v = 0, b = 0;
        for (int r = 0; r < V; r++) for (int q = 0; q < V; q++, h += 3) {
            const long k = (long)(y0 + r) * H + x0 + q;
            const float *m = mean + k * 3, *e = rest + k * 3, *g = s + k * L * L * 3;
            for (int c = 0; c < 3; c++) a += h[c] * m[c], v += h[c] * h[c] * e[c];
            for (int p = 0; p < L; p++) {
                const int down = fd[y0 + r] + p - cy;
                if (down < 0 || down > 4) continue;
                for (int t = 0; t < L; t++) {
                    const int across = fa[x0 + q] + t - cx;
                    if (across < 0 || across > 4) continue;
                    for (int c = 0; c < 3; c++) out[(down * 5 + across) * 3 + c] += h[c] * g[(p * L + t) * 3 + c];
                }
            }
        }
        for (int d = 0; d < 5; d++) {
            const float *x = X + ((long)home[i] + (d - 2) * wide - 2) * 3;
            for (int k = 0; k < 15; k++) b += out[d * 15 + k] * x[k];
        }
        put[i] = a, less[i] = a - b, more[i] = v;
    }
}

/* For screen() below, from ../mac/glass.c.  A cell's level is a number from 0 (black) to 1 (white) in light.
   For one colour: the middle value and leftover spread of every real screen pixel, given how likely each level is in every cell, and how
   much each pixel changes with each cell it blends (its slope). */
#define TOP 8192                                        /* the curve from what is blended to light, for -0.25 to 1.25 */
static inline float curve(const float *t, float u) {
    float x = (u + 0.25f) * (TOP / 1.5f);
    if (x < 0) x = 0;
    if (x > TOP - 1.001f) x = TOP - 1.001f;
    const int i = (int)x;
    return t[i] + (x - i) * (t[i + 1] - t[i]);
}

/* cells: C x C, padded.  p: how likely each of M levels is (C, C, M).  q: the same, never quite sure (for the slopes).
   fd, wd: for each of H rows of pixels the first cell it touches and its share of each of L cells; fa, wa: the same across. */
void screen(int C, int M, int H, int L, const float *lev, const float *num, const float *t, const float *p, const float *q,
            const int *fd, const float *wd, const int *fa, const float *wa, float *mean, float *rest, float *slope) {
    float *mp = malloc(C * C * 4 * sizeof(float));      /* what is blended: middle and spread; the level: middle and spread, from q */
    for (long i = 0; i < (long)C * C; i++) {
        float a = 0, b = 0, c = 0, d = 0;
        for (int k = 0; k < M; k++) {
            a += p[i * M + k] * num[k];
            b += p[i * M + k] * num[k] * num[k];
            c += q[i * M + k] * lev[k];
            d += q[i * M + k] * lev[k] * lev[k];
        }
        mp[4 * i] = a, mp[4 * i + 1] = fmaxf(b - a * a, 0), mp[4 * i + 2] = c, mp[4 * i + 3] = fmaxf(d - c * c, 1e-6f);
    }
    for (int y = 0; y < H; y++) for (int x = 0; x < H; x++) {
        float w[64], u = 0, v = 0;
        long at[64];
        int big = 0;
        for (int i = 0; i < L; i++) for (int j = 0; j < L; j++) {
            const int k = i * L + j;
            at[k] = (long)(fd[y] + i) * C + fa[x] + j;
            w[k] = wd[y * L + i] * wa[x * L + j];
            u += w[k] * mp[4 * at[k]];
            v += w[k] * w[k] * mp[4 * at[k] + 1];
            if (w[k] * w[k] * (mp[4 * at[k] + 1] + 1e-6f) > w[big] * w[big] * (mp[4 * at[big] + 1] + 1e-6f)) big = k;
        }
        float *s = slope + ((long)y * H + x) * L * L, first = 0, second = 0, told = 0;
        for (int k = 0; k < L * L; k++) {
            s[k] = 0;
            if (fabsf(w[k]) < 0.004f) continue;
            const float *m = mp + 4 * at[k], mid = u - w[k] * m[0], sd = sqrtf(3 * fmaxf(v - w[k] * w[k] * m[1], 0));
            float cov = 0;
            for (int l = 0; l < M; l++) {
                const float z = mid + w[k] * num[l], a = curve(t, z), b = curve(t, z - sd), c = curve(t, z + sd);
                const float g = a * (2 / 3.f) + (b + c) / 6;
                cov += q[at[k] * M + l] * (lev[l] - m[2]) * g;
                if (k == big) {
                    first += p[at[k] * M + l] * g;
                    second += p[at[k] * M + l] * (a * a * (2 / 3.f) + (b * b + c * c) / 6);
                }
            }
            s[k] = cov / m[3];
        }
        for (int k = 0; k < L * L; k++) {               /* the spread that the slopes explain */
            float a = 0, b = 0;
            for (int l = 0; l < M; l++) a += p[at[k] * M + l] * lev[l], b += p[at[k] * M + l] * lev[l] * lev[l];
            told += s[k] * s[k] * fmaxf(b - a * a, 0);
        }
        mean[(long)y * H + x] = first;
        rest[(long)y * H + x] = fmaxf(second - first * first - told, 0);
    }
    free(mp);
}

