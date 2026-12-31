/* The slow steps on single pixels, ../final/pixels.py and ../trust/judge.py.  quick.py says whose place each function takes.
   What the words mean is said there: cells lie on a picture `wide` cells to a row with a white border; a pixel sees the 5 x 5 cells round its own, or the V x V real pixels of a screen that
   blends the cells; a weight is a smooth bump over the distance, looked up in a table of STEPS steps; G and z are the sums over all pixels, as pixels.c has them. */
#include "sixteen.h"
#if defined(__AVX512F__) || defined(__F16C__)
#include <immintrin.h>
#endif
#define SIDE 375
#define EDGE 5
#define STEPS 5000
#define F 13                                            /* fine bumps each way */
#define K 6                                             /* coarse ones */
#define GW 123
#define MOSTV 15                                       /* real pixels of a screen that a pixel looks at, each way: more than quick.py lets through would not fit */
#define SEEN 688                                        /* MOSTV * MOSTV * 3 and some room */
#define FF (F * 3 * F)
static pthread_mutex_t lock = PTHREAD_MUTEX_INITIALIZER;
static float *room(size_t n) { float *a = large(n * sizeof(float)); memset(a, 0, n * sizeof(float)); return a; }

typedef struct {                                        /* one class of pixels of one photo, and what they look at */
    long n;                                             /* the pixels, those of one cell one after another */
    int C, V, across, flat;                             /* numbers to a pixel; what is looked at: V x V of them, `across` to a row; flat: the weights are the same everywhere */
    const int *home, *seat;                             /* the cell a pixel lies in, and the real pixel (the cell itself if there is no screen: 0) */
    const float *u, *v, *Y;                             /* where on the picture; what it shows (n, C) */
    double s, down, over;                               /* real pixels to a cell, and where the picture starts on them.  1, 0, 0 for cells */
    const float *T, *S;                                 /* the bumps by distance: fine (STEPS + 1, F) and coarse (STEPS + 1, K) */
    const int *fT;                                      /* the first of the four that are not 0 */
    const short *ku, *kv;                               /* how far off each is, if somebody else says so (n, V), or 0 */
    const float *W;                                     /* the weights learnt: (1 + 6 terms of place, C, F across, 3 F: down and colour, 48 wide) */
    const float *rest;                                  /* (1 + 6, C) */
} Class;

static inline void steps(double d, double s, int V, short *k)
{
    for (int r = 0; r < V; r++) {
        double x = rint(((d - (r - V / 2)) / s + 2.5) / 5 * STEPS);
        k[r] = (short)(x < 0 ? 0 : x > STEPS ? STEPS : x);
    }
}
static inline void far_off(const Class *c, long i, short *ku, short *kv)
{
    if (c->ku) { memcpy(ku, c->ku + i * c->V, sizeof(short) * c->V), memcpy(kv, c->kv + i * c->V, sizeof(short) * c->V); return; }
    if (!c->seat) {
        const float u = c->u[i], v = c->v[i];
        steps(u - floorf(u) - .5f, 1, c->V, ku), steps(v - floorf(v) - .5f, 1, c->V, kv);
        return;
    }
    const double x = c->u[i] * c->s + c->over, y = c->v[i] * c->s + c->down;
    steps(x - floor(x) - .5, c->s, c->V, ku), steps(y - floor(y) - .5, c->s, c->V, kv);
}
static void slow(const Class *c, long i, float P[7])    /* slow() of pixels.py, behind a 1 */
{
    const float a = (c->u[i] - SIDE / 2.f) / (SIDE / 2.f), b = (c->v[i] - SIDE / 2.f) / (SIDE / 2.f), r = a * a + b * b - .67f;
    P[0] = 1, P[1] = a, P[2] = b, P[3] = a * a, P[4] = a * b, P[5] = b * b, P[6] = r * r;
}
/* the weights for the place of one pixel: (C, F, 48) */
static void here(const Class *c, const float P[7], float *w)
{
    const long all = (long)c->C * F * 48 / 16;
    const v16 *from = (const v16 *)c->W;
    v16 *to = (v16 *)w;
    if (c->flat) { memcpy(w, c->W, sizeof(float) * all * 16); return; }
    for (long k = 0; k < all; k++) to[k] = from[k] + P[1] * from[all + k] + P[2] * from[2 * all + k] + P[3] * from[3 * all + k] + P[4] * from[4 * all + k] + P[5] * from[5 * all + k] + P[6] * from[6 * all + k];
}
typedef _Float16 half;
static inline v16 whole16(const half *a)
{
#if defined(__AVX512F__)
    return (v16)_mm512_cvtph_ps(_mm256_loadu_si256((const __m256i *)a));
#elif defined(__F16C__)
    v16 b;
    _mm256_storeu_ps((float *)&b, _mm256_cvtph_ps(_mm_loadu_si128((const __m128i *)a))), _mm256_storeu_ps((float *)&b + 8, _mm256_cvtph_ps(_mm_loadu_si128((const __m128i *)(a + 8))));
    return b;
#else
    v16 b;
    for (int k = 0; k < 16; k++) b[k] = a[k];
    return b;
#endif
}
/* What each of the V x V places puts into each number of the pixel: h (C, `apart` numbers for each: V, V, 3), and up to 1 number more is written.  First across for all of them and then down:
   a processor that has to read what it has just written, in other pieces than it was written in, waits. */
static inline void weigh(const Class *c, const float *w, const short *ku, const short *kv, float *h, int apart)
{
    const int V = c->V, C = c->C;
    v16 R[3 * 16][3];
    for (int j = 0; j < C; j++) for (int q = 0; q < V; q++) {
        const float *a = c->T + (long)ku[q] * F + c->fT[ku[q]];
        const v16 *x = (const v16 *)(w + j * F * 48 + c->fT[ku[q]] * 48), a0 = all16(a[0]), a1 = all16(a[1]), a2 = all16(a[2]), a3 = all16(a[3]);
        for (int k = 0; k < 3; k++) R[j * V + q][k] = a0 * x[k] + a1 * x[k + 3] + a2 * x[k + 6] + a3 * x[k + 9];
    }
    for (int r = 0; r < V; r++) {
        const float *b = c->T + (long)kv[r] * F + c->fT[kv[r]];
        const int at = c->fT[kv[r]] * 3;
        const v4 b0 = b[0] - (v4){ 0 }, b1 = b[1] - (v4){ 0 }, b2 = b[2] - (v4){ 0 }, b3 = b[3] - (v4){ 0 };
        for (int j = 0; j < C; j++) for (int q = 0; q < V; q++) {
            const float *y = (const float *)R[j * V + q] + at;
            *(v4 *)(h + j * apart + (r * V + q) * 3) = b0 * *(const v4 *)y + b1 * *(const v4 *)(y + 3) + b2 * *(const v4 *)(y + 6) + b3 * *(const v4 *)(y + 9);
        }
    }
}

/* The same for the 5 x 5 cells of a photo without a screen in between, quicker.  A row of five cells is one v16: 15 numbers and a 0.
   Which bumps the five see depends on where between the breaks of the bumps the pixel lies; there are few such places (`kinds`), so for each of them the weights of a block of cells are laid out
   once in the order in which they are added up: (C, kinds, F down, 4, 16). */
typedef struct { int kinds, first[16][5], id[STEPS / 5 + 1]; float (*a)[4][16]; } Five;
#ifndef BLOCK
#define BLOCK 4                                         /* the weights change slowly over the picture (their slow terms are smooth over all of it): worked out once for 4 x 4 cells, in their middle */
#endif
static Five *five(const Class *c)
{
    enum { ONE = STEPS / 5 };
    if (c->seat || c->ku || c->V != 5) return 0;
    Five *f = large(sizeof(Five) + 64 + sizeof(float) * (ONE + 1) * 64);
    f->a = (void *)(((size_t)(f + 1) + 63) / 64 * 64), f->kinds = 0;
    for (int t = 0; t <= ONE; t++) {
        int now[5], k = 0;
        for (int q = 0; q < 5; q++) {
            const int at = t + (4 - q) * ONE;
            now[q] = c->fT[at];
            for (int e = 0; e < 4; e++) for (int p = 0; p < 3; p++) f->a[t][e][q * 3 + p] = c->T[(long)at * F + now[q] + e];
        }
        for (int e = 0; e < 4; e++) f->a[t][e][15] = 0;
        while (k < f->kinds && memcmp(f->first[k], now, sizeof now)) k++;
        if (k == 16) { free(f); return 0; }
        if (k == f->kinds) memcpy(f->first[f->kinds++], now, sizeof now);
        f->id[t] = k;
    }
    return f;
}
#define LAID(f, C) ((size_t)(C) * (f)->kinds * F * 4 * 16)
static void lay_out(const Five *f, int C, const float *we, float *L)
{
    for (int j = 0; j < C; j++) for (int k = 0; k < f->kinds; k++) for (int d = 0; d < F; d++) for (int e = 0; e < 4; e++, L += 16) {
        for (int q = 0; q < 5; q++) { const float *w = we + ((long)(j * F + f->first[k][q] + e) * 16 + d) * 3; *(v4 *)(L + q * 3) = *(const v4 *)w; }
        L[15] = 0;
    }
}
static inline int step_in(float u) { const int t = (int)((u - floorf(u)) * (STEPS / 5) + .5f); return t; }
/* h (C, 5, 16) */
static inline __attribute__((always_inline)) void weigh5(const Class *c, const Five *f, const float *L, const int C, float u, float v, float *h)
{
    const int tu = step_in(u), tv = step_in(v), k = f->id[tu], *down = f->first[f->id[tv]];
    const v16 a0 = *(const v16 *)f->a[tu][0], a1 = *(const v16 *)f->a[tu][1], a2 = *(const v16 *)f->a[tu][2], a3 = *(const v16 *)f->a[tu][3];
    for (int j = 0; j < C; j++) {
        const v16 *w = (const v16 *)(L + (size_t)(j * f->kinds + k) * F * 4 * 16);
        v16 R[F];
        for (int d = 0; d < F; d++, w += 4) R[d] = a0 * w[0] + a1 * w[1] + a2 * w[2] + a3 * w[3];
        for (int r = 0; r < 5; r++) {
            const float (*b)[16] = (const float (*)[16])f->a[tv];
            ((v16 *)h)[j * 5 + r] = b[0][r * 3] * R[down[r]] + b[1][r * 3] * R[down[r] + 1] + b[2][r * 3] * R[down[r] + 2] + b[3][r * 3] * R[down[r] + 3];
        }
    }
}

/* The same for the V x V real pixels of a screen that blends the cells, V at most 15: a v16 is a column of them, for one colour of the screen, and what lies past V is 0. */
typedef struct { int V, kinds, first[32][16], mid; double s; int *id; float (*a)[4][16]; } Column;
static Column *column(const Class *c)
{
    if (!c->seat || c->ku || c->V > MOSTV) return 0;
    const int V = c->V, mid = (int)ceil(.5 / c->s * (STEPS / 5)) + 1, n = 2 * mid + 1;
    Column *f = large(sizeof(Column) + 64 + sizeof(float) * n * 64 + sizeof(int) * n);
    f->a = (void *)(((size_t)(f + 1) + 63) / 64 * 64), f->id = (int *)(f->a + n), f->V = V, f->s = c->s, f->mid = mid, f->kinds = 0;
    memset(f->a, 0, sizeof(float) * n * 64);
    for (int t = 0; t < n; t++) {
        int now[16] = { 0 }, k = 0;
        for (int r = 0; r < V; r++) {
            const double x = rint((t - mid) - (r - V / 2) / c->s * (STEPS / 5) + STEPS / 2);
            const int at = x < 0 ? 0 : x > STEPS ? STEPS : (int)x;
            now[r] = c->fT[at];
            for (int e = 0; e < 4; e++) f->a[t][e][r] = c->T[(long)at * F + now[r] + e];
        }
        while (k < f->kinds && memcmp(f->first[k], now, sizeof now)) k++;
        if (k == 32) { free(f); return 0; }
        if (k == f->kinds) memcpy(f->first[f->kinds++], now, sizeof now);
        f->id[t] = k;
    }
    return f;
}
#define SET(f, C) ((size_t)(C) * (f)->kinds * F * 3 * 4 * 16)
static void set_out(const Column *f, int C, const float *we, float *L)
{
    for (int j = 0; j < C; j++) for (int k = 0; k < f->kinds; k++) {
        int at[16];
        for (int r = 0; r < 16; r++) at[r] = f->first[k][r] * 3;
        for (int d = 0; d < F; d++) for (int c = 0; c < 3; c++) for (int e = 0; e < 4; e++, L += 16) {
            const float *w = we + (long)(j * F + d) * 48 + e * 3 + c;
#if defined(__AVX512F__)
            _mm512_storeu_ps(L, _mm512_i32gather_ps(_mm512_loadu_si512(at), w, 4));
#else
            for (int r = 0; r < 16; r++) L[r] = w[at[r]];
#endif
        }
    }
}
/* h (C, V across, 3).  x, y: where the pixel lies among the real ones */
static inline __attribute__((always_inline)) void weigh_v(const Class *c, const Column *f, const float *L, const int C, double x, double y, v16 *h)
{
    const int V = f->V, tx = (int)rint((x - floor(x) - .5) / f->s * (STEPS / 5)) + f->mid, ty = (int)rint((y - floor(y) - .5) / f->s * (STEPS / 5)) + f->mid, *over = f->first[f->id[tx]];
    const v16 b0 = *(const v16 *)f->a[ty][0], b1 = *(const v16 *)f->a[ty][1], b2 = *(const v16 *)f->a[ty][2], b3 = *(const v16 *)f->a[ty][3];
    const float (*a)[16] = (const float (*)[16])f->a[tx];
    for (int j = 0; j < C; j++) {
        const v16 *w = (const v16 *)(L + (size_t)(j * f->kinds + f->id[ty]) * F * 3 * 4 * 16);
        v16 R[F][3];
        for (int d = 0; d < F; d++) for (int p = 0; p < 3; p++, w += 4) R[d][p] = b0 * w[0] + b1 * w[1] + b2 * w[2] + b3 * w[3];
        for (int q = 0; q < V; q++, h += 3) {
            const v16 *z = R[over[q]];
            const float a0 = a[0][q], a1 = a[1][q], a2 = a[2][q], a3 = a[3][q];
            for (int p = 0; p < 3; p++) h[p] = a0 * z[p] + a1 * z[p + 3] + a2 * z[p + 6] + a3 * z[p + 9];
        }
    }
}
/* What the real pixels of a screen show, drawn() below: for every colour, column and row in 16 bits.  mean, the spread left over, and how much each goes up with each of the L x L cells it touches. */
typedef struct { const half *mean, *rest, *slope; const int *fd, *fa; const float *X; int L, off, H, S; } Planes;
static inline void turned(const v16 a[16], v16 o[16])  /* rows into columns */
{
    v16 b[16], c[16];
    for (int k = 0; k < 16; k += 2) {
        b[k] = LANES(a[k], a[k + 1], 0, 16, 1, 17, 4, 20, 5, 21, 8, 24, 9, 25, 12, 28, 13, 29);
        b[k + 1] = LANES(a[k], a[k + 1], 2, 18, 3, 19, 6, 22, 7, 23, 10, 26, 11, 27, 14, 30, 15, 31);
    }
    for (int k = 0; k < 16; k += 4) for (int e = 0; e < 2; e++) {
        c[k + e * 2] = LANES(b[k + e], b[k + 2 + e], 0, 1, 16, 17, 4, 5, 20, 21, 8, 9, 24, 25, 12, 13, 28, 29);
        c[k + e * 2 + 1] = LANES(b[k + e], b[k + 2 + e], 2, 3, 18, 19, 6, 7, 22, 23, 10, 11, 26, 27, 14, 15, 30, 31);
    }
    for (int k = 0; k < 16; k += 8) for (int e = 0; e < 4; e++) {
        b[k + e] = LANES(c[k + e], c[k + 4 + e], 0, 1, 2, 3, 16, 17, 18, 19, 8, 9, 10, 11, 24, 25, 26, 27);
        b[k + 4 + e] = LANES(c[k + e], c[k + 4 + e], 4, 5, 6, 7, 20, 21, 22, 23, 12, 13, 14, 15, 28, 29, 30, 31);
    }
    for (int e = 0; e < 8; e++) {
        o[e] = LANES(b[e], b[8 + e], 0, 1, 2, 3, 4, 5, 6, 7, 16, 17, 18, 19, 20, 21, 22, 23);
        o[8 + e] = LANES(b[e], b[8 + e], 8, 9, 10, 11, 12, 13, 14, 15, 24, 25, 26, 27, 28, 29, 30, 31);
    }
}
/* what a pixel sees of the real pixels, h (V, 3) -> of the cells round `home`, o (5 rows of 15 and a 0); put, what the pixel should show; less, what is to be taken from its number; more, the spread left out */
static inline void seen_v(const Planes *s, int V, long seat, long home, int wide, const v16 *h, v16 *o, float *put, float *less, float *more)
{
    const int R = V / 2, L = s->L, S = s->S, y0 = (int)(seat / s->H) - R, x0 = (int)(seat % s->H) - R, cy = (int)(home / wide) + s->off - 2, cx = (int)(home % wide) + s->off - 2;
    const size_t each = (size_t)s->H * S;
    v16 acc[8][16], a = { 0 }, v = { 0 }, T[16], x = { 0 };
    memset(acc, 0, sizeof(v16) * 16 * L);
    for (int q = 0; q < V; q++) for (int p = 0; p < 3; p++, h++) {
        const size_t at = p * each + (size_t)(x0 + q) * S + y0;
        const int e0 = s->fa[x0 + q] - cx;
        a += *h * whole16(s->mean + at), v += *h * *h * whole16(s->rest + at);
        for (int t = 0; t < L; t++) if (e0 + t >= 0 && e0 + t < 5) for (int k = 0; k < L; k++) acc[k][(e0 + t) * 3 + p] += *h * whole16(s->slope + (size_t)(k * L + t) * 3 * each + at);
    }
    for (int d = 0; d < 5; d++) o[d] = (v16){ 0 };
    for (int k = 0; k < L; k++) {
        turned(acc[k], T);
        for (int r = 0; r < V; r++) { const int d = s->fd[y0 + r] + k - cy; if (d >= 0 && d < 5) o[d] += T[r]; }
    }
    for (int d = 0; d < 5; d++) x += o[d] * *(const v16 *)(s->X + (home + (long)(d - 2) * wide - 2) * 3);
    *put = sum16(a), *more = sum16(v), *less = *put - sum16(x);
}

/* ---------------------------------------------------------------------------------------------- what the weights make of the cells */
typedef struct { const Class *c; const long *at; const float *X, *E; float *put, *err; int many; } Guessed;               /* many: so many that it is worth laying out the weights for them */
static void middle(const Class *c, long home, float P[7])                           /* slow() in the middle of the block of cells that `home` is in */
{
    const int wide = SIDE + 2 * EDGE;
    const float u = (float)(home % wide / BLOCK * BLOCK + BLOCK / 2 - EDGE), v = (float)(home / wide / BLOCK * BLOCK + BLOCK / 2 - EDGE);
    const Class at = { .u = &u, .v = &v };
    slow(&at, 0, P);
}
static void guess_(void *w_, long from, long to)
{
    const Guessed *w = w_;
    const Class *c = w->c;
    const int V = c->V, C = c->C, R = V / 2;
    float *we = room((size_t)C * F * 48), all[3 * SEEN] __attribute__((aligned(64))), P[7];
    short ku[16], kv[16];
    int last = -1;
    Five *f = w->many ? five(c) : 0;
    float *L = f ? room(LAID(f, C)) : 0;
    for (long k = from; f && k < to; k++) {
        const long i = w->at[k], home = c->home[i], block = home / c->across / BLOCK * (long)c->across + home % c->across / BLOCK;
        if (block != last) {
            middle(c, home, P), here(c, P, we), lay_out(f, C, we, L), last = (int)block;
        }
        if (C == 1) weigh5(c, f, L, 1, c->u[i], c->v[i], all); else weigh5(c, f, L, C, c->u[i], c->v[i], all);
        slow(c, i, P);
        for (int q = 0; q < C; q++) {
            v16 x = { 0 }, e = { 0 };
            for (int r = 0; r < 5; r++) {
                const long at = (home + (long)(r - 2) * c->across - 2) * 3;
                x += *(const v16 *)(all + (q * 5 + r) * 16) * *(const v16 *)(w->X + at);
                if (w->E) e += *(const v16 *)(all + (q * 5 + r) * 16) * *(const v16 *)(w->E + at);
            }
            float s = sum16(x);
            for (int t = 0; t < (c->flat ? 1 : 7); t++) s += P[t] * c->rest[t * C + q];
            w->put[k * C + q] = s;
            if (w->err) w->err[k * C + q] = sum16(e);
        }
    }
    free(L);
    if (f) { free(f), free(we); return; }
    for (long k = from; k < to; k++) {
        const long i = w->at[k], seat = c->seat ? c->seat[i] : c->home[i];
        slow(c, i, P);
        if (c->home[i] != last) here(c, P, we), last = c->home[i];
        far_off(c, i, ku, kv);
        weigh(c, we, ku, kv, all, SEEN);
        for (int q = 0; q < C; q++) {
            const float *h = all + q * SEEN;
            float x = 0, e = 0;
            for (int r = 0; r < V; r++) {
                const float *a = w->X + (seat + (long)(r - R) * c->across - R) * 3, *b = w->E ? w->E + (seat + (long)(r - R) * c->across - R) * 3 : 0, *g = h + r * V * 3;
                for (int j = 0; j < V * 3; j++) x += g[j] * a[j];
                if (b) for (int j = 0; j < V * 3; j++) e += g[j] * b[j];
            }
            for (int t = 0; t < (c->flat ? 1 : 7); t++) x += P[t] * c->rest[t * C + q];
            w->put[k * C + q] = x;
            if (w->err) w->err[k * C + q] = e;
        }
    }
    free(we);
}
/* for the pixels `at`: what they should show (n, C) if the cells (or real pixels) show X, and how far off that is if they are off by E */
void guess(const Class *c, long n, const long *at, const float *X, const float *E, float *put, float *err)
{
    Guessed w = { c, at, X, E, put, err, n > 2 * SIDE * SIDE };
    share(guess_, &w, n, 8192);
}

/* ---------------------------------------------------------------------------------------------- learning the weights */
/* A += the products of lines of n numbers (m of them, 0 to `most` wide), upper half */
static inline __attribute__((always_inline)) void product_block(const int k1, int m, const float *x, const float *wx, int row, float *A, int wide, int from)
{
    for (int q = from / 16 * 16; q < wide; q += 16) {
        v16 s[14];
        for (int k = 0; k < k1; k++) s[k] = *(const v16 *)(A + k * wide + q);
        for (int i = 0; i < m; i++) {
            const v16 a = *(const v16 *)(x + i * row + q);
            const float *y = wx + i * row + from;
#pragma GCC unroll 14
            for (int k = 0; k < k1; k++) s[k] += a * y[k];
        }
        for (int k = 0; k < k1; k++) *(v16 *)(A + k * wide + q) = s[k];
    }
}
static void products(int n, int m, const float *x, const float *wx, int row, float *A, int wide)
{
    int k = 0;
    for (; k + 14 <= n; k += 14) product_block(14, m, x, wx, row, A + (long)k * wide, wide, k);
    if (k < n) product_block(n - k, m, x, wx, row, A + (long)k * wide, wide, k);
}

typedef struct {
    const Class *c;
    long n;
    const long *at, *order, *first;                     /* the pixels to learn from; sorted by block and place within the cell; where each block and place begins */
    const float *w, *X, *E, *much;                      /* how much each counts; the guesses; made-up errors, and how much those count (0: not at all) */
    const double *P;                                    /* the terms of place of each block (blocks, 7) */
    const double *M;                                    /* the coarse bumps as sums of fine ones (F, K) */
    int blocks, bins, all;
    double *G, *Y;
} Learn;

/* The lesson of one block of the picture after another.  Inside a block the terms of place are taken as the same, and inside a bin of a cell the bumps.
   So for each bin only the products of the V V 3 numbers round a pixel are added up, and the bumps are put on once for the whole bin: down first, then across. */
static void learn_(void *w_, long from, long to)
{
    const Learn *l = w_;
    const Class *c = l->c;
    const int V = c->V, C = c->C, R = V / 2, n = V * V * 3, more = C + 1, line = V * 3, wide = PAD(n + more), nd = F * line, wd = F * PAD(line), all = l->all, bins = l->bins;
    float *A = room((size_t)(n + 1) * wide), *D = room((size_t)nd * wide), *S = room((size_t)nd * wd + 16), *E1 = room((size_t)FF * line * 16), *G = room((size_t)FF * FF), *H = room((size_t)FF * F * 48), *Q = room((size_t)nd * line * 16),
          *x = room(64 * (size_t)wide), *wx = room(64 * (size_t)wide), *SY = room((size_t)nd * more), *GY = room((size_t)FF * more);
    double *GG = calloc((size_t)all * all, sizeof(double)), *YY = calloc((size_t)all * C, sizeof(double)), *half = malloc(sizeof(double) * FF * 3 * K * K), *side = malloc(sizeof(double) * FF * 3 * F * K);
    const int slowly = !c->flat, Ks = 3 * K * K, one = FF + (slowly ? 6 * Ks : 0);
    for (long b = from; b < to; b++) {
        const double *P = l->P + b * 7;
        double own[8][8] = { { 0 } };                    /* of the numbers themselves and of the 1: not of the bumps */
        if (l->first[b * bins * bins] == l->first[(b + 1) * bins * bins]) continue;
        memset(H, 0, sizeof(float) * FF * F * 48), memset(GY, 0, sizeof(float) * FF * more);
        for (int bu = 0; bu < bins; bu++) {
            long any = 0;
            for (int bv = 0; bv < bins; bv++) {
                const long key = (b * bins + bu) * bins + bv, a0 = l->first[key], a1 = l->first[key + 1];
                if (a0 == a1) continue;
                if (!any++) memset(S, 0, sizeof(float) * nd * wd), memset(SY, 0, sizeof(float) * nd * more);
                memset(A, 0, sizeof(float) * n * wide);
                int m = 0;
                for (long k = a0; k < a1; k++) for (int turn = 0; turn < 2; turn++) {
                    const long j = l->order[k], i = l->at[j], seat = c->seat ? c->seat[i] : c->home[i];
                    const float *from_ = turn ? l->E : l->X, w = turn ? l->much[j] : l->w[j];
                    if (turn && !w) continue;
                    float *to_ = x + m * wide, *wt = wx + m * wide;
                    for (int r = 0; r < V; r++) memcpy(to_ + r * line, from_ + (seat + (long)(r - R) * c->across - R) * 3, sizeof(float) * line);
                    for (int q = 0; q < C; q++) to_[n + q] = turn ? 0 : c->Y[i * C + q];
                    to_[n + C] = turn ? 0 : 1;
                    for (int q = 0; q < wide; q++) wt[q] = w * to_[q];
                    if (!turn) for (int q = 0; q <= C; q++) for (int p = 0; p <= C; p++) own[q][p] += (double)wt[n + q] * to_[n + p];
                    if (++m == 64) products(n, m, x, wx, wide, A, wide), m = 0;
                }
                products(n, m, x, wx, wide, A, wide);
                for (int k = 0; k < n; k++) for (int q = 0; q < k; q++) A[k * wide + q] = A[q * wide + k];
                /* the bumps of this bin, down */
                double d = (bv + .5) / bins - .5;
                short kv[16];
                steps(d, c->s, V, kv);
                memset(D, 0, sizeof(float) * nd * wide);
                for (int r = 0; r < V; r++) for (int e = 0; e < 4; e++) {
                    const float t = c->T[(long)kv[r] * F + c->fT[kv[r]] + e];
                    const v16 *a = (const v16 *)(A + r * line * wide);
                    v16 *o = (v16 *)(D + (c->fT[kv[r]] + e) * line * wide);
                    for (int k = 0; k < line * wide / 16; k++) o[k] += t * a[k];
                }
                for (int k = 0; k < nd; k++) {
                    const float *a = D + k * wide;
                    float *o = S + k * wd;
                    for (int r = 0; r < V; r++) for (int e = 0; e < 4; e++) {
                        if (c->fT[kv[r]] + e < k / line) continue;                              /* the other half is its mirror */
                        const float t = c->T[(long)kv[r] * F + c->fT[kv[r]] + e];
                        float *to_ = o + (c->fT[kv[r]] + e) * PAD(line);
                        for (int q = 0; q < PAD(line); q += 16) *(v16 *)(to_ + q) += t * *(const v16 *)(a + r * line + q);     /* past the line's end the numbers are of no use, and lie in the padding */
                    }
                    for (int q = 0; q < more; q++) SY[k * more + q] += a[n + q];
                }
            }
            if (!any) continue;
            for (int g = 0; g < F; g++) for (int q = 0; q < line; q++) for (int g2 = 0; g2 < g; g2++) for (int q2 = 0; q2 < line; q2++) S[(size_t)(g * line + q) * wd + g2 * PAD(line) + q2] = S[(size_t)(g2 * line + q2) * wd + g * PAD(line) + q];
            /* across: S (down, V, colour; down, V, colour) */
            double d = (bu + .5) / bins - .5;
            short ku[16];
            steps(d, c->s, V, ku);
            for (int k = 0; k < nd; k++) for (int g = 0; g < F; g++) for (int q = 0; q < line; q++) Q[k * line * 16 + q * 16 + g] = S[(size_t)k * wd + g * PAD(line) + q];
            memset(E1, 0, sizeof(float) * FF * line * 16);
            for (int g = 0; g < F; g++) for (int q = 0; q < V; q++) for (int e = 0; e < 4; e++) for (int p = 0; p < 3; p++) {
                const int a = c->fT[ku[q]] + e, to_ = (g * 3 + p) * F + a;
                const float t = c->T[(long)ku[q] * F + a];
                const v16 *s = (const v16 *)(Q + (size_t)(g * line + q * 3 + p) * line * 16);
                v16 *o = (v16 *)(E1 + (size_t)to_ * line * 16);
                for (int k = 0; k < line; k++) o[k] += t * s[k];
                for (int k = 0; k < more; k++) GY[to_ * more + k] += t * SY[(g * line + q * 3 + p) * more + k];
            }
            for (int k = 0; k < FF; k++) {                      /* the other side */
                const v16 *z = (const v16 *)(E1 + (size_t)k * line * 16);
                v16 *o = (v16 *)(H + (size_t)k * F * 48);
                for (int q = 0; q < V; q++) for (int e = 0; e < 4; e++) {
                    const int a2 = c->fT[ku[q]] + e;
                    const float t = c->T[(long)ku[q] * F + a2];
                    for (int p = 0; p < 3; p++) o[a2 * 3 + p] += t * z[q * 3 + p];
                }
            }
        }
        for (int k = 0; k < FF; k++) for (int a2 = 0; a2 < F; a2++) for (int p = 0; p < 3; p++) for (int g = 0; g < F; g++) G[(size_t)k * FF + (g * 3 + p) * F + a2] = H[(size_t)k * F * 48 + (a2 * 3 + p) * 16 + g];
        /* this block is done: into the whole, with the terms of place */
        for (int i = 0; i < FF; i++) for (int j = 0; j < FF; j++) GG[(size_t)i * all + j] += G[i * FF + j];
        for (int i = 0; i < FF; i++) {
            for (int q = 0; q < C; q++) YY[i * C + q] += GY[i * more + q];
            const double far = GY[i * more + C];
            GG[(size_t)i * all + one] += far;
            if (slowly) for (int t = 0; t < 6; t++) GG[(size_t)i * all + one + 1 + t] += far * P[t + 1];
        }
        for (int q = 0; q < C; q++) YY[one * C + q] += own[q][C];
        GG[(size_t)one * all + one] += own[C][C];
        if (!slowly) continue;
        for (int t = 0; t < 6; t++) {
            for (int q = 0; q < C; q++) YY[(one + 1 + t) * C + q] += own[q][C] * P[t + 1];
            GG[(size_t)one * all + one + 1 + t] += own[C][C] * P[t + 1];
            for (int s = t; s < 6; s++) GG[(size_t)(one + 1 + t) * all + one + 1 + s] += own[C][C] * P[t + 1] * P[s + 1];
        }
        /* G (fine, fine) M: the coarse bumps on the right side: (colour, across, down) */
        memset(side, 0, sizeof(double) * FF * 3 * F * K);
        for (int i = 0; i < FF; i++) for (int g = 0; g < F; g++) for (int p = 0; p < 3; p++) for (int a = 0; a < F; a++) for (int k = 0; k < K; k++)
            side[((size_t)i * F + g) * 3 * K + p * K + k] += G[i * FF + (g * 3 + p) * F + a] * l->M[a * K + k];
        memset(half, 0, sizeof(double) * FF * Ks);
        for (int i = 0; i < FF; i++) for (int g = 0; g < F; g++) for (int j = 0; j < 3 * K; j++) for (int k = 0; k < K; k++) half[(size_t)i * Ks + j * K + k] += side[((size_t)i * F + g) * 3 * K + j] * l->M[g * K + k];
        double little[3 * K * K * (long)(3 * K * K)], other[3 * F * K * (long)(3 * K * K)], ly[3 * K * K * 8] = { 0 };
        memset(little, 0, sizeof little), memset(other, 0, sizeof other);
        for (int g = 0; g < F; g++) for (int p = 0; p < 3; p++) for (int a = 0; a < F; a++) for (int k = 0; k < K; k++) {        /* other (down, colour and coarse across; Ks) */
            const double t = l->M[a * K + k], *s = half + (size_t)((g * 3 + p) * F + a) * Ks;
            double *o = other + (size_t)((g * 3 + p) * K + k) * Ks;
            for (int j = 0; j < Ks; j++) o[j] += t * s[j];
        }
        for (int g = 0; g < F; g++) for (int j = 0; j < 3 * K; j++) for (int k = 0; k < K; k++) {
            const double t = l->M[g * K + k], *s = other + (size_t)(g * 3 * K + j) * Ks;
            double *o = little + (size_t)(j * K + k) * Ks;
            for (int q = 0; q < Ks; q++) o[q] += t * s[q];
        }
        for (int g = 0; g < F; g++) for (int p = 0; p < 3; p++) for (int a = 0; a < F; a++) for (int k = 0; k < K; k++) for (int e = 0; e < K; e++) for (int q = 0; q <= C; q++)
            ly[((p * K + k) * K + e) * 8 + q] += GY[((g * 3 + p) * F + a) * more + q] * l->M[a * K + k] * l->M[g * K + e];
        for (int t = 0; t < 6; t++) {
            const double Pt = P[t + 1];
            for (int i = 0; i < FF; i++) { const double *s = half + (size_t)i * Ks; double *o = GG + (size_t)i * all + FF + t * Ks; for (int j = 0; j < Ks; j++) o[j] += Pt * s[j]; }
            for (int i = 0; i < Ks; i++) {
                double *o = GG + (size_t)(FF + t * Ks + i) * all;
                for (int s = t; s < 6; s++) { const double q = Pt * P[s + 1], *a = little + (size_t)i * Ks; for (int j = 0; j < Ks; j++) o[FF + s * Ks + j] += q * a[j]; }
                o[one] += Pt * ly[i * 8 + C];
                for (int s = 0; s < 6; s++) o[one + 1 + s] += Pt * P[s + 1] * ly[i * 8 + C];
                for (int q = 0; q < C; q++) YY[(FF + t * Ks + i) * C + q] += Pt * ly[i * 8 + q];
            }
        }
    }
    pthread_mutex_lock(&lock);
    for (long i = 0; i < (long)all * all; i++) l->G[i] += GG[i];
    for (long i = 0; i < (long)all * C; i++) l->Y[i] += YY[i];
    pthread_mutex_unlock(&lock);
    free(A), free(D), free(S), free(E1), free(G), free(H), free(Q), free(x), free(wx), free(SY), free(GY), free(GG), free(YY), free(half), free(side);
}

/* The sums of learn() in pixels.py, G (all, all) and Y (all, C), from the pixels `at`, each counting w.  much: how much the made-up errors E count (0: not used for this pixel).
   blocks: the picture is cut into so many each way; bins: a cell (or real pixel) into so many each way. */
void lesson(const Class *c, long n, const long *at, const float *w, const float *much, const float *X, const float *E, const double *M, int blocks, int bins, int all, double *G, double *Y)
{
    const long keys = (long)blocks * blocks * bins * bins;
    long *first = calloc(keys + 2, sizeof(long)), *order = malloc(sizeof(long) * n);
    int *key = malloc(sizeof(int) * n);
    double *P = calloc((size_t)blocks * blocks * 7, sizeof(double));
    for (long k = 0; k < n; k++) {
        const long i = at[k];
        double x = c->u[i], y = c->v[i];
        int bx = (int)(x / SIDE * blocks), by = (int)(y / SIDE * blocks);
        bx = bx < 0 ? 0 : bx >= blocks ? blocks - 1 : bx, by = by < 0 ? 0 : by >= blocks ? blocks - 1 : by;
        if (c->seat) x = x * c->s + c->over, y = y * c->s + c->down;
        int dx = (int)((x - floor(x)) * bins), dy = (int)((y - floor(y)) * bins);
        if (c->ku) {                                    /* somebody has moved the pixels: how far off the middle one is says where in the cell it lies */
            dx = (int)floor(((c->ku[i * c->V + c->V / 2] / (double)STEPS * 5 - 2.5) * c->s + .5) * bins), dy = (int)floor(((c->kv[i * c->V + c->V / 2] / (double)STEPS * 5 - 2.5) * c->s + .5) * bins);
            dx = dx < 0 ? 0 : dx, dy = dy < 0 ? 0 : dy;
        }
        dx = dx >= bins ? bins - 1 : dx, dy = dy >= bins ? bins - 1 : dy;
        const int block = by * blocks + bx;
        float p[7];
        key[k] = (block * bins + dx) * bins + dy, first[key[k] + 2]++;
        slow(c, i, p);
        for (int t = 1; t < 7; t++) P[block * 7 + t] += w[k] * p[t];
        P[block * 7] += w[k];
    }
    for (long k = 0; k < (long)blocks * blocks; k++) if (P[k * 7]) { for (int t = 1; t < 7; t++) P[k * 7 + t] /= P[k * 7]; P[k * 7] = 1; }
    for (long k = 2; k <= keys + 1; k++) first[k] += first[k - 1];
    for (long k = 0; k < n; k++) order[first[key[k] + 1]++] = k;
    memset(G, 0, sizeof(double) * all * all), memset(Y, 0, sizeof(double) * all * c->C);
    Learn l = { c, n, at, order, first, w, X, E, much, P, M, blocks, bins, all, G, Y };
    share(learn_, &l, (long)blocks * blocks, blocks * blocks > 16 ? 4 : 1);
    for (int i = 0; i < all; i++) for (int j = 0; j < i; j++) G[(size_t)i * all + j] = G[(size_t)j * all + i];
    free(first), free(order), free(key), free(P);
}

/* ---------------------------------------------------------------------------------------------- the sums of all cells */
/* How the big table G of pixels.c, what every number of every cell has to do with those of the 41 cells after it, is kept here: for each row of cells, for each of the 41 from (0, 0) to (4, 4),
   for sixteen cells of the row, for each pair of colours, sixteen numbers of 16 bits, `much` times what they are.  So sixteen cells are done at once, nothing has to be shifted about, memory is
   read from one end to the other, and there is half as much of it: 114 MB.
   16 bits are only 11 digits.  So what matters most is kept in 32: `own`, each number with itself (in H there is 0), and `sum`, what G makes of a picture that is 1 everywhere.  With that only
   how far a cell is from the middle of the levels, 1/2, is ever multiplied by H. */
typedef struct { half *H; float *own, *sum; float much; int wide; } Sums;
#define LEFT 16
#define LONG 432
#define MANY 400
#define OFFS 41
#define LINE (OFFS * 9L * MANY)                         /* the numbers of a row of cells */
static inline void half16(half *to, v16 a)
{
#if defined(__AVX512F__)
    _mm256_storeu_si256((__m256i *)to, _mm512_cvtps_ph((__m512)a, _MM_FROUND_TO_NEAREST_INT | _MM_FROUND_NO_EXC));
#elif defined(__F16C__)
    const float *b = (const float *)&a;
    for (int k = 0; k < 16; k += 8) _mm_storeu_si128((__m128i *)(to + k), _mm256_cvtps_ph(_mm256_loadu_ps(b + k), _MM_FROUND_TO_NEAREST_INT | _MM_FROUND_NO_EXC));
#else
    for (int k = 0; k < 16; k++) to[k] = (half)a[k];
#endif
}
/* row i of cells as pixels.c has it, b (wide, 3, GW), is added */
static void pour(const Sums *g, long i, const float *b)
{
    const int wide = g->wide;
    const float much = g->much;
    half *h = g->H + i * LINE;
    for (int j = 0; j < wide; j += 16) {
        int any = 0;
        for (int k = 0; k < 16 && j + k < wide; k++) for (int c = 0; c < 3; c++) any |= b[((j + k) * 3L + c) * GW + c] != 0;
        if (!any) continue;
        for (int k = 0; k < 16 && j + k < wide; k++) for (int c = 0; c < 3; c++) g->own[(i * wide + j + k) * 3 + c] += b[((j + k) * 3L + c) * GW + c];
        for (int c = 0; c < 3; c++) for (int s = 0; s < 8; s++) {
            const int e0 = s < 7 ? s * 16 : GW - 16;
            v16 a[16], o[16];
            for (int k = 0; k < 16; k++) a[k] = j + k < wide ? *(const v16 *)(b + ((j + k) * 3L + c) * GW + e0) : all16(0);
            turned(a, o);
            for (int q = s < 7 ? 0 : 5; q < 16; q++) {
                const int at = (e0 + q) / 3, d = (e0 + q) % 3;
                if (!at && c >= d) continue;
                half *to = h + at * 9L * MANY + j * 9 + (c * 3 + d) * 16;
                half16(to, whole16(to) + o[q] * much);
            }
        }
    }
}
/* all of G, as pixels.c has it, is added; and the other way round */
void pour_in(const Sums *g, const float *G)
{
    const int wide = g->wide;
    for (long i = 0; i < wide; i++) {
        pour(g, i, G + i * wide * 3 * GW);
        for (int j = 0; j < wide; j++) for (int c = 0; c < 3; c++) for (int e = 0; e < GW; e++) {
            const long k = (i * wide + j) * 3 + c;
            const float x = G[k * GW + e];
            const int o = e / 3, down = (o + 4) / 9, across = o - down * 9;
            if (x == 0) continue;
            g->sum[k] += x;
            if (o) g->sum[k - c + ((long)down * wide + across) * 3 + e % 3] += x;
        }
    }
}
void pour_out(const Sums *g, float *G)
{
    const int wide = g->wide;
    for (long i = 0; i < wide; i++) for (int j = 0; j < wide; j++) for (int c = 0; c < 3; c++) for (int e = 0; e < GW; e++) {
        const int o = e / 3, d = e % 3, turn = !o && c > d;
        const long k = (i * wide + j) * 3 + c;
        G[k * GW + e] += !o && c == d ? g->own[k] : (float)g->H[i * LINE + o * 9L * MANY + j / 16 * 144 + (turn ? d * 3 + c : c * 3 + d) * 16 + j % 16] / g->much;
    }
}
/* the sums `a` are added to g */
void pour_over(const Sums *a, const Sums *g)
{
    for (long k = 0; k < g->wide * LINE; k += 16) half16(g->H + k, whole16(g->H + k) + whole16(a->H + k) * (g->much / a->much));
    for (long k = 0; k < (long)g->wide * g->wide * 3; k++) g->own[k] += a->own[k], g->sum[k] += a->sum[k];
}

/* ---------------------------------------------------------------------------------------------- adding up the pixels */
typedef struct {                                        /* a screen's real pixels as they are guessed (glass.py), and the cells they go with */
    const float *mean, *rest, *slope, *X;
    const int *fd, *fa;
    int L, off;
} Screen;
typedef struct {
    const Class *c;
    const Screen *screen;                               /* or 0 */
    const Planes *planes;                               /* or 0 */
    int wide, C, blocks;
    const float *X;                                     /* the cells as guessed: only asked for if a pixel has one number */
    const float *mid, *f;                               /* how far off a pixel is, squared, by how bright it is: (C, 8) and (C, 8) */
    const float *where;                                 /* times this, by place: (C, blocks, blocks), or 0 */
    const float *band;                                  /* times exp of this, by place: (seven terms, C), or 0 */
    const float *mix;                                   /* takes the three numbers of a pixel apart (3, 3), or 0 */
    float *var, *G, *z;                                 /* G: as pixels.c has it, or 0 */
    const Sums *sums;                                   /* or this */
    long *first;                                        /* where each cell's pixels begin */
    int turn;
} Add;
static float spot(const float *grid, int n, float u, float v)
{
    float x = (u < 0 ? 0 : u > SIDE ? SIDE : u) / SIDE * n - .5f, y = (v < 0 ? 0 : v > SIDE ? SIDE : v) / SIDE * n - .5f;
    x = x < 0 ? 0 : x > n - 1 ? n - 1 : x, y = y < 0 ? 0 : y > n - 1 ? n - 1 : y;
    int i = (int)y, j = (int)x;
    i = i > n - 2 ? n - 2 : i, j = j > n - 2 ? n - 2 : j;
    const float a = x - j, b = y - i, *g = grid + i * n + j;
    return (g[0] * (1 - a) + g[1] * a) * (1 - b) + (g[n] * (1 - a) + g[n + 1] * a) * b;
}
static inline float between(float x, const float *X, const float *Y)                 /* eight points, straight lines between */
{
    if (x <= X[0]) return Y[0];
    for (int k = 1; k < 8; k++) if (x < X[k]) return Y[k - 1] + (x - X[k - 1]) * (Y[k] - Y[k - 1]) / (X[k] - X[k - 1]);
    return Y[7];
}
/* what a pixel sees of a screen's real pixels (h) -> of the cells (o, 25 x 3): through() of pixels.c */
static inline void through_(const Screen *s, const Class *c, long i, int wide, const float *h, float *o, float *put, float *less, float *more)
{
    const int V = c->V, R = V / 2, L = s->L, H = c->across, y0 = c->seat[i] / H - R, x0 = c->seat[i] % H - R, cy = c->home[i] / wide + s->off - 2, cx = c->home[i] % wide + s->off - 2;
    v4 out[25] = { { 0 } }, a = { 0 }, v = { 0 };
    float hh[SEEN];
    memcpy(hh, h, sizeof(float) * V * V * 3), hh[V * V * 3] = 0;
    h = hh;
    for (int r = 0; r < V; r++) for (int q = 0; q < V; q++, h += 3) {
        const long k = (long)(y0 + r) * H + x0 + q;
        const float *g = s->slope + k * L * L * 3;
        const v4 x = *(const v4 *)h;
        a += x * *(const v4 *)(s->mean + k * 3), v += x * x * *(const v4 *)(s->rest + k * 3);
        const int d = s->fd[y0 + r] - cy, e = s->fa[x0 + q] - cx, p0 = d < 0 ? -d : 0, p1 = d + L > 5 ? 5 - d : L, t0 = e < 0 ? -e : 0, t1 = e + L > 5 ? 5 - e : L;
        for (int p = p0; p < p1; p++) for (int t = t0; t < t1; t++) out[(d + p) * 5 + e + t] += x * *(const v4 *)(g + (p * L + t) * 3);
    }
    float b = 0;
    for (int d = 0; d < 5; d++) {
        const float *x = s->X + ((long)c->home[i] + (d - 2) * wide - 2) * 3;
        for (int e = 0; e < 5; e++) for (int p = 0; p < 3; p++) o[(d * 5 + e) * 3 + p] = out[d * 5 + e][p], b += out[d * 5 + e][p] * x[e * 3 + p];
    }
    *put = a[0] + a[1] + a[2], *more = v[0] + v[1] + v[2], *less = *put - b;
}
#define BAND 8                                          /* rows of cells worked on together: pixels reach 2 rows to either side, so every other band can be done at the same time */
#define ROWS 32                                         /* add5_: so many rows of cells one after another, by one thread */
#define RING 8                                          /* the rows that four rows of cells reach */
#define STRIP 32                                        /* columns worked on from top to bottom before the next ones: what five rows of them need of G stays near the processor */
static void add_(void *w_, long from, long to)
{
    const Add *w = w_;
    const Class *c = w->c;
    const int C = c->C, wide = w->wide;
    float *we = room((size_t)C * F * 48), *H = room(64 * 80), *D = room(64 * 80), *A = room(75 * 80), hold[3 * SEEN], P[7];
    short ku[16], kv[16];
    for (long strip = from; strip < to; strip++) for (long r = 0; r < wide; r++) {
        const long first = r * wide + (strip * 2 + w->turn) * STRIP, last = first + STRIP < (r + 1) * wide ? first + STRIP : (r + 1) * wide;
        if (first >= last) continue;
        for (long i = w->first[first], j; i < w->first[last]; i = j) {
            const int home = c->home[i];
            float much[3] = { 1, 1, 1 };
            int m = 0;
            slow(c, i, P);
            here(c, P, we);
            for (int q = 0; q < C; q++) {
                if (w->where) much[q] = spot(w->where + q * w->blocks * w->blocks, w->blocks, c->u[i], c->v[i]);
                if (w->band) {
                    const float a = P[1], b = P[2], r2 = a * a + b * b - .67f, t[7] = { 1, a, b, r2, a * a - b * b, a * b, r2 * r2 - .18f };
                    float s = 0;
                    for (int k = 0; k < 7; k++) s += t[k] * w->band[k * C + q];
                    much[q] *= expf(s);
                }
            }
            memset(A, 0, sizeof(float) * 75 * 80);
            for (j = i; j < w->first[home + 1]; j++) {
                float raw[3][80] __attribute__((aligned(64))), trust[3], y[3], light = 0;
                if (C == 3) light = .25f * c->Y[j * 3] + .6f * c->Y[j * 3 + 1] + .15f * c->Y[j * 3 + 2];
                slow(c, j, P);
                far_off(c, j, ku, kv);
                weigh(c, we, ku, kv, w->screen ? hold : raw[0], w->screen ? SEEN : 80);
                for (int q = 0; q < C; q++) {
                    float rest = 0, put = 0, less = 0, more = 0;
                    for (int t = 0; t < (c->flat ? 1 : 7); t++) rest += P[t] * c->rest[t * C + q];
                    if (w->screen) through_(w->screen, c, j, wide, hold + q * SEEN, raw[q], &put, &less, &more);
                    else {
                        if (C == 1) for (int r = 0; r < 5; r++) { const float *x = w->X + ((long)home + (r - 2) * wide - 2) * 3; for (int k = 0; k < 15; k++) put += raw[q][r * 15 + k] * x[k]; }
                    }
                    const float va = between(C == 1 ? put + rest : light, w->mid + q * 8, w->f + q * 8) * much[q] + more;
                    w->var[j * C + q] = va, trust[q] = 1 / va, y[q] = c->Y[j * C + q] - rest - less;
                    raw[q][75] = y[q], raw[q][76] = raw[q][77] = raw[q][78] = raw[q][79] = 0;
                }
                if (w->mix && C == 3) for (int a = 0; a < 3; a++) {
                    float *h = H + m * 80;
                    memset(h, 0, sizeof(float) * 80);
                    for (int b = 0; b <= a; b++) { const float f = w->mix[a * 3 + b] * sqrtf(trust[b]); for (int k = 0; k < 80; k++) h[k] += f * raw[b][k]; }
                    memcpy(D + m * 80, h, sizeof(float) * 80), m++;
                }
                else for (int q = 0; q < C; q++, m++) for (int k = 0; k < 80; k++) H[m * 80 + k] = raw[q][k], D[m * 80 + k] = trust[q] * raw[q][k];
                if (m > 60) products(75, m, H, D, 80, A, 80), m = 0;
            }
            products(75, m, H, D, 80, A, 80);
            for (int a = 0; a < 25; a++) {
                const long k = home + (a / 5 - 2) * wide + a % 5 - 2;
                for (int p = 0; p < 3; p++) {
                    float *g = w->G + (k * 3 + p) * GW;
                    const float *s = A + (a * 3 + p) * 80;
                    w->z[k * 3 + p] += s[75];
                    if (p) for (int q = 0; q < p; q++) g[q] += A[(a * 3 + q) * 80 + a * 3 + p];
                    for (int k2 = p; k2 < (5 - a % 5) * 3; k2++) g[k2] += s[a * 3 + k2];
                    for (int r = a / 5 + 1; r < 5; r++) { float *to_ = g + ((r - a / 5) * 9 - a % 5) * 3; for (int q = 0; q < 15; q++) to_[q] += s[r * 15 + q]; }
                }
            }
        }
    }
    free(we), free(H), free(D), free(A);
}
/* H'H for n rows of 5 x 16 numbers, only what lies on and right of the diagonal of 5 x 5 blocks of 16 x 16: 15 rows of a block at a time stay in the processor's own registers */
static void squares(int n, const float *H, float *A)
{
    for (int r = 0; r < 5; r++) for (int r2 = r; r2 < 5; r2++) {
        v16 s[15];
        float *to = A + r * 16 * 80 + r2 * 16;
        for (int k = 0; k < 15; k++) s[k] = *(const v16 *)(to + k * 80);
        for (int i = 0; i < n; i++) {
            const v16 x = *(const v16 *)(H + i * 80 + r2 * 16);
            const float *y = H + i * 80 + r * 16;
#pragma GCC unroll 15
            for (int k = 0; k < 15; k++) s[k] += x * y[k];
        }
        for (int k = 0; k < 15; k++) *(v16 *)(to + k * 80) = s[k];
    }
}
/* add_() for the two usual cases: no screen in between, or one of which drawn() has made the planes.  Blocks of 4 x 4 cells one after another, for which the weights are laid out once. */
static inline __attribute__((always_inline)) void add_block(const Add *w, const Five *f, const Column *g, const int C, long r0, long r1, long c0, long c1, float *we, float *L, float *H, float *A, const i16 *part, float *ring)
{
    enum { MOST = 60 };
    const Class *c = w->c;
    const int wide = w->wide;
    const int var_only = !w->sums && !w->G;             /* nothing is to be added up, only how far off each pixel is */
    const i16 no = { -1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1, 0 };
    v16 seen[3 * 3 * MOSTV];
    float P[7];
    int made = 0;
    for (long row = r0; row < r1; row++) for (long home = row * wide + c0; home < row * wide + c1; home++) {
        const long i0 = w->first[home], i1 = w->first[home + 1];
        if (i0 >= i1) continue;
        if (!made) middle(c, home, P), here(c, P, we), f ? lay_out(f, C, we, L) : set_out(g, C, we, L), made = 1;
        float much[3] = { 1, 1, 1 }, add[3] = { 0 };
        slow(c, i0, P);
        for (int q = 0; q < C; q++) {
            if (w->where) much[q] = spot(w->where + q * w->blocks * w->blocks, w->blocks, c->u[i0], c->v[i0]);
            if (w->band) {
                const float a = P[1], b = P[2], r2 = a * a + b * b - .67f, t[7] = { 1, a, b, r2, a * a - b * b, a * b, r2 * r2 - .18f };
                float s = 0;
                for (int k = 0; k < 7; k++) s += t[k] * w->band[k * C + q];
                much[q] *= expf(s);
            }
            for (int t = 0; t < (c->flat ? 1 : 7); t++) add[q] += P[t] * c->rest[t * C + q];
        }
        memset(A, 0, sizeof(float) * 80 * 80);
        v16 z[5] = { { 0 } };
        int m = 0;
        for (int kind = 0; kind < (f ? f->kinds : 1); kind++) for (long i = i0; i < i1; i++) {               /* those that need the same part of L one after another: it is bigger than the nearest cache */
            if (f && f->id[step_in(c->u[i])] != kind) continue;
            const float *Y = c->Y + i * C;
            v16 *h = (v16 *)(H + m * 80);
            float by[3], put[3] = { 0 }, less[3] = { 0 }, more[3] = { 0 };
            if (var_only && f && C == 3) ;
            else if (f) weigh5(c, f, L, C, c->u[i], c->v[i], (float *)h);
            else {
                weigh_v(c, g, L, C, c->u[i] * c->s + c->over, c->v[i] * c->s + c->down, seen);
                for (int q = 0; q < C; q++) seen_v(w->planes, c->V, c->seat[i], home, wide, seen + q * 3 * c->V, h + q * 5, put + q, less + q, more + q);
            }
            if (f && C == 1) {
                v16 x = { 0 };
                for (int r = 0; r < 5; r++) x += h[r] * *(const v16 *)(w->X + (home + (long)(r - 2) * wide - 2) * 3);
                put[0] = sum16(x);
            }
            const float light = C == 3 ? .25f * Y[0] + .6f * Y[1] + .15f * Y[2] : add[0] + put[0];
            for (int q = 0; q < C; q++) {
                const float va = between(light, w->mid + q * 8, w->f + q * 8) * much[q] + more[q];
                w->var[i * C + q] = va, by[q] = 1 / sqrtf(va);
                h[q * 5 + 4][15] = Y[q] - add[q] - less[q];
            }
            if (var_only) continue;
            if (w->mix && C == 3) for (int a = 2; a >= 0; a--) {                /* from the last, for they are written over what they are made of */
                const float x = w->mix[a * 3] * by[0], y = a > 0 ? w->mix[a * 3 + 1] * by[1] : 0, z = a > 1 ? w->mix[a * 3 + 2] * by[2] : 0;
                for (int r = 0; r < 5; r++) h[a * 5 + r] = h[r] * x + h[5 + r] * y + h[10 + r] * z;
            }
            else for (int q = 0; q < C; q++) for (int r = 0; r < 5; r++) h[q * 5 + r] *= by[q];
            for (int q = 0; q < C; q++) {                                           /* z by itself; and in its place the sum of the weights: so the sums say what G makes of 1 everywhere */
                v16 s = { 0 };
                const v16 y = all16(h[q * 5 + 4][15]);
                h[q * 5 + 4][15] = 0;
                for (int r = 0; r < 5; r++) s += h[q * 5 + r], z[r] += y * h[q * 5 + r];
                h[q * 5 + 4][15] = sum16(s) - (h[q * 5][15] + h[q * 5 + 1][15] + h[q * 5 + 2][15] + h[q * 5 + 3][15]);
            }
            m += C;
            if (m > MOST - 3) squares(m, H, A), m = 0;
        }
        if (var_only) continue;
        squares(m, H, A);
        for (int a = 0; a < 5; a++) for (int b = 0; b < 5; b++) {
            const long at = home + (a - 2) * wide + b - 2;
            for (int p = 0; p < 3; p++) {
                float *to = ring + ((at / wide % RING * wide + at % wide) * 3 + p) * GW;
                const float *s = A + (a * 16 + b * 3 + p) * 80;
                w->z[at * 3 + p] += z[a][b * 3 + p];
                if (w->sums) w->sums->sum[at * 3 + p] += s[79];
                *(v16 *)to += only(*(const v16 *)(s + a * 16 + b * 3), part[b]);
                for (int r = a + 1; r < 5; r++) *(v16 *)(to + ((r - a) * 9 - b) * 3) += only(*(const v16 *)(s + r * 16), no);
            }
        }
    }
}
/* a row of the ring is done: into the whole */
static void done(const Add *w, long row, float *ring)
{
    const int wide = w->wide;
    float *b = ring + row % RING * wide * 3 * GW;
    if (row < 0 || row >= wide || (!w->sums && !w->G)) return;
    if (w->sums) pour(w->sums, row, b);
    else { float *to = w->G + row * wide * 3 * GW; for (long k = 0; k < wide * 3L * GW; k++) to[k] += b[k]; }
    memset(b, 0, sizeof(float) * wide * 3 * GW);
}
static void add5_(void *w_, long from, long to)
{
    const Add *w = w_;
    const Class *c = w->c;
    const int C = c->C, wide = w->wide;
    Five *f = five(c);
    Column *g = f ? 0 : column(c);
    float *we = room((size_t)C * F * 48), *L = room(f ? LAID(f, C) : SET(g, C)), *H = room(60 * 80), *A = room(80 * 80), *ring = room((size_t)RING * wide * 3 * GW + 16);
    i16 part[5];
    for (int a = 0; a < 5; a++) for (int k = 0; k < 16; k++) part[a][k] = k < (5 - a) * 3 ? -1 : 0;
#define UP(x) ((x) < wide ? (x) : wide)
    for (long band = from; band < to; band++) {
        const long top = (band * 2 + w->turn) * ROWS, end = UP(top + ROWS);
        if (top >= end || w->first[top * wide] == w->first[end * wide]) continue;
        for (long r = top; r < end; r += BLOCK) {
            for (long k = 0; k < wide; k += BLOCK) {
                if (f && C == 1) add_block(w, f, 0, 1, r, UP(r + BLOCK), k, UP(k + BLOCK), we, L, H, A, part, ring);
                else if (f) add_block(w, f, 0, 3, r, UP(r + BLOCK), k, UP(k + BLOCK), we, L, H, A, part, ring);
                else if (C == 1) add_block(w, 0, g, 1, r, UP(r + BLOCK), k, UP(k + BLOCK), we, L, H, A, part, ring);
                else add_block(w, 0, g, 3, r, UP(r + BLOCK), k, UP(k + BLOCK), we, L, H, A, part, ring);
            }
            for (long k = r - 2; k < r + BLOCK - 2; k++) done(w, k, ring);              /* nothing further down reaches these */
        }
        for (long k = end - 2; k < end + 2; k++) done(w, k, ring);
    }
    free(we), free(L), free(H), free(A), free(f), free(g), free(ring);
}
/* add_up() of ../trust/judge.py and gather() of pixels.py for one class of pixels.  The pixels have to come cell by cell. */
void add_up(const Class *c, const Screen *screen, const Planes *planes, int wide, int blocks, const float *X, const float *mid, const float *f, const float *where, const float *band, const float *mix, float *var, float *G, const Sums *sums, float *z)
{
    long *first = calloc((size_t)wide * wide + 2, sizeof(long));
    for (long i = 0; i < c->n; i++) first[c->home[i] + 1]++;
    for (long k = 0; k < (long)wide * wide; k++) first[k + 1] += first[k];
    Add w = { c, screen, planes, wide, c->C, blocks, X, mid, f, where, band, mix, var, G, z, sums, first, 0 };
    Five *five_ = screen || planes ? 0 : five(c);
    Column *g = planes ? column(c) : 0;
    const int quick = five_ || g, each = quick ? ROWS : STRIP;
    if (!quick && sums) w.G = room((size_t)wide * wide * 3 * GW + 16);
    for (w.turn = 0; w.turn < 2; w.turn++) share(quick ? add5_ : add_, &w, (wide + 2 * each - 1) / (2 * each), 1);
    if (!quick && sums) pour_in(sums, w.G), free(w.G);
    free(five_), free(g);
    free(first);
}

/* gather() of pixels.c, for whoever has made the weights himself: n pixels with C numbers each, h (C, n, 75), w and y (C, n) */
void gather(long n, int C, const int *home, const float *h, const float *w, const float *y, int wide, float *G, float *z)
{
    float *H = room(64 * 80), *D = room(64 * 80), *A = room(75 * 80);
    for (long i = 0, j; i < n; i = j) {
        int m = 0;
        memset(A, 0, sizeof(float) * 75 * 80);
        for (j = i; j < n && home[j] == home[i]; j++) {
            for (int q = 0; q < C; q++, m++) {
                float *a = H + m * 80, *d = D + m * 80;
                memcpy(a, h + (q * n + j) * 75, sizeof(float) * 75), a[75] = y[q * n + j];
                for (int k = 0; k < 80; k++) d[k] = a[k] * w[q * n + j];
            }
            if (m > 60) products(75, m, H, D, 80, A, 80), m = 0;
        }
        products(75, m, H, D, 80, A, 80);
        for (int a = 0; a < 25; a++) {
            const long k = home[i] + (a / 5 - 2) * wide + a % 5 - 2;
            for (int p = 0; p < 3; p++) {
                float *g = G + (k * 3 + p) * GW;
                const float *s = A + (a * 3 + p) * 80;
                z[k * 3 + p] += s[75];
                for (int q = 0; q < p; q++) g[q] += A[(a * 3 + q) * 80 + a * 3 + p];
                for (int k2 = p; k2 < (5 - a % 5) * 3; k2++) g[k2] += s[a * 3 + k2];
                for (int r = a / 5 + 1; r < 5; r++) { float *to = g + ((r - a / 5) * 9 - a % 5) * 3; for (int q = 0; q < 15; q++) to[q] += s[r * 15 + q]; }
            }
        }
    }
    free(H), free(D), free(A);
}

/* ---------------------------------------------------------------------------------------------- judging all cells at once */
static const i16 LAST15 = { -1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1, 0 }, LAST11 = { 0, 0, 0, 0, 0, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1 };
typedef struct { const float *G, *m; float *q; int wide, turn; long lo, hi; } Times;
static inline void times_row(const Times *w, long k, const int wide)
{
    const float *g = w->G + k * 3 * GW, *mk = w->m + k * 3;
    const int below = wide - 1 - (int)(k / wide), parts = below < 4 ? 1 + 2 * below : 9;                        /* the last rows have no four rows below them */
    float d[9];
    for (int c = 0; c < 9; c++) d[c] = g[c / 3 * GW + c % 3];
    if (d[0] == 0 && d[4] == 0) return;
    v16 t[3] = { { 0 } };
    /* the cell itself and four to its right: 15 numbers; then four rows of 27 */
    for (int i = 0; i < parts; i++) {
        const int row = (i + 1) / 2, second = i && i % 2 == 0;
        const long at = (k + row * (long)wide - (row ? 4 : 0)) * 3 + (second ? 11 : 0);
        const int o = (row ? row * 27 - 12 : 0) + (second ? 11 : 0);
        const i16 some = i == 0 ? LAST15 : second ? LAST11 : ~(i16){ 0 };
        const v16 m = *(const v16 *)(w->m + at);
        v16 add = { 0 };
        for (int c = 0; c < 3; c++) {
            const v16 s = only(*(const v16 *)(g + c * GW + o), some);
            t[c] += s * m, add += s * mk[c];
        }
        *(v16 *)(w->q + at) += add;
    }
    for (int c = 0; c < 3; c++) {
        w->q[k * 3 + c] += sum16(t[c]) - d[c * 4] * mk[c];                      /* the number with itself went in twice, */
        for (int e = 0; e < 3; e++) if (e != c) w->q[k * 3 + e] -= d[c * 3 + e] * mk[c];        /* and so did its own other colours */
    }
}
static void times_(void *w_, long from, long to)
{
    const Times *w = w_;
    for (long band = from; band < to; band++) {
        const long first = w->lo + (band * 2 + w->turn) * BAND, last = first + BAND < w->hi ? first + BAND : w->hi;
        for (long k = first * w->wide; k < last * w->wide; k++) times_row(w, k, w->wide);
    }
}
/* q = G m, for the rows lo to hi of cells that have pixels */
void all_times(long N, int wide, const float *G, const float *m, float *q, long lo, long hi)
{
    memset(q, 0, sizeof(float) * N * 3);
    Times w = { G, m, q, wide, 0, lo, hi };
    for (w.turn = 0; w.turn < 2; w.turn++) share(times_, &w, (hi - lo + 2 * BAND - 1) / (2 * BAND), 1);
}
typedef struct { const half *H; float *x, *r, *d, *q, *h, *I, *Pd, *on; float much, a, b; int wide, turn; long lo; double sum[2]; } Solve;
#define ROW(a, c, i) ((a) + (((size_t)(i) * 3 + (c)) * LONG + LEFT))
/* q = G d times much */
static void product_(void *w_, long from, long to)
{
    const Solve *w = w_;
    const long rows = w->wide - 2 * w->lo;
    for (long band = from; band < to; band++) for (long i = (band * 2 + w->turn) * BAND, e = i + BAND < rows ? i + BAND : rows; i < e; i++) {
        const half *h = w->H + (i + w->lo) * LINE;
        const float *x[3] = { ROW(w->d, 0, i), ROW(w->d, 1, i), ROW(w->d, 2, i) };
        float *own[3] = { ROW(w->q, 0, i), ROW(w->q, 1, i), ROW(w->q, 2, i) }, beside[3][LONG] __attribute__((aligned(64)));
        for (int o = 0; o < OFFS; o++, h += 9 * MANY) {
            const int down = (o + 4) / 9, across = o - down * 9;
            if (i + down >= rows) break;
            const float *y0 = ROW(w->d, 0, i + down) + across, *y1 = ROW(w->d, 1, i + down) + across, *y2 = ROW(w->d, 2, i + down) + across;
            float *t0 = ROW(w->q, 0, i + down) + across, *t1 = ROW(w->q, 1, i + down) + across, *t2 = ROW(w->q, 2, i + down) + across;
            if (!down) memset(beside, 0, sizeof beside), t0 = beside[0] + LEFT, t1 = beside[1] + LEFT, t2 = beside[2] + LEFT;
            for (int j = 0; j < MANY; j += 16) {
                for (int e = 0; e < 5; e++) __builtin_prefetch((const char *)(h + j * 9) + 4096 + e * 64);        /* a third less time: by itself the processor does not look far enough ahead */
                const v16 a = *(const v16 *)(y0 + j), b = *(const v16 *)(y1 + j), c = *(const v16 *)(y2 + j);
                v16 u = *(v16 *)(t0 + j), v = *(v16 *)(t1 + j), z = *(v16 *)(t2 + j);
                for (int p = 0; p < 3; p++) {
                    const v16 g0 = whole16(h + j * 9 + p * 48), g1 = whole16(h + j * 9 + p * 48 + 16), g2 = whole16(h + j * 9 + p * 48 + 32), m = *(const v16 *)(x[p] + j);
                    *(v16 *)(own[p] + j) += g0 * a + g1 * b + g2 * c, u += g0 * m, v += g1 * m, z += g2 * m;
                }
                *(v16 *)(t0 + j) = u, *(v16 *)(t1 + j) = v, *(v16 *)(t2 + j) = z;
            }
            if (!down) for (int p = 0; p < 3; p++) for (int j = 0; j < MANY; j += 16) *(v16 *)(own[p] + across + j) += *(v16 *)(beside[p] + LEFT + j);
        }
    }
}
/* one step: along d by a, what is then still wrong, r, the first idea of how to mend it, h, and the sums that say how far to go next.  In rows, as many as fit near the processor. */
static void step_(void *w_, long from, long to)
{
    Solve *w = w_;
    double sum[2] = { 0 };
    for (long i = from; i < to; i++) {
        v16 s0 = { 0 };
        for (int j = 0; j < MANY; j += 16) {
            v16 r[3];
            for (int p = 0; p < 3; p++) {
                *(v16 *)(ROW(w->x, p, i) + j) += w->a * *(v16 *)(ROW(w->d, p, i) + j);
                r[p] = *(v16 *)(ROW(w->r, p, i) + j) -= w->a * *(v16 *)(ROW(w->q, p, i) + j);
            }
            const float *I = w->I + (i * 6) * MANY + j;
            const v16 a = *(const v16 *)I, b = *(const v16 *)(I + MANY), c = *(const v16 *)(I + 2 * MANY), d = *(const v16 *)(I + 3 * MANY), e = *(const v16 *)(I + 4 * MANY), f = *(const v16 *)(I + 5 * MANY);
            const v16 h0 = a * r[0] + b * r[1] + c * r[2], h1 = b * r[0] + d * r[1] + e * r[2], h2 = c * r[0] + e * r[1] + f * r[2];
            *(v16 *)(ROW(w->h, 0, i) + j) = h0, *(v16 *)(ROW(w->h, 1, i) + j) = h1, *(v16 *)(ROW(w->h, 2, i) + j) = h2;
            s0 += h0 * r[0] + h1 * r[1] + h2 * r[2];
        }
        sum[0] += sum16(s0);
    }
    pthread_mutex_lock(&lock);
    w->sum[0] += sum[0];
    pthread_mutex_unlock(&lock);
}
static void ends_(void *w_, long from, long to)         /* q: back to its own size, with what is known besides, only where a cell may move; and d q */
{
    Solve *w = w_;
    double sum = 0;
    for (long i = from; i < to; i++) {
        v16 s = { 0 };
        for (int p = 0; p < 3; p++) for (int j = 0; j < MANY; j += 16) {
            v16 *q = (v16 *)(ROW(w->q, p, i) + j);
            const v16 d = *(const v16 *)(ROW(w->d, p, i) + j);
            *q = *(const v16 *)(w->on + i * MANY + j) * *q + *(const v16 *)(w->Pd + (i * 3 + p) * MANY + j) * d;
            s += *q * d;
        }
        sum += sum16(s);
    }
    pthread_mutex_lock(&lock);
    w->sum[1] += sum;
    pthread_mutex_unlock(&lock);
}
static void along_(void *w_, long from, long to)        /* the next way to go */
{
    Solve *w = w_;
    for (long i = from; i < to; i++) for (int p = 0; p < 3; p++) for (int j = 0; j < MANY; j += 16) {
        v16 *d = (v16 *)(ROW(w->d, p, i) + j);
        *d = *(const v16 *)(ROW(w->h, p, i) + j) + w->b * *d;
    }
}

/* The likeliest numbers m (N, 3) of all cells at once: (G + P) m = Z + T, by conjugate gradients, each cell by itself as a first idea: the middle part of judge() in pixels.py.
   free_ (N): may this cell move.  -> how many steps it took */
int middles(const Sums *g, const float *P, const float *rhs, const unsigned char *free_, float *m, int passes, double close)
{
    const int wide = g->wide;
    const float much = g->much;
    long lo = wide, hi = 0, cells = 0;
    for (long k = 0; k < (long)wide * wide; k++) if (free_[k]) cells++, lo = k / wide < lo ? k / wide : lo, hi = k / wide >= hi ? k / wide + 1 : hi;
    if (!cells) return 0;
    lo = lo > 4 ? lo - 4 : 0, lo = wide - hi - 4 < lo ? (wide - hi - 4 > 0 ? wide - hi - 4 : 0) : lo;             /* as many rows are left out above as below */
    const long rows = wide - 2 * lo, size = (rows + 4) * 3 * LONG;
    float *all = room(size * 5 + rows * 10 * MANY);
    Solve w = { g->H, all, all + size, all + 2 * size, all + 3 * size, all + 4 * size, all + 5 * size, all + 5 * size + rows * 6 * MANY, all + 5 * size + rows * 9 * MANY, much, 0, 0, wide, 0, lo, { 0 } };
    for (long i = 0; i < rows; i++) for (int j = 0; j < wide; j++) for (int p = 0; p < 3; p++) ROW(w.d, p, i)[j] = m[((i + lo) * wide + j) * 3 + p] - .5f;
    for (w.turn = 0; w.turn < 2; w.turn++) share(product_, &w, (rows + 2 * BAND - 1) / (2 * BAND), 1);
    for (long i = 0; i < rows; i++) for (int j = 0; j < wide; j++) {
        const long k = (i + lo) * wide + j;
        if (!free_[k]) continue;
        const half *h = g->H + (i + lo) * LINE + j / 16 * 144 + j % 16;
        const float *own = g->own + k * 3;
        const double a = own[0] + P[k * 3], b = h[16] / much, c = h[32] / much, e = own[1] + P[k * 3 + 1], f = h[5 * 16] / much, n = own[2] + P[k * 3 + 2];
        const double A = e * n - f * f, Bb = c * f - b * n, Cc = b * f - c * e, one = 1 / (a * A + b * Bb + c * Cc);
        const double o[6] = { A * one, Bb * one, Cc * one, (a * n - c * c) * one, (b * c - a * f) * one, (a * e - b * b) * one };
        for (int q = 0; q < 6; q++) w.I[(i * 6 + q) * MANY + j] = (float)o[q];
        w.on[i * MANY + j] = 1 / much;
        for (int p = 0; p < 3; p++) ROW(w.r, p, i)[j] = rhs[k * 3 + p] - .5f * g->sum[k * 3 + p] - ROW(w.q, p, i)[j] / much - own[p] * (m[k * 3 + p] - .5f) - P[k * 3 + p] * m[k * 3 + p], w.Pd[(i * 3 + p) * MANY + j] = P[k * 3 + p] + own[p];
    }
    memset(w.d, 0, sizeof(float) * size);
    share(step_, &w, rows, 32);                                                 /* with a = 0: the first idea */
    double rh = w.sum[0];
    int steps_ = 0;
    memcpy(w.d, w.h, sizeof(float) * size);
    for (; steps_ < passes; steps_++) {
        w.sum[0] = w.sum[1] = 0;
        memset(w.q, 0, sizeof(float) * size);
        for (w.turn = 0; w.turn < 2; w.turn++) share(product_, &w, (rows + 2 * BAND - 1) / (2 * BAND), 1);
        share(ends_, &w, rows, 32);
        w.a = (float)(rh / w.sum[1]);
        share(step_, &w, rows, 32);
        if (!(w.sum[0] >= close * close * cells)) break;
        w.b = (float)(w.sum[0] / rh), rh = w.sum[0];
        share(along_, &w, rows, 32);
    }
    for (long i = 0; i < rows; i++) for (int j = 0; j < wide; j++) for (int p = 0; p < 3; p++) m[((i + lo) * wide + j) * 3 + p] += ROW(w.x, p, i)[j];
    free(all);
    return steps_;
}

/* For sixteen cells at a time: the part of G between the cells up to R away from each, upper half, with P on the diagonal.  order (W W): the cells in the order in which they are wanted.
   A (J, J, 16), J = 3 W W */
static void table(const Sums *g, const float *P, const int *cells, int R, const int *order, float *A)
{
    const int W = 2 * R + 1, many = W * W, J = many * 3;
    const float one = 1 / g->much;
    const long wide = g->wide;
    long seat[81][16];
    for (int a = 0; a < many; a++) for (int l = 0; l < 16; l++) {
        const long k = cells[l] + (order[a] / W - R) * wide + order[a] % W - R, i = k / wide, j = k % wide;
        seat[a][l] = i * LINE + j / 16 * 144 + j % 16;
    }
    for (int a = 0; a < many; a++) for (int b = a; b < many; b++) {
        const int down = order[b] / W - order[a] / W, across = order[b] % W - order[a] % W, near = abs(down) < 5 && abs(across) < 5, later = down * 9 + across >= 0;
        const long off = (long)abs(down * 9 + across) * 9 * MANY, *at = seat[later ? a : b];
        for (int c = 0; c < 3; c++) for (int d = 0; d < 3; d++) {
            float *to = A + (size_t)((a * 3 + c) * J + b * 3 + d) * 16;
            if (!near) { memset(to, 0, sizeof(float) * 16); continue; }
            const int first = later && (a != b || c <= d) ? c : d, second = c + d - first;
            const half *h = g->H + off + (first * 3 + second) * 16;
            for (int l = 0; l < 16; l++) to[l] = (float)h[at[l]] * one;
        }
        if (a == b) for (int c = 0; c < 3; c++) {
            float *to = A + (size_t)((a * 3 + c) * J + a * 3 + c) * 16;
            for (int l = 0; l < 16; l++) { const long k = (cells[l] + (order[a] / W - R) * wide + order[a] % W - R) * 3 + c; to[l] = g->own[k] + P[k]; }
        }
    }
}
/* takes the first J - left numbers out, one after another, sixteen tables at a time */
static void take_out(v16 *A, int J, int left)
{
    const v16 least = { 1e-9f, 1e-9f, 1e-9f, 1e-9f, 1e-9f, 1e-9f, 1e-9f, 1e-9f, 1e-9f, 1e-9f, 1e-9f, 1e-9f, 1e-9f, 1e-9f, 1e-9f, 1e-9f };
    for (int j = 0; j < J - left; j++) {
        const v16 *u = A + j * J, d = 1.f / pick(u[j] > least, u[j], least);
        for (int i = j + 1; i < J; i++) {
            const v16 f = u[i] * d;
            v16 *r = A + i * J;
            for (int p = i; p < J; p++) r[p] -= f * u[p];
        }
    }
}
/* how far off each of the last cell's three numbers may be, leaving out what was known of it before: alone() in pixels.py */
static void alone(const v16 *A, int J, const float *P, const int *cells, float *s, int n)
{
    const v16 *a = A + (J - 3) * J + J - 3, *b = a + J, *c = b + J;
    for (int l = 0; l < n; l++) {
        const float *p = P + cells[l] * 3L;
        const double b0 = a[0][l], b1 = b[1][l], b2 = c[2][l], o1 = a[1][l], o2 = a[2][l], o3 = b[2][l], all = 2 * o1 * o2 * o3;
        const double q[3] = { b0 - p[0] - (o1 * o1 * b2 - all + o2 * o2 * b1) / (b1 * b2 - o3 * o3), b1 - p[1] - (o1 * o1 * b2 - all + o3 * o3 * b0) / (b0 * b2 - o2 * o2),
                              b2 - p[2] - (o2 * o2 * b1 - all + o3 * o3 * b0) / (b0 * b1 - o1 * o1) };
        for (int k = 0; k < 3; k++) s[l * 3 + k] = (float)(1 / q[k]);
    }
}
typedef struct { const Sums *g; const float *P; int R; const int *cells; float *s; long n; } Near;
static void near_(void *w_, long from, long to)
{
    const Near *w = w_;
    const int W = 2 * w->R + 1, many = W * W, J = many * 3;
    int order[81], k = 0;
    for (int a = 0; a < many; a++) if (a != many / 2) order[k++] = a;
    order[k] = many / 2;                                                        /* the cell itself last */
    float *A = room((size_t)J * J * 16);
    for (long at = from; at < to; at += 16) {
        int cells[16];
        const int n = to - at < 16 ? (int)(to - at) : 16;
        for (int l = 0; l < 16; l++) cells[l] = w->cells[at + (l < n ? l : 0)];
        table(w->g, w->P, cells, w->R, order, A);
        take_out((v16 *)A, J, 3);
        alone((const v16 *)A, J, w->P, cells, w->s + at * 3, n);
    }
    free(A);
}
/* window() (R = 1) and exact() (R = 3) of pixels.py: how far off each number of n cells may be, if the cells up to R away are as unsure as P says and the others are known */
void nearby(const Sums *g, long n, const int *cells, int R, const float *P, float *s)
{
    Near w = { g, P, R, cells, s, n };
    share(near_, &w, n, R > 1 ? 16 : 4096);
}

/* together() of pixels.py: how the errors of a cell go with those of the 5 x 5 round it, the mean over n cells.  like (5, 5, 3, 3) */
typedef struct { const Sums *g; const float *P; const int *cells; double *sum; long n; } Like;
static void like_(void *w_, long from, long to)
{
    enum { J = 75 };
    const Like *w = w_;
    int order[25];
    double sum[J * 3] = { 0 };
    for (int a = 0; a < 25; a++) order[a] = a;
    float *A = room((size_t)J * J * 16), *I = room((size_t)J * J * 16);
    for (long at = from; at < to; at += 16) {
        int cells[16];
        const int n = to - at < 16 ? (int)(to - at) : 16;
        for (int l = 0; l < 16; l++) cells[l] = w->cells[at + (l < n ? l : 0)];
        table(w->g, w->P, cells, 2, order, A);
        /* A = U' D U; then the inverse of U, and from it the inverse of A */
        v16 *a = (v16 *)A, *u = (v16 *)I, d[J];
        take_out(a, J, 0);
        for (int j = 0; j < J; j++) d[j] = 1.f / a[j * J + j];
        for (int i = J - 1; i >= 0; i--) for (int j = i; j < J; j++) {
            v16 t = { 0 };
            if (i == j) { for (int l = 0; l < 16; l++) t[l] = 1; u[i * J + j] = t; continue; }
            for (int k = i + 1; k <= j; k++) t -= a[i * J + k] * u[k * J + j];
            u[i * J + j] = t * d[i];
        }
        v16 own[J], S[J][3];
        for (int i = 0; i < J; i++) {
            v16 t = { 0 };
            for (int k = i; k < J; k++) t += u[i * J + k] * u[i * J + k] * d[k];
            own[i] = t;
            for (int c = 0; c < 3; c++) {
                const int j = 36 + c;
                v16 s = { 0 };
                for (int k = i > j ? i : j; k < J; k++) s += u[i * J + k] * u[j * J + k] * d[k];
                S[i][c] = s;
            }
        }
        for (int i = 0; i < J; i++) for (int c = 0; c < 3; c++) for (int l = 0; l < n; l++) sum[i * 3 + c] += S[i][c][l] / sqrtf(own[i][l] * own[36 + c][l]);
    }
    pthread_mutex_lock(&lock);
    for (int i = 0; i < J * 3; i++) w->sum[i] += sum[i];
    pthread_mutex_unlock(&lock);
    free(A), free(I);
}
void alike(const Sums *g, long n, const int *cells, const float *P, double *like)
{
    double sum[225] = { 0 };
    Like w = { g, P, cells, sum, n };
    share(like_, &w, n, 64);
    for (int a = 0; a < 25; a++) for (int c = 0; c < 3; c++) for (int d = 0; d < 3; d++) like[(a * 3 + d) * 3 + c] = sum[(a * 3 + c) * 3 + d] / n;
}

/* ---------------------------------------------------------------------------------------------- how likely each level is */
/* chances() of pixels.py, sixteen cells at a time, less what they have in common: d (M).  c: the answers, s: how far they may be off, squared, times scale; at: where each level's answers
   sit, each: how far they spread; prior (M) or 0: what is known besides. -> the logarithm of the sum */
static inline v16 levels(int M, v16 c, v16 s, const float *at, const float *each, const float *lone, const v16 *prior, int tail, v16 *d)
{
    v16 top = all16(-1e30f), sum = { 0 };
    const v16 one = 1.f / s;
    for (int j = 0; j < M; j++) {
        const v16 o = c - at[j];
        v16 x = -o * o * one * each[j];                                         /* each: here 1 / it */
        if (tail) {                                                             /* a few answers are off by much more than the rest: ln(e^(x/2) + .03 e^(x/16) / 8^.5) */
            const v16 a = x * .5f, b = x * .0625f - 4.5462786f, hi = pick(a > b, a, b), lo = pick(a > b, b, a);
            x = hi + log16(1.f + exp16(lo - hi));
        }
        else x = x * .5f;
        x = x - lone[j];
        if (prior) x += prior[j];
        d[j] = x;
        top = pick(x > top, x, top);
    }
    for (int j = 0; j < M; j++) sum += exp16(d[j] - top);
    return top + log16(sum);
}
typedef struct { int M, tail; const float *c, *s, *at, *each, *lone, *level; const double *prior; double scale; double *mu, *va; float *p; float *out; int bits, step; const double *own; long n; const int *side; } Say;
static void say_(void *w_, long from, long to)
{
    const Say *w = w_;
    const int M = w->M;
    for (long i = from; i < to; i += 16) {
        const int n = to - i < 16 ? (int)(to - i) : 16;
        v16 c = { 0 }, s = { 0 }, d[16], prior[16];
        for (int l = 0; l < 16; l++) { const long k = i + (l < n ? l : 0); c[l] = w->c[k], s[l] = w->s[k]; if (w->prior) for (int j = 0; j < M; j++) prior[j][l] = (float)w->prior[k * M + j]; }
        const v16 all = levels(M, c, s * (float)w->scale, w->at, w->each, w->lone, w->prior ? prior : 0, w->tail, d);
        if (w->p) {
            v16 mu = { 0 }, sq = { 0 };
            for (int j = 0; j < M; j++) {
                const v16 p = exp16(d[j] - all);
                mu += p * w->level[j], sq += p * (w->level[j] * w->level[j]);
                for (int l = 0; l < n; l++) w->p[(i + l) * M + j] = p[l];
            }
            for (int l = 0; l < n; l++) w->mu[i + l] = mu[l], w->va[i + l] = sq[l] - mu[l] * mu[l];
        }
        if (w->out) for (int q = 0; q < w->bits; q++) {                         /* soft guesses at each bit */
            v16 top[2] = { all16(-1e30f), all16(-1e30f) }, sum[2] = { { 0 }, { 0 } };
            for (int j = 0; j < M; j++) { const int b = w->side[j * w->bits + q]; top[b] = pick(d[j] > top[b], d[j], top[b]); }
            for (int j = 0; j < M; j++) { const int b = w->side[j * w->bits + q]; sum[b] += exp16(d[j] - top[b]); }
            const v16 x = top[0] + log16(sum[0]) - top[1] - log16(sum[1]);
            for (int l = 0; l < n; l++) w->out[(i + l) * w->bits + q] = x[l];
        }
    }
}
/* n cells, one colour, M levels -> how likely each level is, p (n, M), the level to be expected, mu, and how unsure it is, squared, va: what pass_on() of pixels.py asks of chances();
   or, with out, soft guesses at each bit (n, bits): what its out() asks. side (M, bits): the bits of each level.  each, lone: for each level 1 / its spread, and half the logarithm of its spread */
void likely(long n, int M, const float *c, const float *s, double scale, const float *at, const float *each, const float *lone, int tail, const double *prior, const float *level, float *p, double *mu, double *va,
            int bits, const int *side, float *out)
{
    Say w = { M, tail, c, s, at, each, lone, level, prior, scale, mu, va, p, out, bits, 0, 0, n, side };
    share(say_, &w, n, 8192);
}
/* the mean logarithm of how likely the true level is, for each of `many` ways to trust the answers more or less: the last part of tune() */
void trusted(long n, int M, const float *c, const float *s, const int *sym, const float *at, const float *each, const float *lone, int many, const double *scale, double *good)
{
    for (int t = 0; t < many; t++) {
        double sum = 0;
        for (long i = 0; i < n; i += 16) {
            const int m = n - i < 16 ? (int)(n - i) : 16;
            v16 a = { 0 }, b = { 0 }, d[16];
            for (int l = 0; l < 16; l++) a[l] = c[i + (l < m ? l : 0)], b[l] = s[i + (l < m ? l : 0)];
            const v16 all = levels(M, a, b * (float)scale[t], at, each, lone, 0, 1, d);
            for (int l = 0; l < m; l++) sum += d[sym[i + l]][l] - all[l];
        }
        good[t] = sum / n;
    }
}

/* ---------------------------------------------------------------------------------------------- smaller things */
/* Guess() of ../final/read.py: how the answers y sit round each of M levels, `rounds` times over.  mu, va: from where, and what comes out */
void mixture(long n, const float *y, int M, double *mu, double *va, int rounds)
{
    for (int r = 0; r < rounds; r++) {
        float at[16], each[16], lone[16];
        double s[16] = { 0 }, a[16] = { 0 }, b[16] = { 0 }, all = 0;
        for (int j = 0; j < M; j++) at[j] = (float)mu[j], each[j] = (float)(1 / va[j]), lone[j] = (float)(.5 * log(va[j]));
        for (long i = 0; i < n; i += 256) {
            v16 sj[16], aj[16], bj[16];
            memset(sj, 0, sizeof sj), memset(aj, 0, sizeof aj), memset(bj, 0, sizeof bj);
            for (long k = i; k < i + 256 && k < n; k += 16) {
                v16 c, d[16], one = all16(1);
                for (int l = 0; l < 16; l++) c[l] = k + l < n ? y[k + l] : 0, one[l] = k + l < n;
                const v16 top = levels(M, c, all16(1), at, each, lone, 0, 0, d);
                for (int j = 0; j < M; j++) { const v16 p = exp16(d[j] - top) * one, o = c - at[j]; sj[j] += p, aj[j] += p * o, bj[j] += p * o * o; }
            }
            for (int j = 0; j < M; j++) s[j] += sum16(sj[j]), a[j] += sum16(aj[j]), b[j] += sum16(bj[j]);
        }
        for (int j = 0; j < M; j++) {
            s[j] += 1e-9;
            const double o = a[j] / s[j];                                       /* how far the new middle is from the old one */
            mu[j] = at[j] + o, va[j] = b[j] / s[j] - o * o, all += va[j] / M;
        }
        for (int j = 0; j < M; j++) va[j] = .7 * va[j] + .3 * all;
    }
}

/* the root of S = V w V', V max(w, 0)^.5 V', for each of n 3 x 3 matrices that are their own mirror but for the sign of the imaginary part, times the numbers e.
   S (n, 3, 3, 2), e (n, 3, 2): real and imaginary parts.  A step of errors() in pixels.py */
static double step2(double a, double b, double fa, double fb) { return a > 0 && b > 0 ? 1 / (fa + fb) : a <= 0 && b <= 0 ? 0 : (fa - fb) / (a - b); }
void rooted(long n, const double *S, double *e)
{
    for (long k = 0; k < n; k++, S += 18, e += 6) {
        const double a = S[0], b = S[8], c = S[16], xr = S[2], xi = S[3], yr = S[4], yi = S[5], zr = S[10], zi = S[11];       /* 01, 02, 12 */
        const double off = xr * xr + xi * xi + yr * yr + yi * yi + zr * zr + zi * zi, q = (a + b + c) / 3;
        const double p = sqrt(((a - q) * (a - q) + (b - q) * (b - q) + (c - q) * (c - q) + 2 * off) / 6);
        double w[3] = { q, q, q }, f[3];
        if (p > 1e-12 * fabs(q)) {
            const double A = (a - q) / p, B_ = (b - q) / p, C = (c - q) / p, s = 1 / p;
            const double xzr = xr * zr - xi * zi, xzi = xr * zi + xi * zr;              /* 01 12 */
            double det = A * B_ * C + 2 * (xzr * yr + xzi * yi) * s * s * s - (A * (zr * zr + zi * zi) + B_ * (yr * yr + yi * yi) + C * (xr * xr + xi * xi)) * s * s;
            det /= 2;
            const double t = acos(det < -1 ? -1 : det > 1 ? 1 : det) / 3;
            w[0] = q + 2 * p * cos(t), w[2] = q + 2 * p * cos(t + 2.0943951023931953), w[1] = 3 * q - w[0] - w[2];
        }
        for (int j = 0; j < 3; j++) f[j] = w[j] > 0 ? sqrt(w[j]) : 0;
        const double d1 = step2(w[0], w[1], f[0], f[1]), d12 = step2(w[1], w[2], f[1], f[2]), gap = w[0] - w[2];
        const double d2 = w[2] > 0 ? -1 / ((f[0] + f[1]) * (f[1] + f[2]) * (f[0] + f[2])) : gap > 1e-9 * fabs(w[0]) ? (d1 - d12) / gap : 0;
        /* f(S) e = f0 e + (S - w0) (d1 e + d2 (S - w1) e) */
#define TIMES(u, m, r) { r[0] = (a - (m)) * u[0] + xr * u[2] - xi * u[3] + yr * u[4] - yi * u[5], r[1] = (a - (m)) * u[1] + xr * u[3] + xi * u[2] + yr * u[5] + yi * u[4], \
        r[2] = xr * u[0] + xi * u[1] + (b - (m)) * u[2] + zr * u[4] - zi * u[5], r[3] = xr * u[1] - xi * u[0] + (b - (m)) * u[3] + zr * u[5] + zi * u[4], \
        r[4] = yr * u[0] + yi * u[1] + zr * u[2] + zi * u[3] + (c - (m)) * u[4], r[5] = yr * u[1] - yi * u[0] + zr * u[3] - zi * u[2] + (c - (m)) * u[5]; }
        double g[6], h[6];
        TIMES(e, w[1], g);
        for (int j = 0; j < 6; j++) g[j] = d1 * e[j] + d2 * g[j];
        TIMES(g, w[0], h);
        for (int j = 0; j < 6; j++) e[j] = f[0] * e[j] + h[j];
    }
}

/* the sums of the 24 cells round each one by how far off they are, five kinds; what lies outside is 0.  x (SIDE, SIDE, 3) -> out (SIDE SIDE, 5, 3): RINGS of ../trust/judge.py */
void rings(const double *x, float *out)
{
    enum { S = SIDE + 4 };
    static const signed char kind[3][3] = { { -1, 0, 2 }, { 0, 1, 3 }, { 2, 3, 4 } };
    float *a = calloc((size_t)S * S * 3, sizeof(float));
    for (int i = 0; i < SIDE; i++) for (int j = 0; j < SIDE * 3; j++) a[((i + 2) * S + 2) * 3 + j] = (float)x[i * SIDE * 3 + j];
    memset(out, 0, sizeof(float) * SIDE * SIDE * 15);
    for (int i = 0; i < SIDE; i++) for (int j = 0; j < SIDE; j++, out += 15) for (int d = -2; d <= 2; d++) for (int e = -2; e <= 2; e++) if (d || e) {
        const float *b = a + ((i + 2 + d) * S + j + 2 + e) * 3;
        float *o = out + kind[abs(d)][abs(e)] * 3;
        o[0] += b[0], o[1] += b[1], o[2] += b[2];
    }
    free(a);
}

/* carried() of rounds.py, the mean */
double hints(long n, const float *add)
{
    double all = 0;
    for (long i = 0; i < n; i += 256) {
        v16 s = { 0 };
        for (long k = i; k < i + 256 && k < n; k += 16) {
            v16 a;
            if (k + 16 <= n) a = *(const v16 *)(add + k); else for (int l = 0; l < 16; l++) a[l] = k + l < n ? add[k + l] : 1e30f;
            a = pick(a < 0.f, -a, a), a = pick(a > 40.f, all16(40.f), a);
            const v16 e = exp16(-a), p = 1.f / (1.f + e);
            s += pick(a > 39.f, all16(0), log16(1.f + e) + (1.f - p) * a);      /* p ln(1 + e^-a) + (1 - p) ln(1 + e^a) */
        }
        all += sum16(s);
    }
    return 1 - all / n / 0.6931471805599453;
}

/* pass_on() of pixels.py for one colour, behind likely(): what the answers c (n; off by s, squared) say of the cells `on` goes into x, v (n, 3) and p, and into pi, tau (n, 3) of all */
void passed(long n, int M, const float *c, const float *s, double scale, const float *p, const float *off, const double *mu, const double *va, const unsigned char *on, double times, double least, double much,
            float *P, double *x, double *v, double *pi, double *tau)
{
    for (long k = 0; k < n; k++) {
        const double w = va[k] > 1e-7 ? va[k] : 1e-7, a = 1 / (s[k] * scale), b = 1 / w - a, q = b < least ? least : b > 1e4 ? 1e4 : b;
        float e = 0;
        for (int l = 0; l < M; l++) e += p[k * M + l] * off[l];
        if (on[k]) {
            x[k * 3] = mu[k], v[k * 3] = w * times;
            for (int l = 0; l < M; l++) P[k * M + l] = p[k * M + l];
        }
        pi[k * 3] += much * (q - pi[k * 3]);
        tau[k * 3] += much * (mu[k] * (a + q) - (c[k] - e) * a - tau[k * 3]);
    }
}

/* ---------------------------------------------------------------------------------------------- what a screen shows that blends the cells: screen() of pixels.c, both kinds of it at once */
#define PADC 10
#define CC (SIDE + 2 * PADC)
#define TOP 8192
typedef struct { float m, v, told; float p[16], q[16]; } Seen;                      /* a cell: what is blended, middle and spread; the spread of its level; how likely each level is, and what the slope is made of */
static void a_cell(int M, const float *lev, const float *num, const float *p, Seen *s)
{
    float q[16], all = 0, a = 0, b = 0, c = 0, d = 0, e = 0, f = 0;
    for (int k = 0; k < M; k++) q[k] = p[k] + .02f * ((k ? p[k - 1] : 0) + (k < M - 1 ? p[k + 1] : 0)), all += q[k];                  /* never quite sure: doubt() */
    for (int k = 0; k < M; k++) q[k] /= all, a += p[k] * num[k], b += p[k] * num[k] * num[k], c += q[k] * lev[k], d += q[k] * lev[k] * lev[k], e += p[k] * lev[k], f += p[k] * lev[k] * lev[k];
    const float v = fmaxf(d - c * c, 1e-6f);
    s->m = a, s->v = fmaxf(b - a * a, 0), s->told = fmaxf(f - e * e, 0);
    for (int k = 0; k < 16; k++) s->p[k] = k < M ? p[k] : 0, s->q[k] = k < M ? q[k] * (lev[k] - c) / v : 0;
}
static inline v16 curve16(const float *t, v16 u)
{
    u = (u + .25f) * (TOP / 1.5f);
    u = pick(u < 0.f, all16(0), u), u = pick(u > TOP - 1.001f, all16(TOP - 1.001f), u);
    const i16 i = __builtin_convertvector(u, i16);
#if defined(__AVX512F__)
    const v16 a = (v16)_mm512_i32gather_ps((__m512i)i, t, 4), b = (v16)_mm512_i32gather_ps((__m512i)i, t + 1, 4);
#else
    v16 a, b;
    for (int k = 0; k < 16; k++) a[k] = t[i[k]], b[k] = t[i[k] + 1];
#endif
    return a + (u - __builtin_convertvector(i, v16)) * (b - a);
}
typedef struct {
    int M, H, L, S, c, y0, y1, x0, x1;                  /* levels, real pixels each way, cells that one touches, a row in memory, which colour, and which real pixels are wanted */
    const float *lev, *num, *t, *wd, *wa, *off, *dice;  /* off (CC, CC, 3): how far off the guesses may be; dice (rows, columns wanted, 3) */
    const int *fd, *fa, *sure;                          /* sure (CC, CC): which line of `known` a cell has whose level is known, or -1 */
    const Seen *cells, *known;
    float *X, *E;                                       /* (H, H, 3) with the known cells known: what is shown, and how far off that may be */
    half *mean, *rest, *slope;                          /* as Planes: with the known cells as unsure as the others */
} Drawn;
static inline void one_real(const Drawn *w, int y, int x, const Seen *const *at, float *mean, float *rest, float *s)
{
    const int L = w->L, n = L * L;
    float k_[64], u = 0, v = 0, most = -1, first = 0, second = 0, told = 0;
    int big = 0;
    for (int i = 0; i < L; i++) for (int j = 0; j < L; j++) {
        const int k = i * L + j;
        const float a = k_[k] = w->wd[y * L + i] * w->wa[x * L + j], b = a * a * (at[k]->v + 1e-6f);
        u += a * at[k]->m, v += a * a * at[k]->v;
        if (b > most) most = b, big = k;
    }
    const v16 num = *(const v16 *)w->num;
    for (int k = 0; k < n; k++) {
        s[k] = 0;
        if (fabsf(k_[k]) < .004f && k != big) continue;
        const float sd = sqrtf(3 * fmaxf(v - k_[k] * k_[k] * at[k]->v, 0));
        const v16 z = u - k_[k] * at[k]->m + k_[k] * num, a = curve16(w->t, z), b = curve16(w->t, z - sd), c = curve16(w->t, z + sd), g = a * (2 / 3.f) + (b + c) * (1 / 6.f);
        if (fabsf(k_[k]) >= .004f) s[k] = sum16(*(const v16 *)at[k]->q * g);
        if (k == big && fabsf(k_[k]) >= .004f) first = sum16(*(const v16 *)at[k]->p * g), second = sum16(*(const v16 *)at[k]->p * (a * a * (2 / 3.f) + (b * b + c * c) * (1 / 6.f)));
        told += s[k] * s[k] * at[k]->told;
    }
    *mean = first, *rest = fmaxf(second - first * first - told, 0);
}
static void drawn_(void *w_, long from, long to)
{
    const Drawn *w = w_;
    const int L = w->L, n = L * L;
    const size_t each = (size_t)w->H * w->S, wide = w->x1 - w->x0;
    for (int x = w->x0 + (int)from; x < w->x0 + to; x += 16) for (int y = w->y0; y < w->y1; y++) for (int xx = x; xx < w->x0 + to && xx < x + 16; xx++) {
        const Seen *at[64];
        float s[64], m, r, e;
        int some = 0;
        for (int i = 0; i < L; i++) for (int j = 0; j < L; j++) {
            const long k = (long)(w->fd[y] + i) * CC + w->fa[xx] + j;
            const int q = w->sure[k];
            at[i * L + j] = q < 0 ? w->cells + k : w->known + q, some |= q >= 0;
        }
        one_real(w, y, xx, at, &m, &r, s);
        e = sqrtf(r) * w->dice[((y - w->y0) * wide + xx - w->x0) * 3 + w->c];
        for (int i = 0; i < L; i++) for (int j = 0; j < L; j++) e += s[i * L + j] * w->off[((long)(w->fd[y] + i) * CC + w->fa[xx] + j) * 3 + w->c];
        w->X[((long)y * w->H + xx) * 3 + w->c] = m, w->E[((long)y * w->H + xx) * 3 + w->c] = e;
        if (some) {
            for (int i = 0; i < L; i++) for (int j = 0; j < L; j++) at[i * L + j] = w->cells + (long)(w->fd[y] + i) * CC + w->fa[xx] + j;
            one_real(w, y, xx, at, &m, &r, s);
        }
        const size_t to_ = w->c * each + (size_t)xx * w->S + y;
        w->mean[to_] = (half)m, w->rest[to_] = (half)r;
        for (int k = 0; k < n; k++) w->slope[k * 3 * each + to_] = (half)s[k];
    }
}
/* one colour c.  p (SIDE x SIDE, M): how likely each level is; sure (CC, CC) and truth: the known cells and their levels */
void drawn(int c, int M, int H, int L, int S, const int *want, const float *lev, const float *num, const float *t, const int *fd, const float *wd, const int *fa, const float *wa, const float *p,
           const int *sure, int many, const int *truth, const float *off, const float *dice, float *X, float *E, half *mean, half *rest, half *slope)
{
    Seen *cells = large(sizeof(Seen) * (CC * CC + (size_t)many)), *known = cells + CC * CC;
    float lev16[16] = { 0 }, num16[16] = { 0 }, white[16] = { 0 };
    memcpy(lev16, lev, sizeof(float) * M), memcpy(num16, num, sizeof(float) * M);
    white[M - 1] = 1;
    a_cell(M, lev16, num16, white, cells);
    for (int i = 0; i < CC; i++) for (int j = 0; j < CC; j++) {
        Seen *o = cells + i * CC + j;
        if (i >= PADC && j >= PADC && i < CC - PADC && j < CC - PADC) a_cell(M, lev16, num16, p + ((long)(i - PADC) * SIDE + j - PADC) * M, o);
        else if (i || j) *o = *cells;
    }
    for (int k = 0; k < many; k++) {
        float one[16] = { 0 };
        one[truth[k]] = 1;
        a_cell(M, lev16, num16, one, known + k);
    }
    Drawn w = { M, H, L, S, c, want[0], want[1], want[2], want[3], lev16, num16, t, wd, wa, off, dice, fd, fa, sure, cells, known, X, E, mean, rest, slope };
    share(drawn_, &w, want[3] - want[2], 32);
    free(cells);
}
