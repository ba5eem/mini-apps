/* The slow steps that look at the photo itself: where a cell lies in it, and what the photo shows there.  quick.py compiles this and puts it in the place of the
   Python functions named over each function.  Everything can be shared out over several threads; one is what is used unless quick.py is told otherwise.

   A photo is three planes, one for each colour, of numbers of 16 bits (half) or 32 bits (float): `planes` says where they are, `half_` which of the two. */
#include <math.h>
#include <pthread.h>
#include <stdatomic.h>
#include <stdint.h>
#include <stdlib.h>
#include <string.h>
#if defined(__AVX512F__) || defined(__F16C__)
#include <immintrin.h>
#endif
#define SIDE 375
#define B 32                                            /* so many places are worked out together */
typedef _Float16 half;

/* rows of numbers from 32 to 16 bits and back */
static void halves(const float *a, half *o, long n)
{
    long k = 0;
#if defined(__AVX512F__)
    for (; k + 16 <= n; k += 16) _mm256_storeu_si256((__m256i *)(o + k), _mm512_cvtps_ph(_mm512_loadu_ps(a + k), _MM_FROUND_TO_NEAREST_INT | _MM_FROUND_NO_EXC));
#elif defined(__F16C__)
    for (; k + 8 <= n; k += 8) _mm_storeu_si128((__m128i *)(o + k), _mm256_cvtps_ph(_mm256_loadu_ps(a + k), _MM_FROUND_TO_NEAREST_INT | _MM_FROUND_NO_EXC));
#endif
    for (; k < n; k++) o[k] = (half)a[k];
}
static void wholes(const half *a, float *o, long n)
{
    long k = 0;
#if defined(__AVX512F__)
    for (; k + 16 <= n; k += 16) _mm512_storeu_ps(o + k, _mm512_cvtph_ps(_mm256_loadu_si256((const __m256i *)(a + k))));
#elif defined(__F16C__)
    for (; k + 8 <= n; k += 8) _mm256_storeu_ps(o + k, _mm256_cvtph_ps(_mm_loadu_si128((const __m128i *)(a + k))));
#endif
    for (; k < n; k++) o[k] = a[k];
}

/* ---------------------------------------------------------------------------------------------- several threads */
typedef void (*Work)(void *what, long from, long to);
typedef struct { Work f; void *what; long n, piece; atomic_long next; } Shared;
static int hands = 1;
void threads(int n) { hands = n < 1 ? 1 : n > 16 ? 16 : n; }
static void *hand(void *s_)
{
    Shared *s = s_;
    for (;;) {
        const long a = atomic_fetch_add(&s->next, s->piece);
        if (a >= s->n) return NULL;
        s->f(s->what, a, a + s->piece < s->n ? a + s->piece : s->n);
    }
}
void share(Work f, void *what, long n, long piece)
{
    Shared s = { f, what, n, piece, 0 };
    pthread_t t[16];
    int k = 0;
    if (hands > 1 && n > piece) for (; k < hands - 1; k++) if (pthread_create(&t[k], NULL, hand, &s)) break;
    hand(&s);
    while (k--) pthread_join(t[k], NULL);
}

/* ---------------------------------------------------------------------------------------------- where a place on the picture lies in the photo */
typedef struct {                                        /* the same as Places in ../final/frame.py and ../reader/places.py, and Lens in ../anylens/lens.py */
    double H[9], k1, cx, cy, half;                      /* the flat picture, one number of bend, the middle of the photo, half its diagonal */
    const double *coef, *net, *r, *out;                 /* surfaces (3 colours, 2, terms); the net (2, 15, 15) or 0; a Lens' two tables or 0 */
    double a, b, x, y, last;                            /* a Lens' own numbers */
    long order, terms, nr;
} Map;

static void bspline(double x, int *first, double w[4])
{
    const double f = floor(x), t = x - f, s = 1 - t;
    *first = (int)f - 1;
    w[0] = s * s * s / 6, w[1] = 2 / 3. - t * t + t * t * t / 2, w[2] = 2 / 3. - s * s + s * s * s / 2, w[3] = t * t * t / 6;
}

/* a table with uneven steps, straight lines between: numpy's interp */
static double interp(double x, const double *X, const double *Y, long n)
{
    if (x <= X[0]) return Y[0];
    if (x >= X[n - 1]) return Y[n - 1];
    long lo = 0, hi = n - 1;
    while (hi - lo > 1) { const long m = (lo + hi) / 2; if (X[m] <= x) lo = m; else hi = m; }
    return Y[lo] + (x - X[lo]) * (Y[hi] - Y[lo]) / (X[hi] - X[lo]);
}

static void coarse_(const Map *m, int n, const double *restrict u, const double *restrict v, double *restrict x, double *restrict y)
{
    const double *H = m->H, h2 = m->k1 / (m->half * m->half);
    double X[B], Y[B];
    for (int k = 0; k < n; k++) {
        const double w = 1000 / (H[6] * u[k] + H[7] * v[k] + H[8]);
        X[k] = (H[0] * u[k] + H[1] * v[k] + H[2]) * w, Y[k] = (H[3] * u[k] + H[4] * v[k] + H[5]) * w;
    }
    if (!m->r) for (int k = 0; k < n; k++) {
        double p = X[k], q = Y[k];
        for (int t = 0; t < 6; t++) { const double s = 1 / (1 + h2 * (p * p + q * q)); p = X[k] * s, q = Y[k] * s; }
        x[k] = p + m->cx, y[k] = q + m->cy;
    }
    else for (int k = 0; k < n; k++) {
        const double p = X[k] - m->x, q = Y[k] - m->y, o = sqrt(p * p + q * q) / m->half;
        double r = interp(o, m->out, m->r, m->nr), g = 1;
        if (r < m->last * .999) { const double r2 = r * r; r -= (r * (1 + m->a * r2 + m->b * r2 * r2) - o) / (1 + 3 * m->a * r2 + 5 * m->b * r2 * r2); }
        if (o >= 1e-6) g = r / (o > 1e-9 ? o : 1e-9);
        x[k] = p * g + m->x + m->cx, y[k] = q * g + m->y + m->cy;
    }
}

static void where_(const Map *m, int p, int n, const double *restrict u, const double *restrict v, double *restrict x, double *restrict y)
{
    double a[B], b[B], du[B] = { 0 }, dv[B] = { 0 };
    const double *cu = m->coef + p * 2 * m->terms, *cv = cu + m->terms;
    for (int k = 0; k < n; k++) a[k] = u[k] * (2. / SIDE) - 1, b[k] = v[k] * (2. / SIDE) - 1;
    long at = m->terms;
    for (int i = (int)m->order; i >= 0; i--) {                                  /* the terms are a^i b^j, i first, j up to order - i */
        const int len = (int)m->order - i + 1;
        double s[B] = { 0 }, t[B] = { 0 };
        at -= len;
        for (int j = len - 1; j >= 0; j--) for (int k = 0; k < n; k++) s[k] = s[k] * b[k] + cu[at + j], t[k] = t[k] * b[k] + cv[at + j];
        for (int k = 0; k < n; k++) du[k] = du[k] * a[k] + s[k], dv[k] = dv[k] * a[k] + t[k];
    }
    if (m->net) for (int k = 0; k < n; k++) {
        double q[2] = { u[k] / SIDE, v[k] / SIDE }, w[2][4];
        int f[2];
        for (int e = 0; e < 2; e++) bspline(1 + (q[e] < -.02 ? -.02 : q[e] > 1.02 ? 1.02 : q[e]) * 12, &f[e], w[e]);
        for (int i = 0; i < 4; i++) for (int j = 0; j < 4; j++) {
            int r = f[1] + i, c = f[0] + j;                                     /* past the rim the net is its own mirror, as in scipy */
            r = r < 0 ? -r : r > 14 ? 28 - r : r, c = c < 0 ? -c : c > 14 ? 28 - c : c;
            const double much = w[1][i] * w[0][j];
            du[k] += much * m->net[r * 15 + c], dv[k] += much * m->net[225 + r * 15 + c];
        }
    }
    for (int k = 0; k < n; k++) du[k] += u[k], dv[k] += v[k];
    coarse_(m, n, du, dv, x, y);
}

/* Places.__call__ */
void where(const Map *m, int p, long n, const double *u, const double *v, double *x, double *y)
{
    for (long k = 0; k < n; k += B) where_(m, p, n - k < B ? (int)(n - k) : B, u + k, v + k, x + k, y + k);
}

/* Places.coarse */
void coarse(const Map *m, long n, const double *u, const double *v, double *x, double *y)
{
    for (long k = 0; k < n; k += B) coarse_(m, n - k < B ? (int)(n - k) : B, u + k, v + k, x + k, y + k);
}

/* ---------------------------------------------------------------------------------------------- what the photo shows at a place: straight lines between four pixels */
/* n places at X + fx, Y + fy -> out, times `much`.  A place outside the photo counts as the nearest one inside. */
static inline void look(const void *plane, int half_, long H, long W, int n, double X, double Y, const float *restrict fx, const float *restrict fy, float *restrict out)
{
    X = X < -1e6 ? -1e6 : X > 1e6 ? 1e6 : X, Y = Y < -1e6 ? -1e6 : Y > 1e6 ? 1e6 : Y;
    const int x0 = (int)floor(X), y0 = (int)floor(Y);
    const float dx = (float)(X - x0), dy = (float)(Y - y0);
    int k = 0;
#if defined(__AVX512F__)
    const __m512i wide = _mm512_set1_epi32((int)W), mx = _mm512_set1_epi32((int)W - 2), my = _mm512_set1_epi32((int)H - 2), no = _mm512_setzero_si512();
    const __m512 one = _mm512_set1_ps(1), zero = _mm512_setzero_ps(), left = _mm512_set1_ps((float)-x0), right = _mm512_set1_ps((float)(W - 1 - x0)), up = _mm512_set1_ps((float)-y0), low = _mm512_set1_ps((float)(H - 1 - y0));
    (void)zero;
    for (; k < n; k += 16) {
        const __mmask16 some = n - k >= 16 ? 0xffff : (__mmask16)((1u << (n - k)) - 1);
        const __m512 x = _mm512_min_ps(_mm512_max_ps(_mm512_add_ps(_mm512_maskz_loadu_ps(some, fx + k), _mm512_set1_ps(dx)), left), right);
        const __m512 y = _mm512_min_ps(_mm512_max_ps(_mm512_add_ps(_mm512_maskz_loadu_ps(some, fy + k), _mm512_set1_ps(dy)), up), low);
        __m512i ix = _mm512_add_epi32(_mm512_cvt_roundps_epi32(x, _MM_FROUND_TO_NEG_INF | _MM_FROUND_NO_EXC), _mm512_set1_epi32(x0));
        __m512i iy = _mm512_add_epi32(_mm512_cvt_roundps_epi32(y, _MM_FROUND_TO_NEG_INF | _MM_FROUND_NO_EXC), _mm512_set1_epi32(y0));
        ix = _mm512_max_epi32(_mm512_min_epi32(ix, mx), no), iy = _mm512_max_epi32(_mm512_min_epi32(iy, my), no);
        const __m512 f = _mm512_sub_ps(x, _mm512_cvtepi32_ps(_mm512_sub_epi32(ix, _mm512_set1_epi32(x0)))), g = _mm512_sub_ps(y, _mm512_cvtepi32_ps(_mm512_sub_epi32(iy, _mm512_set1_epi32(y0))));
        const __m512i at = _mm512_add_epi32(_mm512_mullo_epi32(iy, wide), ix);
        __m512 a, b, c, d;
        if (half_) {                                                            /* two neighbours in one number of 32 bits */
            const __m512i p = _mm512_mask_i32gather_epi32(no, some, at, plane, 2), q = _mm512_mask_i32gather_epi32(no, some, _mm512_add_epi32(at, wide), plane, 2);
            a = _mm512_cvtph_ps(_mm512_cvtepi32_epi16(p)), b = _mm512_cvtph_ps(_mm512_cvtepi32_epi16(_mm512_srli_epi32(p, 16)));
            c = _mm512_cvtph_ps(_mm512_cvtepi32_epi16(q)), d = _mm512_cvtph_ps(_mm512_cvtepi32_epi16(_mm512_srli_epi32(q, 16)));
        }
        else {
            const float *P = plane;
            a = _mm512_mask_i32gather_ps(zero, some, at, P, 4), b = _mm512_mask_i32gather_ps(zero, some, at, P + 1, 4);
            c = _mm512_mask_i32gather_ps(zero, some, at, P + W, 4), d = _mm512_mask_i32gather_ps(zero, some, at, P + W + 1, 4);
        }
        const __m512 e = _mm512_sub_ps(one, f), t = _mm512_fmadd_ps(b, f, _mm512_mul_ps(a, e)), s = _mm512_fmadd_ps(d, f, _mm512_mul_ps(c, e));
        _mm512_mask_storeu_ps(out + k, some, _mm512_fmadd_ps(_mm512_sub_ps(s, t), g, t));
    }
#endif
    for (; k < n; k++) {
        const float x = fminf(fmaxf(fx[k] + dx, (float)-x0), (float)(W - 1 - x0)), y = fminf(fmaxf(fy[k] + dy, (float)-y0), (float)(H - 1 - y0));
        int ix = (int)floorf(x) + x0, iy = (int)floorf(y) + y0;
        ix = ix > W - 2 ? (int)W - 2 : ix < 0 ? 0 : ix, iy = iy > H - 2 ? (int)H - 2 : iy < 0 ? 0 : iy;
        const float f = x - (float)(ix - x0), g = y - (float)(iy - y0);
        const long at = (long)iy * W + ix;
        float a, b, c, d;
        if (half_) { const half *P = (const half *)plane + at; a = P[0], b = P[1], c = P[W], d = P[W + 1]; }
        else { const float *P = (const float *)plane + at; a = P[0], b = P[1], c = P[W], d = P[W + 1]; }
        const float t = a + (b - a) * f, s = c + (d - c) * f;
        out[k] = t + (s - t) * g;
    }
}

/* ndi.map_coordinates(order=1, mode='nearest') for one plane */
void spots(const void *plane, int half_, long H, long W, long n, const double *x, const double *y, float *out)
{
    const float no = 0;
    for (long k = 0; k < n; k++) look(plane, half_, H, W, 1, x[k], y[k], &no, &no, out + k);
}

typedef struct { const void *const *planes; int half_, K, looks; long H, W; const Map *m; const double *u, *v; const float *dx, *dy; float slope, *out, *out2; } Around;
static void around_(void *w_, long from, long to)
{
    const Around *w = w_;
    const int K = w->K, KK = K * K;
    float fx[256], fy[256], one[256], two[256];
    for (long s = from; s < to; s += B) {
        const int n = to - s < B ? (int)(to - s) : B;
        double u[B], v[B], x[3][B], y[3][B];
        for (int p = 0; p < 3; p++) {
            for (int q = 0; q < 3; q++) {
                for (int k = 0; k < n; k++) u[k] = w->u[s + k] + (q == 1) * .5, v[k] = w->v[s + k] + (q == 2) * .5;
                where_(w->m, p, n, u, v, x[q], y[q]);
            }
            for (int k = 0; k < n; k++) {
                const float ax = (float)(2 * (x[1][k] - x[0][k])), ay = (float)(2 * (y[1][k] - y[0][k])), bx = (float)(2 * (x[2][k] - x[0][k])), by = (float)(2 * (y[2][k] - y[0][k]));
                float *o = w->out + ((s + k) * 3 + p) * KK;
                for (int j = 0; j < KK; j++) fx[j] = ax * w->dx[j] + bx * w->dy[j], fy[j] = ay * w->dx[j] + by * w->dy[j];
                if (w->looks == 1) { look(w->planes[p], w->half_, w->H, w->W, KK, x[0][k], y[0][k], fx, fy, o); continue; }
                const float e = w->slope, much = 1 / (2 * e);
                look(w->planes[p], w->half_, w->H, w->W, KK, x[0][k] + e * ax, y[0][k] + e * ay, fx, fy, one);
                look(w->planes[p], w->half_, w->H, w->W, KK, x[0][k] - e * ax, y[0][k] - e * ay, fx, fy, two);
                for (int j = 0; j < KK; j++) o[j] = (one[j] - two[j]) * much;
                o = w->out2 + ((s + k) * 3 + p) * KK;
                look(w->planes[p], w->half_, w->H, w->W, KK, x[0][k] + e * bx, y[0][k] + e * by, fx, fy, one);
                look(w->planes[p], w->half_, w->H, w->W, KK, x[0][k] - e * bx, y[0][k] - e * by, fx, fy, two);
                for (int j = 0; j < KK; j++) o[j] = (one[j] - two[j]) * much;
            }
        }
    }
}

/* around() of ../final/read.py: the photo on K x K places round n cells, (n, 3, K K); with a slope how that changes across (out) and down (out2) */
void around(const void *const *planes, int half_, long H, long W, const Map *m, long n, const double *u, const double *v, int K, const float *dx, const float *dy,
            float slope, float *out, float *out2)
{
    Around w = { planes, half_, K, out2 ? 4 : 1, H, W, m, u, v, dx, dy, slope, out, out2 };
    share(around_, &w, n, 512);
}

/* the photo at n cells for the three colours, moved by every step of a square of o x o: see() in ../reader/places.py.  out (o, o, n, 3).  Where a step from a cell leads is
   taken from how the map changes at the cell, one half to each side, which over four cells is right to a few hundredths of a cell; the search asks for a quarter of a step. */
typedef struct { const void *const *planes; int half_, o; long H, W, n; const Map *m; const double *u, *v, *step; float *out; } See;
static void see_(void *w_, long from, long to)
{
    const See *w = w_;
    const int o = w->o, all = o * o;
    float fx[1024], fy[1024], got[1024];
    const double far = w->step[o - 1];
    for (long s = from; s < to; s += B) {
        const int n = to - s < B ? (int)(to - s) : B;
        double u[B], v[B], x[5][B], y[5][B];
        for (int p = 0; p < 3; p++) {
            for (int q = 0; q < 5; q++) {
                for (int k = 0; k < n; k++) u[k] = w->u[s + k] + (q == 1 ? far : q == 2 ? -far : 0), v[k] = w->v[s + k] + (q == 3 ? far : q == 4 ? -far : 0);
                where_(w->m, p, n, u, v, x[q], y[q]);
            }
            for (int k = 0; k < n; k++) {
                const double a = 1 / (2 * far), b = 1 / (2 * far * far);
                const float ax = (float)((x[1][k] - x[2][k]) * a), ay = (float)((y[1][k] - y[2][k]) * a), bx = (float)((x[3][k] - x[4][k]) * a), by = (float)((y[3][k] - y[4][k]) * a);
                const float cx = (float)((x[1][k] + x[2][k] - 2 * x[0][k]) * b), cy = (float)((y[1][k] + y[2][k] - 2 * y[0][k]) * b), dx = (float)((x[3][k] + x[4][k] - 2 * x[0][k]) * b), dy = (float)((y[3][k] + y[4][k] - 2 * y[0][k]) * b);
                for (int i = 0; i < o; i++) for (int j = 0; j < o; j++) {
                    const float e = (float)w->step[j], d = (float)w->step[i];
                    fx[i * o + j] = e * (ax + e * cx) + d * (bx + d * dx), fy[i * o + j] = e * (ay + e * cy) + d * (by + d * dy);
                }
                look(w->planes[p], w->half_, w->H, w->W, all, x[0][k], y[0][k], fx, fy, got);
                for (int e = 0; e < all; e++) w->out[(e * w->n + s + k) * 3 + p] = got[e];
            }
        }
    }
}
void see(const void *const *planes, int half_, long H, long W, const Map *m, long n, const double *u, const double *v, int o, const double *step, float *out)
{
    See w = { planes, half_, o, H, W, n, m, u, v, step, out };
    share(see_, &w, n, 256);
}

/* ---------------------------------------------------------------------------------------------- the light of the whole photo */
/* from: the numbers in the file, 3 to a pixel, `step` numbers to a row; kind 0: one byte each, and table (3, 256) says how much light each is; 1: 32-bit numbers, 2: 16-bit whole numbers,
   times `much`.  soft: r + 1 weights of a bell from the middle on, or r = 0: light is averaged over the neighbours, and past the rim it is its own mirror.
   Then it is divided by how bright the light is there: even (rows, W, 3) at rows i[y] and i[y] + 1, f[y] of the way between, or 0.
   to: three planes of 16-bit numbers. */
typedef struct { const void *from; int kind, r; long H, W, step; const float *table, *soft, *even, *f; const int *i; float much; half *to; } Light;
static void row_(const Light *w, long y, int p, float *restrict to)
{
    const long W = w->W;
    if (w->kind == 0) { const uint8_t *a = (const uint8_t *)w->from + y * w->step + p; const float *t = w->table + p * 256; for (long x = 0; x < W; x++) to[x] = t[a[x * 3]]; }
    else if (w->kind == 1) { const float *a = (const float *)w->from + y * w->step + p; for (long x = 0; x < W; x++) to[x] = a[x * 3] * w->much; }
    else { const uint16_t *a = (const uint16_t *)w->from + y * w->step + p; for (long x = 0; x < W; x++) to[x] = (float)a[x * 3] * w->much; }
}
static long mirror(long k, long n) { while (k < 0 || k >= n) k = k < 0 ? -k - 1 : 2 * n - 1 - k; return k; }
static void light_(void *w_, long from, long to)
{
    const Light *w = w_;
    const long W = w->W, r = w->r, rows = to - from + 2 * r;
    float *one = malloc(sizeof(float) * (W + 2 * r + 16)), *all = malloc(sizeof(float) * rows * W), *line = malloc(sizeof(float) * W);
    for (int p = 0; p < 3; p++) {
        for (long k = 0; k < rows; k++) {
            float *a = one + r, *restrict b = all + k * W;
            row_(w, mirror(from - r + k, w->H), p, r ? a : b);
            if (!r) continue;
            for (long e = 1; e <= r; e++) a[-e] = a[mirror(-e, W)], a[W - 1 + e] = a[mirror(W - 1 + e, W)];
            for (long x = 0; x < W; x++) b[x] = w->soft[0] * a[x];
            for (long e = 1; e <= r; e++) for (long x = 0; x < W; x++) b[x] += w->soft[e] * (a[x - e] + a[x + e]);
        }
        for (long y = from; y < to; y++) {
            const float *a = all + (y - from + r) * W;
            half *o = w->to + (p * w->H + y) * W;
            if (r) {
                for (long x = 0; x < W; x++) line[x] = w->soft[0] * a[x];
                for (long e = 1; e <= r; e++) for (long x = 0; x < W; x++) line[x] += w->soft[e] * (a[x - e * W] + a[x + e * W]);
                a = line;
            }
            if (w->even) {
                const float f = w->f[y], *g = w->even + w->i[y] * W * 3 + p, *h = g + W * 3;
                for (long x = 0; x < W; x++) line[x] = a[x] / (g[x * 3] * (1 - f) + h[x * 3] * f);
                a = line;
            }
            halves(a, o, W);
        }
    }
    free(one), free(all), free(line);
}
void light(const void *from, int kind, long H, long W, long step, const float *table, float much, int r, const float *soft, const float *even, const int *i, const float *f, half *to)
{
    Light w = { from, kind, r, H, W, step, table, soft, even, f, i, much, to };
    share(light_, &w, H, 48);
}

/* the same planes divided by the light, once it is known */
typedef struct { half *a; long H, W; const float *even, *f; const int *i; } Even;
static void even_(void *w_, long from, long to)
{
    const Even *w = w_;
    float *line = malloc(sizeof(float) * w->W);
    for (int p = 0; p < 3; p++) for (long y = from; y < to; y++) {
        half *o = w->a + (p * w->H + y) * w->W;
        const float f = w->f[y], *g = w->even + w->i[y] * w->W * 3 + p, *h = g + w->W * 3;
        wholes(o, line, w->W);
        for (long x = 0; x < w->W; x++) line[x] /= g[x * 3] * (1 - f) + h[x * 3] * f;
        halves(line, o, w->W);
    }
    free(line);
}
void evened(half *a, long H, long W, const float *even, const int *i, const float *f)
{
    Even w = { a, H, W, even, f, i };
    share(even_, &w, H, 64);
}

/* the mean light of the three colours, for finding the code: brightness() in ../reader/read.py */
typedef struct { Light l; float *to; } Bright;
static void bright_(void *w_, long from, long to)
{
    const Bright *w = w_;
    float *a = malloc(sizeof(float) * w->l.W);
    for (long y = from; y < to; y++) {
        float *o = w->to + y * w->l.W;
        for (int p = 0; p < 3; p++) {
            row_(&w->l, y, p, a);
            if (p == 0) for (long x = 0; x < w->l.W; x++) o[x] = a[x] * (1 / 3.f);
            else for (long x = 0; x < w->l.W; x++) o[x] += a[x] * (1 / 3.f);
        }
    }
    free(a);
}
void brightness(const void *from, int kind, long H, long W, long step, const float *table, float much, float *to)
{
    Bright w = { { from, kind, 0, H, W, step, table, 0, 0, 0, 0, much, 0 }, to };
    share(bright_, &w, H, 64);
}

/* one plane of 32-bit numbers averaged with a bell, its own mirror past the rim: ndi.gaussian_filter */
typedef struct { const float *a, *soft; int r; long H, W; float *to; } Soft;
static void soft_(void *w_, long from, long to)
{
    const Soft *w = w_;
    const long W = w->W, r = w->r;
    float *one = malloc(sizeof(float) * (W + 2 * r + 16)), *a = one + r;
    for (long y = from; y < to; y++) {
        float *restrict o = w->to + y * W;
        for (long x = 0; x < W; x++) a[x] = w->soft[0] * w->a[y * W + x];
        for (long e = 1; e <= r; e++) {
            const float *b = w->a + mirror(y - e, w->H) * W, *c = w->a + mirror(y + e, w->H) * W;
            for (long x = 0; x < W; x++) a[x] += w->soft[e] * (b[x] + c[x]);
        }
        for (long e = 1; e <= r; e++) a[-e] = a[mirror(-e, W)], a[W - 1 + e] = a[mirror(W - 1 + e, W)];
        for (long x = 0; x < W; x++) o[x] = w->soft[0] * a[x];
        for (long e = 1; e <= r; e++) for (long x = 0; x < W; x++) o[x] += w->soft[e] * (a[x - e] + a[x + e]);
    }
    free(one);
}
void soften(const float *a, long H, long W, int r, const float *soft, float *to)
{
    Soft w = { a, soft, r, H, W, to };
    share(soft_, &w, H, 64);
}

/* ---------------------------------------------------------------------------------------------- the photo as single pixels */
/* Places in the photo -> places on the picture, known at every 8th pixel as the numbers of a smooth surface (cubic splines), for one row.  a (rows, gw) */
static void row_of(const double *a, long gw, long y, long W, double *restrict to, double *restrict line)
{
    double w[4], t[8][4];
    int f;
    bspline((double)(y % 8) / 8, &f, w);
    const double *r = a + (y / 8 + 12) * gw;                                    /* the grid starts 8 pixels before the first row, and has 12 lines of rim; the first of the four lies one before */
    for (long k = 0; k < gw; k++) line[k] = w[0] * r[k] + w[1] * r[k + gw] + w[2] * r[k + 2 * gw] + w[3] * r[k + 3 * gw];
    for (int x = 0; x < 8; x++) bspline(x / 8., &f, t[x]);
    for (long x = 0; x < W; x += 8) {
        const double *c = line + x / 8 + 12;
        double o[8];
        for (int k = 0; k < 8; k++) o[k] = c[0] * t[k][0] + c[1] * t[k][1] + c[2] * t[k][2] + c[3] * t[k][3];
        for (int k = 0; k < 8 && x + k < W; k++) to[x + k] = o[k];
    }
}

/* One class of pixels of Shot in ../final/pixels.py, those of one cell one after another.
   gu, gv: where on the picture; H, W: rows and columns of the part of the photo that holds it; its numbers as in light().
   fold > 1: so many pixels each way are averaged and count as one.  Otherwise colour (rows, cstep) = p says which are taken, or, with no colour, every second one from p / 2 down and p % 2 across.
   site: a raw photo's own numbers (rows, sstep), one to a pixel, or 0.
   With home = 0 it only counts how many there are in each cell (wide wide), otherwise `next` says where the next pixel of each cell goes. */
void pixels_of(const double *gu, const double *gv, long gw, long H, long W, int fold, int p, const uint8_t *colour, long cstep, const float *site, long sstep,
               const void *from, int kind, long step, const float *table, float much, const float *even, const int *i, const float *f, int wide, int edge, long *next, int *home, float *u, float *v, float *Y)
{
    const Light w = { from, kind, 0, H, W, step, table, 0, even, f, i, much, 0 };
    const long n = W / fold, C = site ? 1 : 3;
    double *U = malloc(sizeof(double) * W), *V = malloc(sizeof(double) * W), *line = malloc(sizeof(double) * gw), *su = calloc(n, sizeof(double)), *sv = calloc(n, sizeof(double));
    float *l = malloc(sizeof(float) * W * 3), *sl = calloc(n * 3, sizeof(float));
    for (long y = 0; y < H / fold * fold; y++) {
        const long first = fold > 1 ? 0 : !colour ? p % 2 : 0, by = fold > 1 || colour ? 1 : 2;
        if (fold < 2 && !colour && y % 2 != p / 2) continue;
        row_of(gu, gw, y, W, U, line), row_of(gv, gw, y, W, V, line);
        if (home && C == 3) for (int q = 0; q < 3; q++) {
            float *a = l + q * W;
            row_(&w, y, q, a);
            if (even) {
                const float t = f[y], *g = even + i[y] * W * 3 + q, *h = g + W * 3;
                for (long x = 0; x < W; x++) a[x] /= g[x * 3] * (1 - t) + h[x * 3] * t;
            }
        }
        if (fold > 1) {
            if (y % fold == 0) memset(su, 0, sizeof(double) * n), memset(sv, 0, sizeof(double) * n), memset(sl, 0, sizeof(float) * n * 3);
            for (long x = 0; x < n; x++) for (int k = 0; k < fold; k++) su[x] += U[x * fold + k], sv[x] += V[x * fold + k];
            if (home) for (int q = 0; q < 3; q++) for (long x = 0; x < n; x++) for (int k = 0; k < fold; k++) sl[q * n + x] += l[q * W + x * fold + k];
            if (y % fold < fold - 1) continue;
            for (long x = 0; x < n; x++) su[x] /= fold * fold, sv[x] /= fold * fold;
            if (home) for (long x = 0; x < n * 3; x++) sl[x] /= (float)(fold * fold);
        }
        const double *a = fold > 1 ? su : U, *b = fold > 1 ? sv : V;
        const float *s = fold > 1 ? sl : l;
        for (long x = first; x < n; x += by) {
            if (colour && colour[y * cstep + x] != p) continue;
            if (!(a[x] > -1 && b[x] > -1 && a[x] < SIDE + 1 && b[x] < SIDE + 1)) continue;
            const int h = ((int)floor(b[x]) + edge) * wide + (int)floor(a[x]) + edge;
            const long to = next[h]++;
            if (!home) continue;
            home[to] = h, u[to] = (float)a[x], v[to] = (float)b[x];
            if (C == 1) Y[to] = even ? site[y * sstep + x] / (even[(i[y] * W + x) * 3 + p] * (1 - f[y]) + even[((i[y] + 1) * W + x) * 3 + p] * f[y]) : site[y * sstep + x];
            else for (int q = 0; q < 3; q++) Y[to * 3 + q] = s[q * n + x];
        }
    }
    free(U), free(V), free(line), free(su), free(sv), free(l), free(sl);
}

/* the numbers in the file, one byte each, 3 to a pixel, as 0 to 1 at places between them: ndi.map_coordinates(order=1) of one colour; 0 outside */
void spots8(const uint8_t *a, long H, long W, long step, long n, const double *x, const double *y, double *out)
{
    for (long k = 0; k < n; k++) {
        if (!(x[k] >= 0 && y[k] >= 0 && x[k] <= W - 1 && y[k] <= H - 1)) { out[k] = 0; continue; }
        long i = (long)y[k], j = (long)x[k];
        i = i > H - 2 ? H - 2 : i, j = j > W - 2 ? W - 2 : j;
        const uint8_t *p = a + i * step + j * 3;
        const double f = x[k] - j, g = y[k] - i;
        out[k] = ((p[0] * (1 - f) + p[3] * f) * (1 - g) + (p[step] * (1 - f) + p[step + 3] * f) * g) / 255;
    }
}
