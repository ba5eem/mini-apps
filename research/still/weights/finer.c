/* The weights of the cells round each pixel, when they change over the picture in many ways.  Called from finer.py.  Same results as its Python, quicker.
   n pixels in the order of the cells they lie in (home); V cells each way; F bumps; Q terms of place.  P: the terms at each pixel (n, Q).
   T, firstT: the bumps, at most 4 in a row not 0.  W: (1 + Q, down F, 3 colours, across F).  h: (n, down V, across V, 3 colours). */
#include <stdlib.h>
#include <string.h>

void weigh(long n, int V, int F, int Q, const int *home, const short *ku, const short *kv, const float *P, const float *T, const int *firstT, const float *W, float *h)
{
    const int all = F * 3 * F;
    float *w = malloc(sizeof(float) * all);
    for (long i = 0; i < n; i++) {
        if (i == 0 || home[i] != home[i - 1]) {                         /* the terms hardly change inside a cell */
            memcpy(w, W, sizeof(float) * all);
            for (int q = 0; q < Q; q++) {
                const float f = P[i * Q + q], *from = W + (long)(q + 1) * all;
                for (int k = 0; k < all; k++) w[k] += f * from[k];
            }
        }
        for (int r = 0; r < V; r++, h += V * 3) {
            const int s = kv[i * V + r];
            const float *b = T + (long)s * F + firstT[s], *x = w + firstT[s] * 3 * F;
            float row[96];
            for (int k = 0; k < 3 * F; k++) row[k] = b[0] * x[k] + b[1] * x[k + 3 * F] + b[2] * x[k + 6 * F] + b[3] * x[k + 9 * F];
            for (int q = 0; q < V; q++) {
                const int s2 = ku[i * V + q];
                const float *a = T + (long)s2 * F + firstT[s2];
                for (int c = 0; c < 3; c++) {
                    const float *y = row + c * F + firstT[s2];
                    h[q * 3 + c] = a[0] * y[0] + a[1] * y[1] + a[2] * y[2] + a[3] * y[3];
                }
            }
        }
    }
    free(w);
}
