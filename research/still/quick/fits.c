/* The slow sums of the steps that find the places of the cells and guess their levels from the photo round them.  quick.py says whose place each function takes. */
#include <math.h>
#include <pthread.h>
#include <stdlib.h>
#include <string.h>
#define SIDE 375
#define NET 15
typedef void (*Work)(void *what, long from, long to);
void share(Work f, void *what, long n, long piece);
typedef void (*Syrk)(char *, char *, int *, int *, float *, float *, int *, float *, float *, int *);
typedef void (*Gemm)(char *, char *, int *, int *, int *, float *, float *, int *, float *, int *, float *, float *, int *);
static Syrk syrk;
static Gemm gemm;
static pthread_mutex_t lock = PTHREAD_MUTEX_INITIALIZER;
void blas(Syrk a, Gemm b) { syrk = a, gemm = b; }

/* the products a^i b^j, i first, j up to order - i: terms() of ../final/frame.py */
void terms(long n, const double *restrict a, const double *restrict b, int order, double *restrict out)
{
    const int all = (order + 1) * (order + 2) / 2;
    for (long k = 0; k < n; k++, out += all) {
        double p = 1;
        for (int i = 0, t = 0; i <= order; i++, p *= a[k]) {
            double q = p;
            for (int j = 0; j <= order - i; j++, q *= b[k]) out[t++] = q;
        }
    }
}

/* ---------------------------------------------------------------------------------------------- a straight-line fit */
typedef struct { const float *X, *T, *w, *mx, *mt; long m, t; double *G, *F; } Fit;
#define ROWS 256
static void gram_(void *f_, long from, long to)
{
    const Fit *f = f_;
    int m = (int)f->m, t = (int)f->t;
    float *A = aligned_alloc(64, sizeof(float) * (ROWS * (size_t)(m + t) + 64) / 64 * 64 + 64), *D = A + ROWS * (size_t)m;
    float *G = calloc((size_t)m * m, sizeof(float)), *F = calloc((size_t)m * t, sizeof(float)), one = 1;
    for (long s = from; s < to; s += ROWS) {
        int n = to - s < ROWS ? (int)(to - s) : ROWS;
        for (int i = 0; i < n; i++) {
            const float r = f->w ? sqrtf(f->w[s + i]) : 1, *x = f->X + (s + i) * m, *y = f->T + (s + i) * t;
            float *a = A + (size_t)i * m, *d = D + (size_t)i * t;
            for (int j = 0; j < m; j++) a[j] = (x[j] - f->mx[j]) * r;
            for (int j = 0; j < t; j++) d[j] = (y[j] - f->mt[j]) * r;
        }
        syrk("L", "N", &m, &n, &one, A, &m, &one, G, &m);                       /* the lower half as this library counts, the upper half as C does */
        if (t) gemm("N", "T", &t, &m, &n, &one, D, &t, A, &m, &one, F, &t);
    }
    pthread_mutex_lock(&lock);
    for (int i = 0; i < m; i++) for (int j = i; j < m; j++) f->G[(size_t)i * m + j] += G[(size_t)i * m + j];
    for (long i = 0; i < (long)m * t; i++) f->F[i] += F[i];
    pthread_mutex_unlock(&lock);
    free(A), free(G), free(F);
}

typedef struct { const float *X, *w; long m; double *sum; double all; } Mean;
static void mean_(void *f_, long from, long to)
{
    Mean *f = f_;
    const long m = f->m;
    double *sum = calloc(m, sizeof(double)), all = 0;
    float *part = malloc(sizeof(float) * m);
    for (long s = from; s < to; s += 1024) {
        const long e = to - s < 1024 ? to : s + 1024;
        memset(part, 0, sizeof(float) * m);
        for (long i = s; i < e; i++) {
            const float w = f->w ? f->w[i] : 1, *x = f->X + i * m;
            for (long j = 0; j < m; j++) part[j] += w * x[j];
            all += w;
        }
        for (long j = 0; j < m; j++) sum[j] += part[j];
    }
    pthread_mutex_lock(&lock);
    for (long j = 0; j < m; j++) f->sum[j] += sum[j];
    f->all += all;
    pthread_mutex_unlock(&lock);
    free(sum), free(part);
}

/* n lines of m numbers X and t numbers T, each with its weight w (or all alike): the means, and the sums of the products of what is off them.
   The sums of solve() in ../final/read.py and ../reader/lean.py.  G: both halves are filled. */
void gram(long n, long m, long t, const float *X, const float *T, const float *w, double *mx, double *mt, double *G, double *F)
{
    memset(mx, 0, sizeof(double) * m), memset(mt, 0, sizeof(double) * t), memset(G, 0, sizeof(double) * m * m), memset(F, 0, sizeof(double) * m * t);
    Mean a = { X, w, m, mx, 0 }, b = { T, w, t, mt, 0 };
    share(mean_, &a, n, 16384);
    if (t) share(mean_, &b, n, 16384);
    float *fx = malloc(sizeof(float) * (m + t)), *ft = fx + m;
    for (long j = 0; j < m; j++) mx[j] /= a.all, fx[j] = (float)mx[j];
    for (long j = 0; j < t; j++) mt[j] /= b.all, ft[j] = (float)mt[j];
    Fit f = { X, T, w, fx, ft, m, t, G, F };
    share(gram_, &f, n, 16384);
    for (long i = 0; i < m; i++) for (long j = 0; j < i; j++) G[i * m + j] = G[j * m + i];
    free(fx);
}

typedef struct { const float *X, *W, *mx; long m, t; const double *mt; double *out; } Use;
static void use_(void *f_, long from, long to)
{
    const Use *f = f_;
    int m = (int)f->m, t = (int)f->t;
    float at0[64] = { 0 }, one = 1, none = 0, *Y = malloc(sizeof(float) * ROWS * t);
    for (int j = 0; j < m; j++) for (int c = 0; c < t; c++) at0[c] += f->mx[j] * f->W[j * t + c];
    for (long s = from; s < to; s += ROWS) {
        int n = to - s < ROWS ? (int)(to - s) : ROWS;
        gemm("N", "N", &t, &n, &m, &one, (float *)f->W, &t, (float *)f->X + s * m, &m, &none, Y, &t);
        for (int i = 0; i < n; i++) for (int c = 0; c < t; c++) f->out[(s + i) * t + c] = (double)(Y[i * t + c] - at0[c]) + f->mt[c];
    }
    free(Y);
}

/* use() of the same files: (X - mx) W + mt */
void use(long n, long m, long t, const float *X, const float *W, const float *mx, const double *mt, double *out)
{
    Use f = { X, W, mx, m, t, mt, out };
    share(use_, &f, n, 16384);
}

/* ---------------------------------------------------------------------------------------------- moving the places by what is left over */
/* how each of the three levels answers to a small move of each colour of the photo: s (n, level, colour, across or down), from how the photo changes there (n, 3, k) */
void tilts(long n, long k, const float *gu, const float *gv, const float *W, float *s)
{
    for (long i = 0; i < n; i++, s += 18) for (int p = 0; p < 3; p++) {
        const float *a = gu + (i * 3 + p) * k, *b = gv + (i * 3 + p) * k, *w = W + p * k * 3;     /* W here: (colour, 3 levels, k) */
        for (int c = 0; c < 3; c++) {
            float x = 0, y = 0;
            for (long j = 0; j < k; j++) x += a[j] * w[c * k + j], y += b[j] * w[c * k + j];
            s[(c * 3 + p) * 2] = x, s[(c * 3 + p) * 2 + 1] = y;
        }
    }
}

/* The sums for one smooth surface for each colour and way: 6 x t unknowns.  P (n, t): the terms; s as above; res (n, 3): what is left over; w (n, 3): how much each counts.
   AA (6 t, 6 t), Ab (6 t).  The sums of settle() in ../final/read.py and of surface() in ../reader/places.py. */
void smooth(long n, long t, const double *P, const float *s, const double *res, const double *w, double *AA, double *Ab)
{
    memset(AA, 0, sizeof(double) * 36 * t * t), memset(Ab, 0, sizeof(double) * 6 * t);
    int T = (int)t, rows = ROWS;
    float *H = calloc(21 * t * t, sizeof(float)), *F = malloc(sizeof(float) * ROWS * t), *A = malloc(sizeof(float) * ROWS * t), one = 1;
    for (long from = 0; from < n; from += ROWS) {
        rows = n - from < ROWS ? (int)(n - from) : ROWS;
        float much[21][ROWS];
        for (int i = 0; i < rows; i++) {
            const float *q = s + (from + i) * 18;
            float m[21] = { 0 };
            for (int c = 0; c < 3; c++) {
                const double r = w[(from + i) * 3 + c];
                const double left = r * res[(from + i) * 3 + c];
                for (int a = 0, k = 0; a < 6; a++) {
                    for (int b = a; b < 6; b++, k++) m[k] += (float)r * q[c * 6 + a] * q[c * 6 + b];
                    const double f = left * q[c * 6 + a];
                    for (long e = 0; e < t; e++) Ab[a * t + e] += f * P[(from + i) * t + e];
                }
            }
            for (int k = 0; k < 21; k++) much[k][i] = m[k];
            for (long e = 0; e < t; e++) F[i * t + e] = (float)P[(from + i) * t + e];
        }
        for (int k = 0; k < 21; k++) {
            for (int i = 0; i < rows; i++) for (long e = 0; e < t; e++) A[i * t + e] = much[k][i] * F[i * t + e];
            gemm("N", "T", &T, &T, &rows, &one, F, &T, A, &T, &one, H + k * t * t, &T);
        }
    }
    for (int a = 0, k = 0; a < 6; a++) for (int b = a; b < 6; b++, k++) for (long e = 0; e < t; e++) for (long f = 0; f < t; f++) {
        const double x = H[k * t * t + e * t + f];
        AA[(a * t + e) * 6 * t + b * t + f] = x, AA[(b * t + f) * 6 * t + a * t + e] = x;
    }
    free(H), free(F), free(A);
}

static void hat(double at, int *first, double w[4])                                 /* hat() of ../reader/places.py, only the four that are not 0 */
{
    at = at < -.02 ? -.02 : at > 1.02 ? 1.02 : at;
    at = 1 + at * (NET - 3);
    *first = (int)floor(at) - 1;
    for (int k = 0; k < 4; k++) {
        const double t = fabs(at - (*first + k));
        w[k] = *first + k < 0 || *first + k >= NET ? 0 : t < 1 ? 2 / 3. - t * t + t * t * t / 2 : t < 2 ? (2 - t) * (2 - t) * (2 - t) / 6 : 0;
    }
}

/* The sums for a net that all three colours share: sums() of ../reader/places.py.  s (n, level, 2): how each level answers to a move of all colours; w (3): 1 / how much is left over.
   AA (2 NET NET, twice), Ab.  Of the NET NET points only 16 touch a cell. */
void net_sums(long n, const double *u, const double *v, const float *s, const double *res, const double *w, double *AA, double *Ab)
{
    enum { M = NET * NET };
    memset(AA, 0, sizeof(double) * 4 * M * M), memset(Ab, 0, sizeof(double) * 2 * M);
    for (long i = 0; i < n; i++) {
        double a[4], b[4], q[3] = { 0 }, f[2] = { 0 }, much[16];
        int across, down, at[16];
        for (int c = 0; c < 3; c++) {
            const double x = s[(i * 3 + c) * 2], y = s[(i * 3 + c) * 2 + 1], r = res[i * 3 + c] * w[c];
            q[0] += w[c] * x * x, q[1] += w[c] * x * y, q[2] += w[c] * y * y, f[0] += r * x, f[1] += r * y;
        }
        hat(u[i] / SIDE, &across, a), hat(v[i] / SIDE, &down, b);
        for (int k = 0; k < 16; k++) {
            much[k] = b[k / 4] * a[k % 4];
            at[k] = much[k] ? (down + k / 4) * NET + across + k % 4 : 0;
        }
        for (int k = 0; k < 16; k++) if (much[k]) {
            Ab[at[k]] += f[0] * much[k], Ab[M + at[k]] += f[1] * much[k];
            for (int l = 0; l < 16; l++) if (much[l]) {
                const double z = much[k] * much[l];
                double *to = AA + (size_t)at[k] * 2 * M + at[l], *low = AA + (size_t)(M + at[k]) * 2 * M + at[l];
                to[0] += q[0] * z, to[M] += q[1] * z, low[0] += q[1] * z, low[M] += q[2] * z;
            }
        }
    }
}

/* One patch after another of search() in ../reader/places.py: how well the known cells fit the photo when it is looked at a little further down or across.
   seen (o, o, n, 3): the photo there; q (n, 3) the levels; u, v; middles (patches, 2: across, down); reach: how far a patch goes; who (n): does this cell take part.
   fit (patches, o, o), and `few` (patches): the sum of the squares of the weights */
typedef struct { long n; int o; const float *seen, *t; const double *u, *v, *mid; const unsigned char *who; double reach; float *fit; double *few; } Patches;
static void patches_(void *w_, long from, long to)
{
    const Patches *s = w_;
    const long n = s->n;
    const int o = s->o;
    int *k = malloc(sizeof(int) * n);
    float *w = malloc(sizeof(float) * n), *q = malloc(sizeof(float) * 3 * n);
    for (long p = from; p < to; p++) {
        long many = 0;
        double all = 0, few = 0, mean[3] = { 0 }, size[3] = { 0 };
        for (long i = 0; i < n; i++) if (s->who[i]) {
            const double a = 1 - fabs(s->u[i] - s->mid[p * 2]) / s->reach, b = 1 - fabs(s->v[i] - s->mid[p * 2 + 1]) / s->reach;
            if (a > 0 && b > 0) w[many] = (float)(a * b), k[many++] = (int)i, all += a * b;
        }
        for (long i = 0; i < many; i++) { w[i] /= (float)all; few += (double)w[i] * w[i]; for (int c = 0; c < 3; c++) mean[c] += w[i] * s->t[k[i] * 3 + c]; }
        for (long i = 0; i < many; i++) for (int c = 0; c < 3; c++) q[i * 3 + c] = s->t[k[i] * 3 + c] - (float)mean[c], size[c] += w[i] * q[i * 3 + c] * q[i * 3 + c];
        s->few[p] = few;
        for (int e = 0; e < o * o; e++) {
            const float *x = s->seen + (size_t)e * n * 3;
            float a[3] = { 0 }, b[3] = { 0 }, d[3] = { 0 }, f = 0;
            for (long i = 0; i < many; i++) for (int c = 0; c < 3; c++) {
                const float z = x[k[i] * 3 + c], y = w[i] * z;
                a[c] += y, b[c] += y * z, d[c] += y * q[i * 3 + c];
            }
            for (int c = 0; c < 3; c++) f += d[c] / sqrtf((b[c] - a[c] * a[c]) * (float)size[c] + 1e-12f);      /* q has no mean, so the photo's need not be taken off */
            s->fit[p * o * o + e] = f / 3;
        }
    }
    free(k), free(w), free(q);
}
void patches(long many, long n, int o, const float *seen, const float *t, const double *u, const double *v, const unsigned char *who, const double *mid, double reach, float *fit, double *few)
{
    Patches s = { n, o, seen, t, u, v, mid, who, reach, fit, few };
    share(patches_, &s, many, 4);
}

/* ---------------------------------------------------------------------------------------------- the curve of the photo: bend() of ../final/read.py */
/* n cells: each photo number lies `fr` of the way from knot at[k] to the next of K; g is what the light is divided by; A (n, a): the levels round it.
   AD (a, K), DD (K, K), mean (K): the sums of the products of the levels with the light that each knot stands for, of those among themselves, and their means. */
void bent_sums(long n, int K, int a, const int *at, const float *fr, const float *g, const float *A, double *AD, double *DD, double *mean)
{
    float *S = calloc((size_t)a * K, sizeof(float));
    memset(AD, 0, sizeof(double) * a * K), memset(DD, 0, sizeof(double) * K * K), memset(mean, 0, sizeof(double) * K);
    for (long s = 0; s < n; s += 2048) {
        const long e = s + 2048 < n ? s + 2048 : n;
        memset(S, 0, sizeof(float) * a * K);
        for (long k = s; k < e; k++) {
            const float y = fr[k] / g[k], x = (1 - fr[k]) / g[k], *b = A + k * a;
            float *p = S + (size_t)at[k] * a, *q = p + a;
            for (int j = 0; j < a; j++) p[j] += x * b[j], q[j] += y * b[j];
            const int i = at[k];
            DD[i * K + i] += x * x, DD[i * K + i + 1] += x * y, DD[(i + 1) * K + i] += x * y, DD[(i + 1) * K + i + 1] += y * y, mean[i] += x, mean[i + 1] += y;
        }
        for (int i = 0; i < K; i++) for (int j = 0; j < a; j++) AD[j * K + i] += S[i * a + j];
    }
    for (int i = 0; i < K; i++) mean[i] /= n;
    free(S);
}
/* q (K): the light at each knot, c (a): what the levels make of it.  -> the sums for how the light changes over the picture, P (n, m): CC (m + a, m + a) but for its last part, and right (m + a).
   light and fit (n): what the photo and what the levels say */
void bent_fit(long n, int a, int m, const int *at, const float *fr, const float *g, const float *A, const float *P, const float *q, const float *c, float *light, float *fit, double *CC, double *right)
{
    const int all = m + a;
    float *S = calloc((size_t)m * all, sizeof(float)), *r = calloc(all, sizeof(float)), *x = calloc(all + 16, sizeof(float));
    memset(CC, 0, sizeof(double) * all * all), memset(right, 0, sizeof(double) * all);
    for (long s = 0; s < n; s += 2048) {
        const long e = s + 2048 < n ? s + 2048 : n;
        memset(S, 0, sizeof(float) * m * all), memset(r, 0, sizeof(float) * all);
        for (long k = s; k < e; k++) {
            const float *b = A + k * a, *p = P + k * m, y = ((1 - fr[k]) * q[at[k]] + fr[k] * q[at[k] + 1]) / g[k];
            float f = 0;
            for (int j = 0; j < a; j++) f += b[j] * c[j];
            light[k] = y, fit[k] = f;
            for (int i = 0; i < m; i++) x[i] = p[i] * f;
            for (int j = 0; j < a; j++) x[m + j] = b[j];
            for (int i = 0; i < m; i++) { const float z = x[i]; float *to = S + (size_t)i * all; for (int j = 0; j < all; j++) to[j] += z * x[j]; }
            const float left = y - f;
            for (int j = 0; j < all; j++) r[j] += left * x[j];
        }
        for (int i = 0; i < m; i++) for (int j = 0; j < all; j++) CC[i * all + j] += S[i * all + j];
        for (int j = 0; j < all; j++) right[j] += r[j];
    }
    for (int i = 0; i < m; i++) for (int j = m; j < all; j++) CC[j * all + i] = CC[i * all + j];
    free(S), free(r), free(x);
}

/* ---------------------------------------------------------------------------------------------- does the screen repeat: repeat() of ../final/glass.py */
/* each number left over (N, 3) times each of d numbers of its cell Z (N, all; the last ones first), summed along the rows and along the columns: out (2, 3, d, SIDE) */
void repeats(const float *left, const float *Z, int all, int d, double *out)
{
    memset(out, 0, sizeof(double) * 6 * d * SIDE);
    for (int i = 0; i < SIDE; i++) for (int j = 0; j < SIDE; j++) {
        const float *l = left + (i * SIDE + j) * 3, *z = Z + ((size_t)i * SIDE + j + 1) * all - 1;
        if (l[0] == 0 && l[1] == 0 && l[2] == 0) continue;
        for (int c = 0; c < 3; c++) for (int k = 0; k < d; k++) { const double x = l[c] * z[-k]; out[((size_t)c * d + k) * SIDE + j] += x, out[((size_t)(3 + c) * d + k) * SIDE + i] += x; }
    }
}

/* plain() of ../final/glass.py at n real pixels (row, col) and those up to `reach` round each: only the mean.  cells (395, 395, 6): what is blended, middle and spread for three colours.
   t: the curve from a blend back to light.  out (n, row of `wide` numbers) */
void plainly(long n, int reach, int wide, int L, const int *row, const int *col, const int *fd, const float *wd, const int *fa, const float *wa, const float *cells, const float *t, float *out)
{
    enum { C = SIDE + 20, TOP = 8192 };
    for (long i = 0; i < n; i++) {
        float *o = out + i * wide;
        for (int y = row[i] - reach; y <= row[i] + reach; y++) for (int x = col[i] - reach; x <= col[i] + reach; x++, o += 3) {
            float u[8] = { 0 }, v[8] = { 0 };
            for (int a = 0; a < L; a++) for (int b = 0; b < L; b++) {
                const float w = wd[y * L + a] * wa[x * L + b], w2 = w * w, *c = cells + ((size_t)(fd[y] + a) * C + fa[x] + b) * 6;
                for (int p = 0; p < 3; p++) u[p] += w * c[p], v[p] += w2 * c[3 + p];
            }
            for (int p = 0; p < 3; p++) {
                const float s = sqrtf(3 * fmaxf(v[p], 0));
                float f = 0;
                for (int k = -1; k < 2; k++) { const float z = (u[p] + k * s + .25f) * (TOP / 1.5f) + .5f; f += t[z < 0 ? 0 : z > TOP ? TOP : (int)z] * (k ? 1 / 6.f : 2 / 3.f); }
                o[p] = f;
            }
        }
    }
}
