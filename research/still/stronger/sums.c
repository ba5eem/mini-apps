/* The error-correcting code's messages, one pass after another.  A part of decoder.py.
   Sixteen sums are worked on at once; they lie far apart in the chain of running totals.  The totals are brought up to date after each sixteen, so what one
   sum has found helps the next one in the same pass.  The rule is the exact one of ../final/read.py. */
#include <math.h>
#define W 16

static inline void phi(const float *restrict x, float *restrict y) {              /* -log tanh(x/2), its own inverse */
#pragma omp simd
    for (int i = 0; i < W; i++) {
        float a = x[i], e = expf(-a), d = a < .03f ? a * (1 - a * (.5f - a * (1.f / 6))) : 1 - e;
        float far = 2 * e * (1 + e * e * (1.f / 3 + e * e * (1.f / 5 + e * e * (1.f / 7)))), near = logf((1 + e) / d);
        y[i] = a > 2.f ? far : near;
    }
}

/* var[blocks][deg][W]: which bit; a bit number n is an empty place and always sure.  llr, total: n + 1.  back[blocks][deg][W]. */
void run(long blocks, int deg, const int *restrict var, float *restrict total, float *restrict back, int passes) {
    for (int t = 0; t < passes; t++)
        for (long b = 0; b < blocks; b++) {
            const int *v = var + b * deg * W;
            float *bk = back + b * deg * W, to[deg][W], p[deg][W], sum[W] = {0};
            int neg[deg][W], odd[W] = {0};
            for (int j = 0; j < deg; j++) {
#pragma omp simd
                for (int i = 0; i < W; i++) {
                    float x = total[v[j * W + i]] - bk[j * W + i], a = fabsf(x);
                    to[j][i] = x;
                    neg[j][i] = x < 0;
                    p[j][i] = a < 1e-4f ? 1e-4f : a > 24.f ? 24.f : a;
                }
                phi(p[j], p[j]);
#pragma omp simd
                for (int i = 0; i < W; i++) sum[i] += p[j][i], odd[i] ^= neg[j][i];
            }
            for (int j = 0; j < deg; j++) {
                float r[W], o[W];
#pragma omp simd
                for (int i = 0; i < W; i++) { float q = sum[i] - p[j][i]; r[i] = q < 1e-6f ? 1e-6f : q > 12.f ? 12.f : q; }
                phi(r, o);
#pragma omp simd
                for (int i = 0; i < W; i++) o[i] = (odd[i] ^ neg[j][i]) ? -o[i] : o[i];
                for (int i = 0; i < W; i++) { total[v[j * W + i]] += o[i] - bk[j * W + i]; bk[j * W + i] = o[i]; }
            }
        }
}

/* how many sums do not come out even */
long odd(long blocks, int deg, const int *restrict var, const float *restrict total) {
    long bad = 0;
    for (long b = 0; b < blocks; b++) {
        int s[W] = {0};
        for (int j = 0; j < deg; j++)
            for (int i = 0; i < W; i++) s[i] ^= total[var[(b * deg + j) * W + i]] < 0;
        for (int i = 0; i < W; i++) bad += s[i];
    }
    return bad;
}
