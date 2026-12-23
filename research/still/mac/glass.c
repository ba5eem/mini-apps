/* The two slow parts of glass.py.  A cell's level is a number from 0 (black) to 1 (white) in light.

   pixels   for one colour: the middle value and leftover spread of every real screen pixel, given how likely each level is
            in every cell, and how much each pixel changes with each cell it blends (its slope).
   cavity   for every cell: what the photo and the other cells say of its three numbers.                                      */
#include <math.h>
#include <string.h>
#include <stdlib.h>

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
void pixels(int C, int M, int H, int L, const float *lev, const float *num, const float *t, const float *p, const float *q,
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

/* n cells.  For cell i: row[i], col[i] its place among the padded cells (C across); py[i], px[i] the first pixel of its view of
   V x V pixels; where[i] which of the places it belongs to.  G (places, 3VV, 3VV): how the photo joins two pixels.
   r (n, 3VV): what the photo has too much of at each pixel, seen through the same.  rest (H, H, 3), slope (H, H, LL, 3).  x, pi, tau (C, C, 3).
   Out: mu, var (n, 3).  all[i]: also add how the errors of the pixels in view go together to cov (places, 3VV, 3VV).          */
void cavity(int n, int C, int H, int L, int V, int R, const int *row, const int *col, const int *py, const int *px, const int *where,
            const float *weight, const float *G, const float *r, const float *rest, const float *slope,
            const int *fd, const int *fa, const float *x, const float *var0, const float *pi, const float *tau, const int *all,
            float *mu, float *var, double *cov) {
    const int K = 3 * V * V, W = 2 * R + 1, J = 3 * W * W, mid = 3 * (W * W / 2);
    float *A = malloc(J * J * sizeof(float)), *GJ = malloc((long)J * K * sizeof(float)), *own = malloc(K * sizeof(float));
    float *I = malloc(J * J * sizeof(float)), *JI = malloc((long)J * K * sizeof(float));
    int *cnt = malloc(J * sizeof(int)), *who = malloc((long)J * V * V * sizeof(int));
    float *amt = malloc((long)J * V * V * sizeof(float));
    for (int i = 0; i < n; i++) {
        const float *g = G + (long)where[i] * K * K, *q = r + (long)i * K, wt = weight[i];
        memset(cnt, 0, J * sizeof(int));                /* which pixels each unknown changes, and how much */
        for (int a = 0; a < V; a++) for (int b = 0; b < V; b++) {
            const long at = (long)(py[i] + a) * H + px[i] + b;
            for (int c = 0; c < 3; c++) own[3 * (a * V + b) + c] = rest[3 * at + c];
            for (int k = 0; k < L; k++) for (int l = 0; l < L; l++) {
                const int cy = fd[py[i] + a] + k, cx = fa[px[i] + b] + l, dy = cy - row[i] + R, dx = cx - col[i] + R;
                const int in = dy >= 0 && dy < W && dx >= 0 && dx < W;
                for (int c = 0; c < 3; c++) {
                    const float s = slope[(at * L * L + k * L + l) * 3 + c];
                    if (fabsf(s) < 0.004f) continue;
                    if (!in) {
                        own[3 * (a * V + b) + c] += s * s * var0[((long)cy * C + cx) * 3 + c];
                        continue;
                    }
                    const int j = 3 * (dy * W + dx) + c;
                    who[(long)j * V * V + cnt[j]] = 3 * (a * V + b) + c;
                    amt[(long)j * V * V + cnt[j]++] = s;
                }
            }
        }
        for (int j = 0; j < J; j++) {
            float *t = GJ + (long)j * K;
            memset(t, 0, K * sizeof(float));
            for (int k = 0; k < cnt[j]; k++) {
                const float s = amt[(long)j * V * V + k], *ga = g + (long)who[(long)j * V * V + k] * K;
                for (int b = 0; b < K; b++) t[b] += s * ga[b];
            }
        }
        for (int b = 0; b < K; b += 9) for (int j = 0; j < J; j += 15)      /* the same turned on its side, which adds up faster */
            for (int u = b; u < b + 9; u++) for (int k = j; k < j + 15; k++) JI[(long)u * J + k] = GJ[(long)k * K + u];
        float y[512], z[512];
        for (int j = 0; j < J; j++) {
            const long c = ((long)(row[i] - R + j / 3 / W) * C + col[i] - R + j / 3 % W) * 3 + j % 3;
            const int *wj = who + (long)j * V * V;
            const float *aj = amt + (long)j * V * V;
            float *u = A + j * J, s = 0;
            memset(u, 0, J * sizeof(float));
            for (int m = 0; m < cnt[j]; m++) {
                const float t = aj[m] * wt, *v = JI + (long)wj[m] * J;
                for (int k = j; k < J; k++) u[k] += t * v[k];
                s += aj[m] * q[wj[m]];
            }
            u[j] += pi[c];
            y[j] = s * wt + tau[c] - pi[c] * x[c];
        }
        for (int j = 0; j < J; j++) {                   /* A = U'U; 1/U[j][j] on the diagonal */
            float *u = A + j * J;
            const float d = 1.0f / sqrtf(u[j] > 1e-9f ? u[j] : 1e-9f);
            for (int k = j; k < J; k++) u[k] *= d;
            for (int k = j + 1; k < J; k++) {
                const float a = u[k];
                float *v = A + k * J;
                for (int m = k; m < J; m++) v[m] -= a * u[m];
            }
            u[j] = d;
        }
        for (int j = 0; j < J; j++) {
            y[j] *= A[j * J + j];
            const float a = y[j], *u = A + j * J;
            for (int k = j + 1; k < J; k++) y[k] -= a * u[k];
        }
        for (int c = 0; c < 3; c++) {                   /* a column of the inverse: U'U z = e */
            memset(z, 0, sizeof z);
            z[mid + c] = 1;
            for (int j = mid + c; j < J; j++) {
                z[j] *= A[j * J + j];
                const float a = z[j], *u = A + j * J;
                for (int k = j + 1; k < J; k++) z[k] -= a * u[k];
            }
            float v = 0, m = 0;
            for (int j = mid + c; j < J; j++) v += z[j] * z[j], m += z[j] * y[j];
            var[3 * i + c] = v;
            mu[3 * i + c] = x[((long)row[i] * C + col[i]) * 3 + c] + m;
        }
        if (all[i]) {
            for (int c = 0; c < J; c++) {               /* I: the rows of U'^-1, so that I'I is the inverse */
                memset(z, 0, sizeof z);
                z[c] = 1;
                for (int j = c; j < J; j++) {
                    z[j] *= A[j * J + j];
                    const float a = z[j], *u = A + j * J;
                    for (int k = j + 1; k < J; k++) z[k] -= a * u[k];
                }
                memcpy(I + c * J, z, J * sizeof(float));                  /* I[c][j] = (U'^-1)[j][c] */
            }
            memset(JI, 0, (long)J * K * sizeof(float));  /* pixels by I: (K, J) */
            for (int j = 0; j < J; j++) for (int k = 0; k < cnt[j]; k++) {
                float *t = JI + (long)who[(long)j * V * V + k] * J;
                const float s = amt[(long)j * V * V + k], *v = I + j * J;
                for (int m = 0; m < J; m++) t[m] += s * v[m];
            }
            double *o = cov + (long)where[i] * K * K;
            for (int a = 0; a < K; a++) {
                const float *ta = JI + (long)a * J;
                for (int b = a; b < K; b++) {
                    const float *tb = JI + (long)b * J;
                    float s = 0;
                    for (int m = 0; m < J; m++) s += ta[m] * tb[m];
                    o[(long)a * K + b] += s;
                }
                o[(long)a * K + a] += own[a];
            }
        }
    }
    free(A), free(GJ), free(I), free(JI), free(cnt), free(who), free(amt), free(own);
}
