/* The messages of the code z100 (../stronger/lightcode.py), with what is regular about it put to use: ../stronger/sums.c does the same sums for any code.
   The data bits come in groups of Z, and bit j of a group sits `step` sums further along than bit j - 1.  So the sums fall into `step` sorts of Z each, and all Z sums of a sort look the
   same: from each group they touch they take all Z bits, one bit each, only turned round by some places.  Z sums are done at once, memory is read in a row, and no list says which bit is where.
   No two sums of a sort share a bit, so the totals can be brought up to date after each sort, as sums.c does after each sixteen. */
#include "../quick/sixteen.h"
#define MOST 24                                         /* places in a sum: more than any has */
#define ROOM 512                                        /* bits in a group, at most */

typedef struct { int groups, Z, step; const int *first, *group, *turn; } Light;        /* first (step + 1): where the places of each sort begin; group, turn: of each place */

/* the Z bits that sort a's sums take at one place, and the way back.  Place 0 is the running total itself, place 1 the one before it, the rest are data. */
static inline void take(const Light *l, int a, int place, const float *data, const float *total, float *to)
{
    const int Z = l->Z;
    if (place == 0) { memcpy(to, total + (long)a * Z, sizeof(float) * Z); return; }
    if (place == 1) {
        if (a) { memcpy(to, total + (long)(a - 1) * Z, sizeof(float) * Z); return; }
        to[0] = 1e6f, memcpy(to + 1, total + (long)(l->step - 1) * Z, sizeof(float) * (Z - 1));                 /* before the first sum there is nothing */
        return;
    }
    const int e = l->first[a] + place - 2, t = l->turn[e];
    const float *from = data + (long)l->group[e] * Z;
    memcpy(to, from + Z - t, sizeof(float) * t), memcpy(to + t, from, sizeof(float) * (Z - t));
}
static inline void add_to(float *restrict to, const float *restrict more, int n) { for (int k = 0; k < n; k++) to[k] += more[k]; }
static inline void give(const Light *l, int a, int place, float *data, float *total, const float *more)
{
    const int Z = l->Z;
    if (place == 0) { add_to(total + (long)a * Z, more, Z); return; }
    if (place == 1) { if (a) add_to(total + (long)(a - 1) * Z, more, Z); else add_to(total + (long)(l->step - 1) * Z, more + 1, Z - 1); return; }
    const int e = l->first[a] + place - 2, t = l->turn[e];
    float *to = data + (long)l->group[e] * Z;
    add_to(to + Z - t, more, t), add_to(to, more + t, Z - t);
}
/* everything that the sums have said is added to what is thought of each bit */
void light_total(const Light *l, const float *back, float *data, float *total)
{
    for (int a = 0; a < l->step; a++) for (int p = 0; p < l->first[a + 1] - l->first[a] + 2; p++, back += l->Z) give(l, a, p, data, total, back);
}
/* data (groups Z), total (step, Z): what is thought of every bit, more than 0 if it is rather a 0; back (places of all sorts, Z): what each sum last said to each of its bits.
   The rule is the exact one of sums.c, worked out in another way.  Let u = e^-|x| for what is thought of a bit.  Of two bits together it is (u + v) / (1 + u v), so of many it is n / d with
   n' = n + d u, d' = d + n u, and nothing has to be divided until the end.  From the front and from the back, that gives for each bit what all others say, with one e^ and one ln. */
void light_run(const Light *l, float *data, float *total, float *back, int passes)
{
    const int Z = l->Z, P = PAD(Z);
    float to[MOST][ROOM] __attribute__((aligned(64))), more[ROOM] __attribute__((aligned(64)));
    const i16 top = (i16){ 0 } + (int)0x80000000;
    memset(to, 0, sizeof to), memset(more, 0, sizeof more);
    for (int t = 0; t < passes; t++) {
        float *bk = back;
        for (int a = 0; a < l->step; a++) {
            const int deg = l->first[a + 1] - l->first[a] + 2;
            for (int j = 0; j < deg; j++) {
                float *x = to[j];
                const float *b = bk + (long)j * Z;
                take(l, a, j, data, total, x);
                for (int k = 0; k < Z; k++) x[k] -= b[k];
            }
            for (int k = 0; k < P; k += 16) {
                v16 u[MOST], n[MOST + 1], d[MOST + 1], bn = { 0 }, bd = all16(1);
                i16 sign = { 0 };
                n[0] = bn, d[0] = bd;
                for (int j = 0; j < deg; j++) {
                    const i16 v = *(const i16 *)(to[j] + k);
                    v16 x = (v16)(v & ~top);
                    sign ^= v & top;
                    x = pick(x > 24.f, all16(24), x), u[j] = exp16(-pick(x < 1e-4f, all16(1e-4f), x));
                    n[j + 1] = n[j] + d[j] * u[j], d[j + 1] = d[j] + n[j] * u[j];
                }
                for (int j = deg - 1; j >= 0; j--) {
                    const v16 all = n[j] * bd + d[j] * bn, one = d[j] * bd + n[j] * bn, y = log16(one / all), v = bn + bd * u[j];
                    bd = bd + bn * u[j], bn = v;
                    *(v16 *)(to[j] + k) = (v16)((i16)pick(y > 14.5f, all16(14.5f), y) ^ sign ^ (*(const i16 *)(to[j] + k) & top));
                }
            }
            for (int j = 0; j < deg; j++) {
                float *b = bk + (long)j * Z;
                for (int k = 0; k < Z; k++) more[k] = to[j][k] - b[k], b[k] = to[j][k];
                give(l, a, j, data, total, more);
            }
            bk += (long)deg * Z;
        }
    }
}
/* how many sums do not come out even */
long light_odd(const Light *l, const float *data, const float *total)
{
    const int Z = l->Z;
    long bad = 0;
    float x[ROOM];
    int s[ROOM];
    for (int a = 0; a < l->step; a++) {
        memset(s, 0, sizeof(int) * Z);
        for (int j = 0; j < l->first[a + 1] - l->first[a] + 2; j++) { take(l, a, j, data, total, x); for (int k = 0; k < Z; k++) s[k] ^= x[k] < 0; }
        for (int k = 0; k < Z; k++) bad += s[k];
    }
    return bad;
}
