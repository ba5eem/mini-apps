/* A decoder written for the check, by the plain textbook way: every sum speaks, then every bit adds up what it heard.  Called from own-code.py. */
#include <math.h>
#include <string.h>
static void phi(long n, const float *restrict x, float *restrict y)       /* log((1 + e^-x) / (1 - e^-x)), its own inverse */
{
    for (long i = 0; i < n; i++) { float a = x[i]; a = a < 1e-4f ? 1e-4f : a > 25.f ? 25.f : a; const float e = expf(-a); y[i] = a > 10.f ? 2.f * e : logf((1.f + e) / (1.f - e)); }
}
/* edges in the order of the sums: sum s has the edges start[s] .. start[s + 1].  llr > 0: the bit is more likely 0.  add: what the sums tell each bit.  -> how many sums do not come out even */
long pass(long sums, long bits, long edges, const long *start, const int *bit, const float *llr, float *restrict say, float *restrict add, float *restrict buf, float *restrict p)
{
    for (long e = 0; e < edges; e++) buf[e] = llr[bit[e]] + add[bit[e]] - say[e];
    for (long e = 0; e < edges; e++) say[e] = fabsf(buf[e]);
    phi(edges, say, p);
    for (long s = 0; s < sums; s++) {
        double all = 0; int odd = 0;
        for (long e = start[s]; e < start[s + 1]; e++) { all += p[e]; odd ^= buf[e] < 0; }
        for (long e = start[s]; e < start[s + 1]; e++) { p[e] = all - p[e]; if (odd) buf[e] = -buf[e]; }
    }
    phi(edges, p, say);
    for (long e = 0; e < edges; e++) say[e] = buf[e] < 0 ? -say[e] : say[e];
    memset(add, 0, sizeof(float) * bits);
    for (long e = 0; e < edges; e++) add[bit[e]] += say[e];
    long bad = 0;
    for (long s = 0; s < sums; s++) { int odd = 0; for (long e = start[s]; e < start[s + 1]; e++) odd ^= (llr[bit[e]] + add[bit[e]]) < 0; bad += odd; }
    return bad;
}
