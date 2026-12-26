/* ../quick/cells.c, taken in whole, and the same steps for the finer weights of ../weights/finer.py: weights that change over the picture by fourteen terms, not six, and pixels that have been
   moved a little by a map.  swift.py says whose place each function takes. */
#include "../quick/cells.c"
#define TERMS 15                                        /* the 1 and place() of finer.py */
#define SLACK 112                                       /* so many steps of the tables, of which 1000 are a cell, may a pixel lie outside the one it belongs to */
#define KINDS 64
#define ONE (STEPS / 5)

typedef struct { Class c; const short *tu, *tv; } Fine; /* c.W (TERMS, C, F across, 48) and c.rest (TERMS, C); how far each pixel is off the middle of its own cell or real pixel, as it has been moved, in steps */

static inline void legendre(double t, double *L) { L[0] = 1, L[1] = t, L[2] = 1.5 * t * t - .5, L[3] = 2.5 * t * t * t - 1.5 * t, L[4] = (35 * t * t * t * t - 30 * t * t + 3) / 8; }
static const int ACROSS[TERMS] = { 0, 1, 0, 2, 1, 0, 3, 2, 1, 0, 4, 3, 2, 1, 0 }, DOWN[TERMS] = { 0, 0, 1, 0, 1, 2, 0, 1, 2, 3, 0, 1, 2, 3, 4 };         /* which two of them each term is made of */
static inline void place(double u, double v, float P[TERMS])
{
    double A[5], B[5];
    legendre((u - SIDE / 2.) / (SIDE / 2.), A), legendre((v - SIDE / 2.) / (SIDE / 2.), B);
    for (int t = 0; t < TERMS; t++) P[t] = (float)(A[ACROSS[t]] * B[DOWN[t]]);
}
static void middle15(const Class *c, long home, float P[TERMS])                    /* the terms in the middle of the block of cells that `home` is in */
{
    const int wide = SIDE + 2 * EDGE;
    place(home % wide / BLOCK * BLOCK + BLOCK / 2 - EDGE, home / wide / BLOCK * BLOCK + BLOCK / 2 - EDGE, P);
}
static void here15(const Class *c, const float P[TERMS], float *w)
{
    const long all = (long)c->C * F * 3;
    const v16 *from = (const v16 *)c->W;
    v16 *to = (v16 *)w;
    for (long k = 0; k < all; k++) {
        v16 s = from[k];
#pragma GCC unroll 14
        for (int t = 1; t < TERMS; t++) s += P[t] * from[t * all + k];
        to[k] = s;
    }
}
static inline int kept_in(double x) { return x < 0 ? 0 : x > STEPS ? STEPS : (int)x; }
/* how far off the cells, or real pixels, round a pixel are, from how far off its own is */
static inline void spread_out(int t, double s, int V, short *k) { for (int r = 0; r < V; r++) k[r] = (short)kept_in(rint(t - (r - V / 2) / s * ONE + STEPS / 2)); }

/* The bumps for every step that a pixel can be off, for V places in a row, with 0 past the last: a[t] (4, 16).  For cells one v16 is a row of five cells with three colours each (three times the
   same bump, and a 0), for a screen it is V real pixels down.  kinds: which bumps the V places see; for cells the weights are laid out once for each block and kind, if a pixel of that kind comes. */
static inline v16 taken(v16 w, i16 at)                  /* the numbers at[0], at[1], .. of w */
{
#if defined(__AVX512F__)
    return (v16)_mm512_permutexvar_ps((__m512i)at, (__m512)w);
#elif defined(__GNUC__) && !defined(__clang__)
    return __builtin_shuffle(w, at);
#else
    v16 o;
    for (int r = 0; r < 16; r++) o[r] = w[at[r] & 15];
    return o;
#endif
}
typedef struct { int V, kinds, mid, screen, first[KINDS][16]; i16 down[KINDS]; unsigned char *id; float (*a)[4][16]; } Table;
static Table *table_of(const Class *c)
{
    const int V = c->V, screen = c->seat != 0, mid = (int)ceil(.5 / c->s * ONE) + 1 + SLACK, n = 2 * mid + 1;
    if (V > MOSTV || (!screen && V != 5)) return 0;
    Table *f = large(sizeof(Table) + 64 + sizeof(float) * n * 64 + n);
    f->a = (void *)(((size_t)(f + 1) + 63) / 64 * 64), f->id = (unsigned char *)(f->a + n), f->V = V, f->mid = mid, f->kinds = 0, f->screen = screen;
    memset(f->a, 0, sizeof(float) * n * 64);
    for (int t = 0; t < n; t++) {
        int now[16] = { 0 }, k = 0;
        short at[16];
        spread_out(t - mid, c->s, V, at);
        for (int r = 0; r < V; r++) {
            now[r] = c->fT[at[r]];
            for (int e = 0; e < 4; e++) for (int p = 0; p < (screen ? 1 : 3); p++) f->a[t][e][screen ? r : r * 3 + p] = c->T[(long)at[r] * F + now[r] + e];
        }
        while (k < f->kinds && memcmp(f->first[k], now, sizeof now)) k++;
        if (k == KINDS) { free(f); return 0; }
        if (k == f->kinds) { for (int r = 0; r < 16; r++) f->down[k][r] = now[r]; memcpy(f->first[f->kinds++], now, sizeof now); }
        f->id[t] = (unsigned char)k;
    }
    return f;
}
static inline size_t part_of(const Table *f) { return (size_t)F * 4 * 16; }                     /* the weights of one kind and channel, laid out */
/* The weights `we` of a block of cells -> for one kind, all channels: (C, down, 4, 16).  For cells only: swift.py's finely() hands over those for a screen as (C, across, colour, 16 down), and look_v()
   takes them as they are. */
static void lay(const Table *f, int C, const float *we, int kind, float *L)
{
    const int *first = f->first[kind];
    for (int j = 0; j < C; j++) for (int d = 0; d < F; d++) for (int e = 0; e < 4; e++, L += 16) {
        for (int q = 0; q < 5; q++) { const float *w = we + ((long)(j * F + first[q] + e) * 16 + d) * 3; *(v4 *)(L + q * 3) = *(const v4 *)w; }
        L[15] = 0;
    }
}
/* which rows of what a pixel sees go to which of the five rows of cells: see_all() */
typedef struct { int y0, cy, fits; i16 row[8]; } Rows;
typedef struct { const Table *f; float *we, *L; int C, made[KINDS]; Rows rows[16]; } Laid;
static void laid_begin(Laid *d, const Table *f, int C) { d->f = f, d->C = C, d->we = room((size_t)C * F * 48), d->L = room(f->screen ? 16 : C * f->kinds * part_of(f)); for (int k = 0; k < 16; k++) d->rows[k].y0 = -1; }
static void laid_new(Laid *d, const Class *c, const float P[TERMS]) { here15(c, P, d->we), memset(d->made, 0, sizeof d->made); }
static void laid_end(Laid *d) { free(d->we), free(d->L); }
static inline const float *laid(Laid *d, int kind)
{
    float *L = d->L + kind * d->C * part_of(d->f);
    if (!d->made[kind]) lay(d->f, d->C, d->we, kind, L), d->made[kind] = 1;
    return L;
}
/* weigh5() and weigh_v(), for a pixel that is off by tu, tv: cells (C, 5 rows, 16), a screen (C, V across, 3 colours, 16 down) */
static inline __attribute__((always_inline)) void look5(const Table *f, Laid *d, const int C, int tu, int tv, v16 *h)
{
    const v16 *a = (const v16 *)f->a[tu + f->mid];
    const float (*b)[16] = (const float (*)[16])f->a[tv + f->mid];
    const int *down = f->first[f->id[tv + f->mid]];
    const v16 *w = (const v16 *)laid(d, f->id[tu + f->mid]);
    for (int j = 0; j < C; j++) {
        v16 R[F];
        for (int q = 0; q < F; q++, w += 4) R[q] = a[0] * w[0] + a[1] * w[1] + a[2] * w[2] + a[3] * w[3];
        for (int r = 0; r < 5; r++) h[j * 5 + r] = b[0][r * 3] * R[down[r]] + b[1][r * 3] * R[down[r] + 1] + b[2][r * 3] * R[down[r] + 2] + b[3][r * 3] * R[down[r] + 3];
    }
}
/* First across, for all the bumps down at once, and then down.  The weights of a block, 7 KB, stay close to the processor that way; laid out for each kind they were 300 KB. */
static inline __attribute__((always_inline)) void look_v(const Table *f, Laid *d, const int C, int tu, int tv, v16 *h)
{
    const int V = f->V, *over = f->first[f->id[tu + f->mid]];
    const v16 *b = (const v16 *)f->a[tv + f->mid], *we = (const v16 *)d->we;
    const float (*a)[16] = (const float (*)[16])f->a[tu + f->mid];
    const i16 one = { 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1 }, at0 = f->down[f->id[tv + f->mid]], at1 = at0 + one, at2 = at1 + one, at3 = at2 + one;
    const v16 b0 = b[0], b1 = b[1], b2 = b[2], b3 = b[3];
    for (int j = 0; j < C; j++) for (int q = 0; q < V; q++, h += 3) {
        const v16 *z = we + (j * F + over[q]) * 3;
        const float a0 = a[0][q], a1 = a[1][q], a2 = a[2][q], a3 = a[3][q];
#pragma GCC unroll 3
        for (int p = 0; p < 3; p++) { const v16 x = a0 * z[p] + a1 * z[p + 3] + a2 * z[p + 6] + a3 * z[p + 9]; h[p] = b0 * taken(x, at0) + b1 * taken(x, at1) + b2 * taken(x, at2) + b3 * taken(x, at3); }
    }
}
/* seen_v() of cells.c for all C channels of a pixel at once, so that what the screen shows is fetched once and not C times: h (C, V, 3), o (C, 5).  And only one square of 16 x 16 has to be turned
   for each channel: the rows that go to one row of cells, up to 3, come to lie side by side first.  -> 0 if there are more of them; then nothing has been done. */
static inline __attribute__((always_inline)) int see_all(const Planes *s, Laid *d_, const int V, const int C, long seat, long home, int wide, const v16 *h, v16 *o, int apart, float *put, float *less, float *more)
{
    const int R = V / 2, L = s->L, S = s->S, y0 = (int)(seat / s->H) - R, x0 = (int)(seat % s->H) - R, cy = (int)(home / wide) + s->off - 2, cx = (int)(home % wide) + s->off - 2;
    const size_t each = (size_t)s->H * S;
    Rows *w = d_->rows + (y0 & 15);
    if (w->y0 != y0 || w->cy != cy) {
        int many[5] = { 0 };
        w->y0 = y0, w->cy = cy, w->fits = L <= 8;
        for (int k = 0; k < L && w->fits; k++) {
            for (int r = 0; r < 16; r++) w->row[k][r] = 15;             /* the last one is always 0 */
            memset(many, 0, sizeof many);
            for (int r = 0; r < V; r++) { const int d = s->fd[y0 + r] + k - cy; if (d < 0 || d >= 5) continue; if (many[d] == 3) { w->fits = 0; break; } w->row[k][d * 3 + many[d]++] = r; }
        }
    }
    if (!w->fits) return 0;
    v16 acc[3][8][18], a[3] = { { 0 } }, v[3] = { { 0 } }, P[16], T[16];     /* the last three take what falls outside the five cells */
    for (int q = 0; q < C; q++) memset(acc[q], 0, sizeof(v16) * 18 * L);
    for (int q = 0; q < V; q++) {
        const int e0 = s->fa[x0 + q] - cx;
        int slot[8];
        for (int t = 0; t < L; t++) slot[t] = (unsigned)(e0 + t) < 5 ? (e0 + t) * 3 : 15;
        for (int p = 0; p < 3; p++, h++) {
            const size_t at = p * each + (size_t)(x0 + q) * S + y0;
            const v16 mean = whole16(s->mean + at), rest = whole16(s->rest + at);
            for (int c = 0; c < C; c++) { const v16 x = h[c * 3 * V]; a[c] += x * mean, v[c] += x * x * rest; }
            for (int t = 0; t < L; t++) for (int k = 0; k < L; k++) {
                const v16 slope = whole16(s->slope + (size_t)(k * L + t) * 3 * each + at);
                for (int c = 0; c < C; c++) acc[c][k][slot[t] + p] += h[c * 3 * V] * slope;
            }
        }
    }
    P[15] = (v16){ 0 };
    for (int c = 0; c < C; c++) {
        v16 x = { 0 }, *to = o + c * apart;
        for (int e = 0; e < 15; e++) { P[e] = taken(acc[c][0][e], w->row[0]); for (int k = 1; k < L; k++) P[e] += taken(acc[c][k][e], w->row[k]); }
        turned(P, T);
        for (int d = 0; d < 5; d++) to[d] = T[d * 3] + T[d * 3 + 1] + T[d * 3 + 2], x += to[d] * *(const v16 *)(s->X + (home + (long)(d - 2) * wide - 2) * 3);
        put[c] = sum16(a[c]), more[c] = sum16(v[c]), less[c] = put[c] - sum16(x);
    }
    return 1;
}
/* what lies round a pixel, in the order that look5() and look_v() have: (n, 16) */
static inline __attribute__((always_inline)) void round_it(const Class *c, long i, const float *X, v16 *x)
{
    if (!c->seat) { for (int r = 0; r < 5; r++) x[r] = only(*(const v16 *)(X + (c->home[i] + (long)(r - 2) * c->across - 2) * 3), LAST15); return; }
    const int V = c->V, R = V / 2;
    float to[MOSTV * 3][16] __attribute__((aligned(64)));
    for (int q = 0; q < V * 3; q++) for (int r = V; r < 16; r++) to[q][r] = 0;
    for (int r = 0; r < V; r++) { const float *a = X + (c->seat[i] + (long)(r - R) * c->across - R) * 3; for (int q = 0; q < V * 3; q++) to[q][r] = a[q]; }
    memcpy(x, to, sizeof(float) * V * 3 * 16);
}
static inline long block_of(const Class *c, long home, int wide) { return home / wide / BLOCK * (long)wide + home % wide / BLOCK; }

/* ---------------------------------------------------------------------------------------------- how far off each pixel is, as it has been moved */
/* map: (2, n, n), across and down, in cells, or 0 */
void fine_steps(const Class *c, int n, const double *map, short *tu, short *tv)
{
    for (long i = 0; i < c->n; i++) {
        const float u = c->u[i], v = c->v[i], x = c->seat ? u * (float)c->s + (float)c->over : u, y = c->seat ? v * (float)c->s + (float)c->down : v;
        int a = (int)rint((x - floorf(x) - .5f) / c->s * ONE), b = (int)rint((y - floorf(y) - .5f) / c->s * ONE);
        if (map) {
            const double gu = (u < 0 ? 0 : u > SIDE ? SIDE : u) / SIDE * (n - 1), gv = (v < 0 ? 0 : v > SIDE ? SIDE : v) / SIDE * (n - 1);
            const int j = gu >= n - 1 ? n - 2 : (int)gu, r = gv >= n - 1 ? n - 2 : (int)gv;
            const double fu = gu - j, fv = gv - r;
            int more[2];
            for (int w = 0; w < 2; w++) { const double *g = map + ((long)w * n + r) * n + j; more[w] = (int)rint(((g[0] * (1 - fu) + g[1] * fu) * (1 - fv) + (g[n] * (1 - fu) + g[n + 1] * fu) * fv) * ONE); }
            a += more[0], b += more[1];
        }
        tu[i] = (short)a, tv[i] = (short)b;
    }
}

/* ---------------------------------------------------------------------------------------------- what the weights make of the cells */
typedef struct { const Fine *c; const Table *f; const long *at; const float *X, *E; float *put, *err; int reach; } Guessed15;
static inline __attribute__((always_inline)) void puts15(const Guessed15 *w, Laid *d, const int C, const int screen, long from, long to)
{
    const Class *c = &w->c->c;
    const Table *f = w->f;
    const int n = screen ? c->V * 3 : 5, wide = SIDE + 2 * EDGE, reach = w->reach;
    v16 h[3 * 3 * MOSTV], x[3 * MOSTV], e[3 * MOSTV];
    float P[TERMS];
    long last = -1;
    for (long k = from; k < to; k++) {
        const long i = w->at[k], block = block_of(c, c->home[i], wide);
        const int tu = w->c->tu[i], tv = w->c->tv[i];
        if (block != last) middle15(c, c->home[i], P), laid_new(d, c, P), last = block;
        round_it(c, i, w->X, x);
        if (w->E) round_it(c, i, w->E, e);
        place(c->u[i], c->v[i], P);
        for (int turn = 0; turn < (reach ? 3 : 1); turn++) {            /* as it is; and as it would be a little further on, across and down */
            const int a = tu + (turn == 1 ? reach : 0), b = tv + (turn == 2 ? reach : 0);
            if (screen) look_v(f, d, C, a, b, h); else look5(f, d, C, a, b, h);
            for (int q = 0; q < C; q++) {
                v16 s = { 0 }, o = { 0 };
                for (int r = 0; r < n; r++) s += h[q * n + r] * x[r];
                float all = sum16(s);
                if (turn) { w->err[(k * 2 + turn - 1) * C + q] = (all - w->put[k * C + q]) * ((float)ONE / reach); continue; }
                w->put[k * C + q] = all;
                if (w->E) { for (int r = 0; r < n; r++) o += h[q * n + r] * e[r]; w->err[k * C + q] = sum16(o); }
            }
        }
        for (int q = 0; q < C; q++) { float s = 0; for (int t = 0; t < TERMS; t++) s += P[t] * c->rest[t * C + q]; w->put[k * C + q] += s; }
    }
}
static void guess15_(void *w_, long from, long to)
{
    const Guessed15 *w = w_;
    const int C = w->c->c.C;
    Laid d;
    laid_begin(&d, w->f, C);
    if (w->f->screen) { if (C == 1) puts15(w, &d, 1, 1, from, to); else puts15(w, &d, 3, 1, from, to); }
    else { if (C == 1) puts15(w, &d, 1, 0, from, to); else puts15(w, &d, 3, 0, from, to); }
    laid_end(&d);
}
/* guess() of cells.c.  reach > 0: err is not what E makes, but (n, 2, C) how the picture would change if it were moved, across and down, for each cell of the way.  -> 0 if it cannot be done here */
int fine_guess(const Fine *c, long n, const long *at, const float *X, const float *E, float *put, float *err, int reach)
{
    Table *f = table_of(&c->c);
    if (!f) return 0;
    Guessed15 w = { c, f, at, X, reach ? 0 : E, put, err, reach };
    share(guess15_, &w, n, 8192);
    free(f);
    return 1;
}
/* The sums of places() in finer.py: G (2 n n, 2 n n), T.  left: what is left over (many, C); D: how it goes with a move (many, 2, C); w: what each number counts (many, C). */
void fine_shifts(long many, int C, int n, const float *u, const float *v, const long *at, const float *left, const float *D, const float *w, double *G, double *T)
{
    const int m = n * n;
    float (*sums)[48] = calloc((size_t)m, sizeof *sums);                /* for each square of the map the products of its four corners, for across with across, across with down, down with down */
    for (long k = 0; k < many; k++) {
        const float *d = D + k * 2 * C, *o = left + k * C, *b = w + k * C;
        float s[3] = { 0 }, t[2] = { 0 };
        for (int q = 0; q < C; q++) s[0] += d[q] * d[q] * b[q], s[1] += d[q] * d[C + q] * b[q], s[2] += d[C + q] * d[C + q] * b[q], t[0] += d[q] * o[q] * b[q], t[1] += d[C + q] * o[q] * b[q];
        const float top = n - 1 - 1e-4f, x = u[at[k]] / SIDE * (n - 1), y = v[at[k]] / SIDE * (n - 1), gu = x < 0 ? 0 : x > top ? top : x, gv = y < 0 ? 0 : y > top ? top : y;
        const int j = (int)gu, i = (int)gv, to[4] = { i * n + j, i * n + j + 1, i * n + n + j, i * n + n + j + 1 };
        const float a = gu - j, c = gv - i, much[4] = { (1 - c) * (1 - a), (1 - c) * a, c * (1 - a), c * a };
        float *g = sums[i * n + j];
        for (int e = 0; e < 3; e++) for (int p = 0; p < 4; p++) for (int r = 0; r < 4; r++) g[e * 16 + p * 4 + r] += s[e] * much[p] * much[r];
        for (int p = 0; p < 4; p++) T[to[p]] += t[0] * much[p], T[m + to[p]] += t[1] * much[p];
    }
    for (int i = 0; i < n - 1; i++) for (int j = 0; j < n - 1; j++) {
        const int to[4] = { i * n + j, i * n + j + 1, i * n + n + j, i * n + n + j + 1 };
        const float *g = sums[i * n + j];
        for (int p = 0; p < 4; p++) for (int r = 0; r < 4; r++) {
            const long a = to[p], b = to[r];
            G[a * 2 * m + b] += g[p * 4 + r], G[a * 2 * m + m + b] += g[16 + p * 4 + r], G[(m + a) * 2 * m + b] += g[16 + p * 4 + r], G[(m + a) * 2 * m + m + b] += g[32 + p * 4 + r];
        }
    }
    free(sums);
}

/* ---------------------------------------------------------------------------------------------- adding up the pixels */
typedef struct { const Add *w; const Fine *c; const Table *f; } More;
/* add_block() of cells.c */
static inline __attribute__((always_inline)) void add_block15(const More *o, Laid *d, const int C, const int screen, long r0, long r1, long c0, long c1, float *H, float *A, const i16 *part, float *ring)
{
    enum { MOST = 60 };
    const Add *w = o->w;
    const Class *c = w->c;
    const Table *f = o->f;
    const int wide = w->wide, var_only = !w->sums && !w->G;
    const i16 no = { -1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1, 0 };
    v16 seen[3 * 3 * MOSTV];
    float P[TERMS];
    int made = 0;
    for (long row = r0; row < r1; row++) for (long home = row * wide + c0; home < row * wide + c1; home++) {
        const long i0 = w->first[home], i1 = w->first[home + 1];
        if (i0 >= i1) continue;
        if (!made) middle15(c, home, P), laid_new(d, c, P), made = 1;
        float much[3] = { 1, 1, 1 }, add[3] = { 0 };
        place(c->u[i0], c->v[i0], P);
        for (int q = 0; q < C; q++) {
            if (w->where) much[q] = spot(w->where + q * w->blocks * w->blocks, w->blocks, c->u[i0], c->v[i0]);
            if (w->band) {
                const float a = (c->u[i0] - SIDE / 2.f) / (SIDE / 2.f), b = (c->v[i0] - SIDE / 2.f) / (SIDE / 2.f), r2 = a * a + b * b - .67f, t[7] = { 1, a, b, r2, a * a - b * b, a * b, r2 * r2 - .18f };
                float s = 0;
                for (int k = 0; k < 7; k++) s += t[k] * w->band[k * C + q];
                much[q] *= expf(s);
            }
            for (int t = 0; t < TERMS; t++) add[q] += P[t] * c->rest[t * C + q];
        }
        memset(A, 0, sizeof(float) * 80 * 80);
        v16 z[5] = { { 0 } };
        int m = 0;
        for (long i = i0; i < i1; i++) {
            const float *Y = c->Y + i * C;
            v16 *h = (v16 *)(H + m * 80);
            float by[3], put[3] = { 0 }, less[3] = { 0 }, more[3] = { 0 };
            if (var_only && !screen && C == 3) ;
            else if (!screen) look5(f, d, C, o->c->tu[i], o->c->tv[i], h);
            else {
                look_v(f, d, C, o->c->tu[i], o->c->tv[i], seen);
                if (!see_all(w->planes, d, c->V, C, c->seat[i], home, wide, seen, h, 5, put, less, more))
                    for (int q = 0; q < C; q++) seen_v(w->planes, c->V, c->seat[i], home, wide, seen + q * 3 * c->V, h + q * 5, put + q, less + q, more + q);
            }
            if (!screen && C == 1) {
                v16 x = { 0 };
                for (int r = 0; r < 5; r++) x += h[r] * only(*(const v16 *)(w->X + (home + (long)(r - 2) * wide - 2) * 3), LAST15);
                put[0] = sum16(x);
            }
            const float light = C == 3 ? .25f * Y[0] + .6f * Y[1] + .15f * Y[2] : add[0] + put[0];
            for (int q = 0; q < C; q++) {
                const float va = between(light, w->mid + q * 8, w->f + q * 8) * much[q] + more[q];
                w->var[i * C + q] = va, by[q] = 1 / sqrtf(va);
                h[q * 5 + 4][15] = Y[q] - add[q] - less[q];
            }
            if (var_only) continue;
            if (w->mix && C == 3) for (int a = 2; a >= 0; a--) {
                const float x = w->mix[a * 3] * by[0], y = a > 0 ? w->mix[a * 3 + 1] * by[1] : 0, u = a > 1 ? w->mix[a * 3 + 2] * by[2] : 0;
                for (int r = 0; r < 5; r++) h[a * 5 + r] = h[r] * x + h[5 + r] * y + h[10 + r] * u;
            }
            else for (int q = 0; q < C; q++) for (int r = 0; r < 5; r++) h[q * 5 + r] *= by[q];
            for (int q = 0; q < C; q++) {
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
static void add15_(void *w_, long from, long to)
{
    const More *o = w_;
    const Add *w = o->w;
    const int C = w->c->C, wide = w->wide, screen = o->f->screen;
    float *H = room(60 * 80), *A = room(80 * 80 + 16), *ring = room((size_t)RING * wide * 3 * GW + 16);
    Laid d;
    i16 part[5];
    laid_begin(&d, o->f, C);
    for (int a = 0; a < 5; a++) for (int k = 0; k < 16; k++) part[a][k] = k < (5 - a) * 3 ? -1 : 0;
    for (long band = from; band < to; band++) {
        const long top = (band * 2 + w->turn) * ROWS, end = UP(top + ROWS);
        if (top >= end || w->first[top * wide] == w->first[end * wide]) continue;
        for (long r = top; r < end; r += BLOCK) {
            for (long k = 0; k < wide; k += BLOCK) {
                if (!screen && C == 1) add_block15(o, &d, 1, 0, r, UP(r + BLOCK), k, UP(k + BLOCK), H, A, part, ring);
                else if (!screen) add_block15(o, &d, 3, 0, r, UP(r + BLOCK), k, UP(k + BLOCK), H, A, part, ring);
                else if (C == 1) add_block15(o, &d, 1, 1, r, UP(r + BLOCK), k, UP(k + BLOCK), H, A, part, ring);
                else add_block15(o, &d, 3, 1, r, UP(r + BLOCK), k, UP(k + BLOCK), H, A, part, ring);
            }
            for (long k = r - 2; k < r + BLOCK - 2; k++) done(w, k, ring);
        }
        for (long k = end - 2; k < end + 2; k++) done(w, k, ring);
    }
    laid_end(&d), free(H), free(A), free(ring);
}
/* add_up() of cells.c.  A screen needs its planes.  -> 0 if it cannot be done here */
int fine_add_up(const Fine *c, const Planes *planes, int wide, int blocks, const float *X, const float *mid, const float *f, const float *where, const float *band, const float *mix, float *var, float *G, const Sums *sums, float *z)
{
    Table *t = (c->c.seat != 0) == (planes != 0) ? table_of(&c->c) : 0;
    if (!t) return 0;
    long *first = calloc((size_t)wide * wide + 2, sizeof(long));
    for (long i = 0; i < c->c.n; i++) first[c->c.home[i] + 1]++;
    for (long k = 0; k < (long)wide * wide; k++) first[k + 1] += first[k];
    Add w = { &c->c, 0, planes, wide, c->c.C, blocks, X, mid, f, where, band, mix, var, G, z, sums, first, 0 };
    More o = { &w, c, t };
    for (w.turn = 0; w.turn < 2; w.turn++) share(add15_, &o, (wide + 2 * ROWS - 1) / (2 * ROWS), 1);
    free(t), free(first);
    return 1;
}

/* ---------------------------------------------------------------------------------------------- learning the weights */
/* One line of the lesson of finer.py, rows(), is F (what lies round a pixel, times each bump: 507 numbers), a 1, the 14 terms of place, and each term times B: 81 numbers, F put into the M
   shapes for each of the three colours.  1656 numbers a line, and all their products are asked for.  They hang together, so far fewer have to be added up line by line.  Inside a block of the
   picture (`blocks` each way) the terms of place are taken as the same, and inside a bin of a cell (`bins` each way) the bumps.  Then all of it follows from two kinds of sums:
     R[t]   for each term of place t (and the 1): F times (B, the numbers of the pixel, the 1), times t.  For each bin the products of the V V 3 numbers round a pixel are added up, block after
            block; the terms are products of one across and one down, so a row of blocks is first put into five sums, and those into the fifteen; and then the bumps and shapes are put on;
     L[b]   for each block b: (B, numbers, 1) times itself, line by line.
   Every line is taken with the same terms, bumps and shapes in both, so what comes out is a sum of true squares.  And each stands for the mean of its block or bin, not for the middle of it: then what
   a pixel is off by has nothing to do with what is learnt from, and only adds a little noise.  With the middles, the finest bumps came out 1 to 2 percent too large. */
typedef struct {
    const Fine *c;
    const long *at, *order, *first;
    const float *w, *much, *X, *E, *S;
    int M, blocks, bins, side;                          /* side: bins each way with those that lie past the edges */
    double *R0, *RR;                                    /* F with itself (FF, FF); R (TERMS, FF, row) */
    float *LL;                                          /* (blocks blocks, lines, row) */
    int row;
} Lesson;
enum { LINES = 64, WIDER = 5 };
/* the bumps in the mean over one bin, for the V places in a row: from first[r] on, WIDER of them */
static void mean_bumps(const Class *c, long bin, int bins, int *first, float (*bump)[WIDER])
{
    enum { PARTS = 8 };
    memset(bump, 0, sizeof(float) * c->V * WIDER);
    for (int k = 0; k < PARTS; k++) {
        short at[16];
        spread_out((int)rint(((bin - 1 + (k + .5) / PARTS) / bins - .5) / c->s * ONE), c->s, c->V, at);
        for (int r = 0; r < c->V; r++) {
            if (!k) first[r] = (c->fT[at[r]] < F - WIDER ? c->fT[at[r]] : F - WIDER);
            for (int e = 0; e < 4; e++) { const int to = c->fT[at[r]] + e - first[r]; if (to >= 0 && to < WIDER) bump[r][to] += c->T[(long)at[r] * F + c->fT[at[r]] + e] / PARTS; }
        }
    }
}
/* where the blocks begin, -1 to 1 over the picture: narrower towards its sides, where the terms change fastest */
#ifndef BEND
#define BEND .6
#endif
static inline double begins(int k, int blocks) { const double x = 2. * k / blocks - 1; return (1 - BEND) * x + BEND * sin(x * 1.5707963267948966); }
static void mean_legendre(int k, int blocks, double *L)
{
    const double a = begins(k, blocks), b = begins(k + 1, blocks);
    double one[5];
    memset(L, 0, sizeof(double) * 5);
    for (int j = 0; j < 8; j++) { legendre(a + (b - a) * (j + .5) / 8, one); for (int d = 0; d < 5; d++) L[d] += one[d] / 8; }
}
/* A += the products of lines of n numbers, m of them, upper half: products() of cells.c.  The lines come as columns of 16 (tile, line, 16), so that what is needed together lies together: with the lines
   one after another, 1024 bytes apart, they push each other out of the nearest cache. */
static inline __attribute__((always_inline)) void tile(const int k1, int m, const float *x, const float *y, float *A, int wide)
{
    v16 s[16];
    for (int k = 0; k < k1; k++) s[k] = *(const v16 *)(A + k * wide);
    for (int i = 0; i < m; i++, x += 16, y += 16) {
        const v16 a = *(const v16 *)x;
#pragma GCC unroll 16
        for (int k = 0; k < k1; k++) s[k] += a * y[k];
    }
    for (int k = 0; k < k1; k++) *(v16 *)(A + k * wide) = s[k];
}
static void tiled(int n, int m, const float *x, const float *wx, float *A, int wide)
{
    for (int r = 0; r < n; r += 16) for (int q = r; q < wide; q += 16) {
        if (n - r >= 16) tile(16, m, x + (size_t)q * LINES, wx + (size_t)r * LINES, A + (long)r * wide + q, wide);
        else tile(n - r, m, x + (size_t)q * LINES, wx + (size_t)r * LINES, A + (long)r * wide + q, wide);
    }
}
static inline void in_tiles(const float *one, int wide, int m, float w, float *x, float *wx)
{
    for (int q = 0; q < wide; q += 16) { const v16 a = *(const v16 *)(one + q); *(v16 *)(x + (size_t)q * LINES + m * 16) = a, *(v16 *)(wx + (size_t)q * LINES + m * 16) = w * a; }
}
/* what the places' numbers y (places, 3) are in the shapes B (places, MP v16): s (3 colours, MP) */
static inline __attribute__((always_inline)) void shaped_(const float *y, int places, const v16 *B, const int MP, v16 *s)
{
    v16 a[2][3 * 2] = { { { 0 } } };                    /* two sums each, taken in turn: one would have to wait for itself */
    int e = 0;
    for (; e + 1 < places; e += 2, y += 6, B += 2 * MP) for (int p = 0; p < 3; p++) for (int g = 0; g < MP; g++) a[0][p * MP + g] += y[p] * B[g], a[1][p * MP + g] += y[3 + p] * B[MP + g];
    if (e < places) for (int p = 0; p < 3; p++) for (int g = 0; g < MP; g++) a[0][p * MP + g] += y[p] * B[g];
    for (int k = 0; k < 3 * MP; k++) s[k] = a[0][k] + a[1][k];
}
static void shaped(const float *y, int V, const float *Kb, int M, float *to)
{
    const v16 *B = (const v16 *)Kb;
    const int MP = PAD(M) / 16;
    v16 s[3 * 4] = { { 0 } };
    if (MP == 2) shaped_(y, V * V, B, 2, s);
    else if (MP == 1) shaped_(y, V * V, B, 1, s);
    else for (int e = 0; e < V * V; e++) for (int p = 0; p < 3; p++) for (int g = 0; g < MP; g++) s[p * MP + g] += y[e * 3 + p] * B[e * MP + g];
    for (int p = 0; p < 3; p++) memcpy(to + p * M, s + p * MP, sizeof(float) * M);
}
static void lesson_(void *w_, long from, long to)
{
    const Lesson *l = w_;
    const Class *c = &l->c->c;
    const int V = c->V, C = c->C, R = V / 2, line = V * 3, n = V * V * 3, wide = PAD(n + C + 1), M = l->M, row = l->row, bs = 3 * M, rows = bs + C + 1, blocks = l->blocks, side = l->side;
    const size_t size = (size_t)n * wide;
    float *A = room(size), *U = room(5 * size), *T = room(TERMS * size), *x = room(LINES * (size_t)wide), *wx = room(LINES * (size_t)wide), *b = room(LINES * (size_t)row), *wb = room(LINES * (size_t)row),
          *Kb = room((size_t)V * V * M + 16 + (size_t)V * V * PAD(M)), *J = room((size_t)n * row), *D = room((size_t)F * line * row), *RR = room((size_t)TERMS * FF * row), *LL = room((size_t)blocks * blocks * rows * row),
          *D0 = room((size_t)F * line * wide), *S0 = room((size_t)F * line * F * PAD(line) + 16), *Q = room((size_t)F * line * line * 16), *E1 = room((size_t)FF * line * 16), *H = room((size_t)FF * F * 48), *x1 = room(wide), *b1 = room(row);
    double *R0 = calloc((size_t)FF * FF, sizeof(double)), B5[5];
    for (long bin = from; bin < to; bin++) {
        const long base = bin * blocks * blocks;
        if (l->first[base] == l->first[base + blocks * blocks]) continue;
        int fu[16], fv[16];
        float tu[16][WIDER], tv[16][WIDER];
        mean_bumps(c, bin / side, l->bins, fu, tu), mean_bumps(c, bin % side, l->bins, fv, tv);
        /* the shapes as each of the V x V places sees them: Kb (V, V, M) */
        memset(Kb, 0, sizeof(float) * V * V * PAD(M));
        for (int r = 0; r < V; r++) for (int q = 0; q < V; q++) for (int e = 0; e < WIDER; e++) for (int g = 0; g < WIDER; g++) {
            const int down = fv[r] + e, over = fu[q] + g;
            const float t = tv[r][e] * tu[q][g], *s = l->S + (down * F + over) * M;
            float *k = Kb + (r * V + q) * PAD(M);
            for (int m = 0; m < M; m++) k[m] += t * s[m];
        }
        memset(T, 0, sizeof(float) * TERMS * size);
        for (int by = 0; by < blocks; by++) {
            int any = 0;
            for (int bx = 0; bx < blocks; bx++) {
                const long key = base + by * blocks + bx, k0 = l->first[key], k1 = l->first[key + 1];
                float *L = LL + (size_t)(by * blocks + bx) * rows * row;
                int m = 0;
                if (k0 == k1) continue;
                if (!any++) memset(U, 0, sizeof(float) * 5 * size);
                for (int i = 0; i < n; i++) memset(A + (size_t)i * wide + i / 16 * 16, 0, sizeof(float) * (wide - i / 16 * 16));
                for (long k = k0; k < k1; k++) for (int turn = 0; turn < 2; turn++) {
                    const long j = l->order[k], i = l->at[j], seat = c->seat ? c->seat[i] : c->home[i];
                    const float *from_ = turn ? l->E : l->X, w = turn ? l->much[j] : l->w[j];
                    if (turn && !w) continue;
                    if (!turn && k + 3 < k1) {          /* what comes three pixels on lies far apart, and is asked for early */
                        const long i3 = l->at[l->order[k + 3]], s3 = c->seat ? c->seat[i3] : c->home[i3];
                        for (int r = 0; r < V; r++) __builtin_prefetch(l->X + (s3 + (long)(r - R) * c->across - R) * 3), __builtin_prefetch(l->X + (s3 + (long)(r - R) * c->across + R) * 3);
                    }
                    for (int r = 0; r < V; r++) memcpy(x1 + r * line, from_ + (seat + (long)(r - R) * c->across - R) * 3, sizeof(float) * line);
                    shaped(x1, V, Kb, M, b1);
                    for (int q = 0; q < C; q++) x1[n + q] = b1[bs + q] = turn ? 0 : c->Y[i * C + q];
                    x1[n + C] = b1[bs + C] = turn ? 0 : 1;
                    in_tiles(x1, wide, m, w, x, wx), in_tiles(b1, row, m, w, b, wb);
                    if (++m == LINES) tiled(n, m, x, wx, A, wide), tiled(rows, m, b, wb, L, row), m = 0;
                }
                tiled(n, m, x, wx, A, wide), tiled(rows, m, b, wb, L, row);
                mean_legendre(bx, blocks, B5);
                for (int i = 0; i < n; i++) for (size_t k = (size_t)i * wide + i / 16 * 16; k < (size_t)(i + 1) * wide; k += 16) {
                    const v16 a = *(const v16 *)(A + k);
                    *(v16 *)(U + k) += a;
#pragma GCC unroll 4
                    for (int d = 1; d < 5; d++) *(v16 *)(U + d * size + k) += (float)B5[d] * a;
                }
            }
            if (!any) continue;
            mean_legendre(by, blocks, B5);
            for (int t = 0; t < TERMS; t++) {
                const float *u = U + ACROSS[t] * size, y = (float)B5[DOWN[t]];
                float *o = T + t * size;
                for (int i = 0; i < n; i++) for (size_t k = (size_t)i * wide + i / 16 * 16; k < (size_t)(i + 1) * wide; k += 16) *(v16 *)(o + k) += y * *(const v16 *)(u + k);
            }
        }
        for (int t = 0; t < TERMS; t++) {
            float *a = T + t * size, *to_ = RR + (size_t)t * FF * row;
            for (int i = 0; i < n; i++) for (int j = 0; j < i; j++) a[i * wide + j] = a[j * wide + i];
            /* the shapes on the right side: J (n, colour and shape; numbers; 1) */
            for (int i = 0; i < n; i++) {
                const float *y = a + i * wide;
                shaped(y, V, Kb, M, J + (size_t)i * row);
                for (int q = 0; q <= C; q++) J[(size_t)i * row + bs + q] = y[n + q];
            }
            /* the bumps on the left: down, then across */
            memset(D, 0, sizeof(float) * F * line * row);
            for (int r = 0; r < V; r++) for (int e = 0; e < WIDER; e++) {
                const int g = fv[r] + e;
                const float h = tv[r][e];
                const v16 *s = (const v16 *)(J + (size_t)r * line * row);
                v16 *o = (v16 *)(D + (size_t)g * line * row);
                for (int k = 0; k < line * row / 16; k++) o[k] += h * s[k];
            }
            for (int g = 0; g < F; g++) for (int q = 0; q < V; q++) for (int e = 0; e < WIDER; e++) for (int p = 0; p < 3; p++) {
                const int over = fu[q] + e;
                const float h = tu[q][e];
                const v16 *s = (const v16 *)(D + (size_t)(g * line + q * 3 + p) * row);
                v16 *o = (v16 *)(to_ + (size_t)((g * 3 + p) * F + over) * row);
                for (int k = 0; k < row / 16; k++) o[k] += h * s[k];
            }
        }
        /* F with itself, from the first of the fifteen: as in learn_() of cells.c.  D0 (down, V, colour; V V 3), S0 (down, V, colour; down, V, colour), E1 (F; V, colour; 16 across: down), H (F; across, colour; down) */
        memset(D0, 0, sizeof(float) * F * line * wide), memset(S0, 0, sizeof(float) * F * line * F * PAD(line)), memset(E1, 0, sizeof(float) * FF * line * 16);
        for (int r = 0; r < V; r++) for (int e = 0; e < WIDER; e++) {
            const float h = tv[r][e];
            const v16 *s = (const v16 *)(T + (size_t)r * line * wide);
            v16 *o = (v16 *)(D0 + (size_t)(fv[r] + e) * line * wide);
            for (int k = 0; k < line * wide / 16; k++) o[k] += h * s[k];
        }
        for (int k = 0; k < F * line; k++) for (int r = 0; r < V; r++) for (int e = 0; e < WIDER; e++) {
            const int g = fv[r] + e;
            const float h = tv[r][e], *s = D0 + (size_t)k * wide + r * line;
            float *o = S0 + (size_t)k * F * PAD(line) + g * PAD(line);
            for (int q = 0; q < line; q++) o[q] += h * s[q];
        }
        for (int k = 0; k < F * line; k++) for (int g = 0; g < F; g++) for (int q = 0; q < line; q++) Q[((size_t)k * line + q) * 16 + g] = S0[((size_t)k * F + g) * PAD(line) + q];
        for (int g = 0; g < F; g++) for (int q = 0; q < V; q++) for (int e = 0; e < WIDER; e++) for (int p = 0; p < 3; p++) {
            const int over = fu[q] + e;
            const float h = tu[q][e];
            const v16 *s = (const v16 *)(Q + (size_t)(g * line + q * 3 + p) * line * 16);
            v16 *o = (v16 *)(E1 + (size_t)((g * 3 + p) * F + over) * line * 16);
            for (int k = 0; k < line; k++) o[k] += h * s[k];
        }
        for (int k = 0; k < FF; k++) {
            const v16 *z = (const v16 *)(E1 + (size_t)k * line * 16);
            v16 *o = (v16 *)(H + (size_t)k * F * 48);
            for (int q = 0; q < V; q++) for (int e = 0; e < WIDER; e++) {
                const int over = fu[q] + e;
                const float h = tu[q][e];
                for (int p = 0; p < 3; p++) o[over * 3 + p] += h * z[q * 3 + p];
            }
        }
    }
    for (int k = 0; k < FF; k++) for (int over = 0; over < F; over++) for (int p = 0; p < 3; p++) for (int g = 0; g < F; g++) R0[(size_t)k * FF + (g * 3 + p) * F + over] += H[(size_t)k * F * 48 + (over * 3 + p) * 16 + g];
    pthread_mutex_lock(&lock);
    for (long k = 0; k < (long)FF * FF; k++) l->R0[k] += R0[k];
    for (long k = 0; k < (long)TERMS * FF * row; k++) l->RR[k] += RR[k];
    for (long k = 0; k < (long)blocks * blocks * rows * row; k++) l->LL[k] += LL[k];
    pthread_mutex_unlock(&lock);
    free(A), free(U), free(T), free(x), free(wx), free(b), free(wb), free(Kb), free(J), free(D), free(RR), free(LL), free(D0), free(S0), free(Q), free(E1), free(H), free(R0), free(x1), free(b1);
}
/* The sums of learn() in finer.py: G (all, all) and Y (all, C) for the unknowns F; 1; 14 terms of place; term, colour, shape.  at: the pixels, each counting w; much: how much the made-up errors E
   count (0: not at all for this pixel).  S (F down, F across; M): the shapes. */
void fine_lesson(const Fine *f, long n, const long *at, const float *w, const float *much, const float *X, const float *E, const float *S, int M, int blocks, int bins, int hands_, double *G, double *Y)
{
    const Class *c = &f->c;
    const int C = c->C, side = bins + 2, bs = 3 * M, rows = bs + C + 1, row = PAD(rows), all = FF + TERMS + (TERMS - 1) * bs, B2 = blocks * blocks;
    const long keys = (long)side * side * B2;
    long *first = calloc(keys + 2, sizeof(long)), *order = malloc(sizeof(long) * n);
    int *key = malloc(sizeof(int) * n), *whose = malloc(sizeof(int) * (STEPS + 1));
    for (int k = 0, b = 0; k <= STEPS; k++) { while (b < blocks - 1 && begins(b + 1, blocks) <= 2. * k / STEPS - 1) b++; whose[k] = b; }
    for (long k = 0; k < n; k++) {
        const long i = at[k];
        int bx = whose[kept_in(c->u[i] / SIDE * STEPS)], by = whose[kept_in(c->v[i] / SIDE * STEPS)], dx = (int)floor((f->tu[i] * c->s / ONE + .5) * bins) + 1, dy = (int)floor((f->tv[i] * c->s / ONE + .5) * bins) + 1;
        dx = dx < 0 ? 0 : dx >= side ? side - 1 : dx, dy = dy < 0 ? 0 : dy >= side ? side - 1 : dy;
        key[k] = ((dx * side + dy) * blocks + by) * blocks + bx, first[key[k] + 2]++;
    }
    for (long k = 2; k <= keys + 1; k++) first[k] += first[k - 1];
    for (long k = 0; k < n; k++) order[first[key[k] + 1]++] = k;
    double *R0 = calloc((size_t)FF * FF, sizeof(double)), *RR = calloc((size_t)TERMS * FF * row, sizeof(double)), *I = calloc((size_t)rows * row, sizeof(double));
    float *LL = room((size_t)B2 * rows * row);
    Lesson l = { f, at, order, first, w, much, X, E, S, M, blocks, bins, side, R0, RR, LL, row };
    share(lesson_, &l, (long)side * side, hands_ > 1 ? (side * side + hands_ - 1) / hands_ : side * side);
    free(first), free(order), free(key), free(whose);
    memset(G, 0, sizeof(double) * all * all), memset(Y, 0, sizeof(double) * all * C);
#define AT(t, k) ((k) == bs + C ? FF + (t) : FF + TERMS + ((t) - 1) * bs + (k))        /* the unknown that term t and number k of (B, numbers, 1) stand for */
    for (int i = 0; i < FF; i++) {
        memcpy(G + (size_t)i * all, R0 + (size_t)i * FF, sizeof(double) * FF);
        for (int t = 0; t < TERMS; t++) {
            const double *r = RR + ((size_t)t * FF + i) * row;
            G[(size_t)i * all + AT(t, bs + C)] = r[bs + C];
            if (t) memcpy(G + (size_t)i * all + AT(t, 0), r, sizeof(double) * bs);
            else for (int q = 0; q < C; q++) Y[i * C + q] = r[bs + q];
        }
    }
    for (int t = 0; t < TERMS; t++) for (int t2 = t; t2 < TERMS; t2++) {
        memset(I, 0, sizeof(double) * rows * row);
        for (int b = 0; b < B2; b++) {
            float P[TERMS];
            double A[5], D[5];
            mean_legendre(b % blocks, blocks, A), mean_legendre(b / blocks, blocks, D);
            for (int k = 0; k < TERMS; k++) P[k] = (float)(A[ACROSS[k]] * D[DOWN[k]]);
            const float p = P[t] * P[t2], *s = LL + (size_t)b * rows * row;
            for (int i = 0; i < rows; i++) for (int j = i; j < rows; j++) I[i * row + j] += p * s[i * row + j];
        }
        for (int i = 0; i < rows; i++) for (int j = 0; j < i; j++) I[i * row + j] = I[j * row + i];
        for (int i = 0; i < rows; i++) {
            if ((i < bs && !t) || (i >= bs && i < bs + C)) continue;
            double *g = G + (size_t)AT(t, i) * all;
            for (int j = 0; j < rows; j++) if ((j >= bs || t2) && (j < bs || j == bs + C)) g[AT(t2, j)] = G[(size_t)AT(t2, j) * all + AT(t, i)] = I[i * row + j];
        }
        if (t) continue;                                /* the numbers of the pixels: with the 1 as the first term */
        for (int i = 0; i < rows; i++) if ((i < bs && t2) || i == bs + C) for (int q = 0; q < C; q++) Y[AT(t2, i) * C + q] = I[i * row + bs + q];
    }
    for (int i = 0; i < all; i++) for (int j = 0; j < i; j++) G[(size_t)i * all + j] = G[(size_t)j * all + i];
    free(R0), free(RR), free(I), free(LL);
}

/* ---------------------------------------------------------------------------------------------- what the guesses go wrong by (lean() of finer.py) */
#define KINGS 6                                         /* the cell itself, and the 24 round it by how far off they are: six kinds, three colours */
#define KM (KINGS * 3)
/* for each cell the sums over its six kinds of neighbours: out (N, KM) */
void lean_rings(const float *x, float *out)
{
    static const int kind[6][6] = { { 0, 1, 3 }, { 1, 2, 4 }, { 3, 4, 5 } };
    float *wide = calloc((size_t)(SIDE + 4) * (SIDE + 4) * 3, sizeof(float));
    for (int i = 0; i < SIDE; i++) memcpy(wide + ((i + 2L) * (SIDE + 4) + 2) * 3, x + (long)i * SIDE * 3, sizeof(float) * SIDE * 3);
    memset(out, 0, sizeof(float) * SIDE * SIDE * KM);
    for (int i = 0; i < SIDE; i++) for (int a = -2; a <= 2; a++) for (int b = -2; b <= 2; b++) {
        const float *from = wide + ((i + 2L + a) * (SIDE + 4) + 2 + b) * 3;
        float *to = out + (long)i * SIDE * KM + kind[abs(a)][abs(b)] * 3;
        for (int j = 0; j < SIDE; j++) for (int p = 0; p < 3; p++) to[(long)j * KM + p] += from[j * 3 + p];
    }
    free(wide);
}
static void lines_of(double L[SIDE][5]) { for (int k = 0; k < SIDE; k++) legendre((k + .5 - SIDE / 2.) / (SIDE / 2.), L[k]); }
/* RX, RE (N, KM): the rings of the guesses x and of their errors e; who (N): the cells that take part; both, share (3, 3), alone (3): as there.  G (KM TERMS, KM TERMS), T (KM TERMS, 3) */
void lean_sums(const float *x, const float *e, const float *RX, const float *RE, const unsigned char *who, const double *both, const double *alone, const double *share_, double *G, double *T)
{
    enum { W5 = KM * 5, WP = PAD(W5) };
    double L[SIDE][5];
    float *a = room(64 * WP), *A = room((size_t)W5 * WP), *t = room(3 * WP);
    lines_of(L);
    memset(G, 0, sizeof(double) * KM * TERMS * KM * TERMS), memset(T, 0, sizeof(double) * KM * TERMS * 3);
    for (int i = 0; i < SIDE; i++) {                    /* a row of cells: the terms across are put on cell by cell, those down for the whole row */
        int m = 0, any = 0;
        for (int j = 0; j < SIDE; j++) {
            const long k = (long)i * SIDE + j;
            if (!who[k]) continue;
            if (!any++) memset(A, 0, sizeof(float) * W5 * WP), memset(t, 0, sizeof(float) * 3 * WP);
            float *o = a + m * WP;
            for (int d = 0; d < 5; d++) for (int q = 0; q < KM; q++) o[d * KM + q] = (float)L[j][d] * RX[k * KM + q];
            for (int c = 0; c < 3; c++) {
                float z[KM];
                for (int q = 0; q < KM; q++) z[q] = -(RX[k * KM + q] * x[k * 3 + c] + RE[k * KM + q] * e[k * 3 + c] * (float)both[c * 3 + q % 3]);
                z[c] += (float)alone[c];
                for (int d = 0; d < 5; d++) for (int q = 0; q < KM; q++) t[c * WP + d * KM + q] += (float)(L[j][d] * share_[c * 3 + q % 3]) * z[q];
            }
            if (++m == 64) products(W5, m, a, a, WP, A, WP), m = 0;
        }
        if (!any) continue;
        products(W5, m, a, a, WP, A, WP);
        for (int p = 0; p < W5; p++) for (int q = 0; q < p; q++) A[p * WP + q] = A[q * WP + p];
        for (int s = 0; s < TERMS; s++) {
            for (int q = 0; q < KM; q++) for (int c = 0; c < 3; c++) T[(q * TERMS + s) * 3 + c] += L[i][DOWN[s]] * t[c * WP + ACROSS[s] * KM + q];
            for (int s2 = 0; s2 < TERMS; s2++) {
                const double y = L[i][DOWN[s]] * L[i][DOWN[s2]];
                for (int q = 0; q < KM; q++) { const float *f = A + (ACROSS[s] * KM + q) * WP + ACROSS[s2] * KM; double *g = G + (long)(q * TERMS + s) * KM * TERMS + s2; for (int r = 0; r < KM; r++) g[r * TERMS] += y * f[r]; }
            }
        }
    }
    free(a), free(A), free(t);
}
/* what comes of it: out (N, 3) = RX times each term of place, times g (KM TERMS, 3) */
void lean_out(const float *RX, const float *g, float *out)
{
    double L[SIDE][5];
    lines_of(L);
    for (int i = 0; i < SIDE; i++) {
        float row[5][KM][3] = { { { 0 } } };
        for (int s = 0; s < TERMS; s++) for (int q = 0; q < KM; q++) for (int c = 0; c < 3; c++) row[ACROSS[s]][q][c] += (float)L[i][DOWN[s]] * g[(q * TERMS + s) * 3 + c];
        for (int j = 0; j < SIDE; j++) {
            const float *x = RX + ((long)i * SIDE + j) * KM;
            float s[3] = { 0 };
            for (int d = 0; d < 5; d++) { const float y = (float)L[j][d]; for (int c = 0; c < 3; c++) { float o = 0; for (int q = 0; q < KM; q++) o += x[q] * row[d][q][c]; s[c] += y * o; } }
            memcpy(out + ((long)i * SIDE + j) * 3, s, sizeof s);
        }
    }
}
/* what the real pixels of a screen show of e (cells, cells, 3), `cells` to a row, is added to X (H, H, 3) */
void lean_screen(const Planes *s, int cells, const float *e, float *X)
{
    const int L = s->L, H = s->H, S = s->S;
    const size_t each = (size_t)H * S;
    for (int p = 0; p < 3; p++) for (int x = 0; x < H; x++) for (int k = 0; k < L; k++) for (int t = 0; t < L; t++) {
        const half *slope = s->slope + (size_t)(k * L + t) * 3 * each + p * each + (size_t)x * S;
        const int a = s->fa[x] + t < cells ? s->fa[x] + t : cells - 1;
        float line[16];
        for (int y = 0; y < H; y++) {
            if (y % 16 == 0) *(v16 *)line = whole16(slope + y);
            const int d = s->fd[y] + k < cells ? s->fd[y] + k : cells - 1;
            X[((size_t)y * H + x) * 3 + p] += line[y % 16] * e[((long)d * cells + a) * 3 + p];
        }
    }
}
