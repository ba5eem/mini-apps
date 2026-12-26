/* The slow steps of pixels.py, for one processor.  pixels.py compiles this by itself if there is a compiler, and does the same
   in numpy if there is none.  Cells are numbered over the picture with a border of white cells round it, `wide` to a row.
   G[k][c][3 o + d]: how strongly colour c of cell k and colour d of the cell o further on are seen by the same pixels,
   o = 9 * rows down + columns across, from 0 (the cell itself) to 40 (4 down, 4 across). */
#include <string.h>
#define GW 123

/* n pixels: the cell each lies in, what the 5 x 5 cells round that one put into it (h: n x 75), its trust w and its number y */
void gather(long n, const int *home, const float *h, const float *w, const float *y, int wide, float *G, float *z)
{
    for (long i = 0; i < n; i++, h += 75) for (int a = 0; a < 25; a++) {
        const long k = home[i] + (a / 5 - 2) * wide + a % 5 - 2;
        for (int c = 0; c < 3; c++) {
            const float f = w[i] * h[a * 3 + c];
            float *g = G + (k * 3 + c) * GW;
            z[k * 3 + c] += f * y[i];
            for (int r = a / 5; r < 5; r++) {
                const int first = r == a / 5 ? a % 5 : 0, len = (5 - first) * 3;
                float *to = g + ((r - a / 5) * 9 + first - a % 5) * 3;
                const float *s = h + (r * 5 + first) * 3;
                for (int q = 0; q < len; q++) to[q] += f * s[q];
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
