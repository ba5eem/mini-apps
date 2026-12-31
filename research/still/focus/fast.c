/* The slow step of field.py, for one processor.  field.py compiles it by itself if there is a compiler, and does the
   same in numpy if there is none.

   For each of n cells: A = sum over q of weight[q] * part[q], plus own on the diagonal (J x J, symmetric).  Gives three
   columns of the inverse of A, those at mid, mid + 1 and mid + 2, and those columns times rhs. */
#include <math.h>
#include <string.h>
void cavity(int n, int J, int Q, int mid, const float *weight, const float *part, const float *own, const float *rhs, float *S, float *mu)
{
    float A[J][J], y[J];
    for (int k = 0; k < n; k++) {
        const float *w = weight + (long)k * Q;
        memset(A, 0, sizeof A);
        for (int q = 0; q < Q; q++) {
            const float *g = part + (long)q * J * J;
            const float a = w[q];
            if (a == 0) continue;
            for (int i = 0; i < J; i++) {
                float *r = A[i];
                const float *s = g + i * J;
                for (int j = i; j < J; j++) r[j] += a * s[j];
            }
        }
        for (int i = 0; i < J; i++) A[i][i] += own[(long)k * J + i];
        for (int j = 0; j < J; j++) {                       /* A = U'U, U above the diagonal; 1/U[j][j] on it */
            float *u = A[j];
            const float d = 1.0f / sqrtf(u[j] > 1e-9f ? u[j] : 1e-9f);
            for (int i = j; i < J; i++) u[i] *= d;
            for (int i = j + 1; i < J; i++) {
                const float a = u[i];
                float *r = A[i];
                for (int m = i; m < J; m++) r[m] -= a * u[m];
            }
            u[j] = d;
        }
        for (int c = 0; c < 3; c++) {
            memset(y, 0, sizeof y);
            y[mid + c] = 1;
            for (int j = mid + c; j < J; j++) {
                y[j] *= A[j][j];
                const float a = y[j], *u = A[j];
                for (int i = j + 1; i < J; i++) y[i] -= a * u[i];
            }
            float t = 0;
            for (int j = J - 1; j >= 0; j--) {
                const float *u = A[j];
                float s = y[j];
                for (int i = j + 1; i < J; i++) s -= u[i] * y[i];
                y[j] = s * u[j];
            }
            for (int j = 0; j < J; j++) {
                S[((long)k * J + j) * 3 + c] = y[j];
                t += y[j] * rhs[(long)k * J + j];
            }
            mu[(long)k * 3 + c] = t;
        }
    }
}
