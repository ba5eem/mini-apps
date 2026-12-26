/* The error-correcting code's own sums: run() of Correct in ../final/read.py, the exact rule, every check at once in each pass. */
#include "sixteen.h"
static pthread_mutex_t lock = PTHREAD_MUTEX_INITIALIZER;
typedef struct { float all, fresh; } Bit;               /* what is thought of a bit, and what the checks have said of it in this pass: side by side, for they are far apart in memory from one use to the next */
typedef struct { long n; const int *starts, *var; Bit *bits; const float *back; float *now; long *odd; int spread; } Pass;

static inline v16 clip(v16 x, float lo, float hi) { x = pick(x < lo, all16(lo), x); return pick(x > hi, all16(hi), x); }
static inline v16 phi(v16 x)                            /* -ln tanh(x / 2) */
{
    const v16 e = exp16(-x), much = -log16(pick(x < .1f, .5f * x * (1.f - x * x * .083333333f), (1.f - e) / (1.f + e)));      /* close to 0 and far out differences would be lost */
    return pick(x > 5.f, 2.f * e * (1.f + e * e * .33333333f), much);
}
static void pass_(void *w_, long from, long to)
{
    const Pass *w = w_;
    enum { MOST = 4096 };
    float t[MOST + 16] __attribute__((aligned(64))), rest[MOST + 16] __attribute__((aligned(64))), *own = w->spread ? calloc(w->n, sizeof(float)) : 0;
    int neg[MOST + 16] __attribute__((aligned(64)));
    Bit *bits = w->bits;
    long odd = 0;
    for (long c = from; c < to;) {
        long d = c + 1;
        const long at = w->starts[c];
        while (d < to && w->starts[d + 1] - at <= MOST) d++;
        const int n = (int)(w->starts[d] - at);
        const int *var = w->var + at;
        const float *back = w->back + at;
        float *now = w->now + at;
        for (int e = 0; e < n; e++) { const float a = bits[var[e]].all; t[e] = a - back[e], neg[e] = a < 0; }
        for (long k = c; k < d; k++) { int s = 0; for (int e = (int)(w->starts[k] - at); e < w->starts[k + 1] - at; e++) s ^= neg[e]; odd += s; }        /* did the pass before leave this check whole? */
        for (int e = 0; e < n; e++) neg[e] = t[e] < 0 ? (int)0x80000000 : 0, t[e] = fabsf(t[e]);
        for (int e = n; e < PAD(n); e++) t[e] = 1;
        for (int e = 0; e < n; e += 16) *(v16 *)(t + e) = phi(clip(*(const v16 *)(t + e), 1e-4f, 24));
        for (; c < d; c++) {
            const int a = (int)(w->starts[c] - at), b = (int)(w->starts[c + 1] - at);
            float sum = 0;
            int sign = 0;
            for (int e = a; e < b; e++) sum += t[e], sign ^= neg[e];
            for (int e = a; e < b; e++) rest[e] = sum - t[e], neg[e] ^= sign;
        }
        for (int e = n; e < PAD(n); e++) rest[e] = 1;
        for (int e = 0; e < n; e += 16) *(v16 *)(rest + e) = (v16)((i16)phi(clip(*(const v16 *)(rest + e), 1e-7f, 12)) ^ *(const i16 *)(neg + e));
        if (own) for (int e = 0; e < n; e++) now[e] = rest[e], own[var[e]] += rest[e];
        else for (int e = 0; e < n; e++) now[e] = rest[e], bits[var[e]].fresh += rest[e];
    }
    pthread_mutex_lock(&lock);
    if (own) for (long i = 0; i < w->n; i++) bits[i].fresh += own[i];
    *w->odd += odd;
    pthread_mutex_unlock(&lock);
    free(own);
}
static void odd_(void *w_, long from, long to)
{
    const Pass *w = w_;
    long odd = 0;
    for (long c = from; c < to; c++) { int s = 0; for (int e = w->starts[c]; e < w->starts[c + 1]; e++) s ^= w->bits[w->var[e]].all < 0; odd += s; }
    pthread_mutex_lock(&lock);
    *w->odd += odd;
    pthread_mutex_unlock(&lock);
}

/* starts (checks + 1): where each check's places begin; var: the bit at each place (n bits); llr: above 0 when 0 is likelier; back: what each check last said to each
   of its bits; add: all of that for each bit.  -> how often it went over them; good: whether all checks hold */
int passes(long n, long checks, const int *starts, const int *var, const float *llr, float *back, float *add, int most, int *good, int hands)
{
    const long piece = hands > 1 ? checks / hands + 1 : checks;
    float *other = large(sizeof(float) * starts[checks]);
    Bit *bits = large(sizeof(Bit) * n);
    long odd = 0;
    int k = 0;
    Pass w = { n, starts, var, bits, back, other, &odd, hands > 1 };
    for (long i = 0; i < n; i++) add[i] = 0;
    for (long e = 0; e < starts[checks]; e++) add[var[e]] += back[e];
    for (long i = 0; i < n; i++) bits[i].all = llr[i] + add[i], bits[i].fresh = 0;
    *good = 0;
    while (k < most) {
        odd = 0;
        share(pass_, &w, checks, piece);
        if (k && !odd) { *good = 1; break; }            /* the pass before had already done it: this one is not wanted */
        w.back = w.now, w.now = w.back == back ? other : back;
        for (long i = 0; i < n; i++) add[i] = bits[i].fresh, bits[i].all = llr[i] + add[i], bits[i].fresh = 0;
        k++;
    }
    if (!*good) odd = 0, share(odd_, &w, checks, piece), *good = !odd;
    if (w.back != back) memcpy(back, w.back, sizeof(float) * starts[checks]);
    free(other), free(bits);
    return k;
}
