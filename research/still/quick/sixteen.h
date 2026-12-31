/* Sixteen numbers of 32 bits at a time, in the way gcc and clang write it for every processor, and what the three files here share. */
#include <math.h>
#include <pthread.h>
#include <stdlib.h>
#include <string.h>
#include <sys/mman.h>
typedef float v16 __attribute__((vector_size(64), aligned(4), may_alias));
typedef float v4 __attribute__((vector_size(16), aligned(4), may_alias));
typedef int i16 __attribute__((vector_size(64), aligned(4), may_alias));
#define PAD(n) (((n) + 15) / 16 * 16)
#if defined(__clang__) || __GNUC__ >= 12
#define LANES(a, b, ...) __builtin_shufflevector(a, b, __VA_ARGS__)         /* the numbers of a and b, 0 to 15 and 16 to 31, in this order */
#else
#define LANES(a, b, ...) __builtin_shuffle(a, b, (i16){ __VA_ARGS__ })
#endif
typedef void (*Work)(void *what, long from, long to);
void share(Work f, void *what, long n, long piece);     /* photo.c */

static inline v16 pick(i16 yes, v16 a, v16 b) { return (v16)((yes & (i16)a) | (~yes & (i16)b)); }
static inline v16 all16(float x) { return x - (v16){ 0 }; }
static inline v16 only(v16 a, i16 m) { return (v16)((i16)a & m); }
static inline float sum16(v16 a)
{
    a += LANES(a, a, 8, 9, 10, 11, 12, 13, 14, 15, 0, 1, 2, 3, 4, 5, 6, 7);
    a += LANES(a, a, 4, 5, 6, 7, 0, 1, 2, 3, 4, 5, 6, 7, 0, 1, 2, 3);
    a += LANES(a, a, 2, 3, 0, 1, 2, 3, 0, 1, 2, 3, 0, 1, 2, 3, 0, 1);
    return a[0] + a[1];
}
static inline v16 exp16(v16 x)                          /* e^x to six or seven digits; far below 0 it stays at 1e-38 */
{
    x = pick(x < -87.f, all16(-87.f), x), x = pick(x > 88.f, all16(88.f), x);
    v16 n = x * 1.44269504088896341f;
    const i16 e = __builtin_convertvector(n + pick(n < 0.f, all16(-.5f), all16(.5f)), i16);
    n = __builtin_convertvector(e, v16);
    const v16 r = x - n * .693359375f + n * 2.12194440e-4f;
    const v16 p = 1.f + r * (1.f + r * (.5f + r * (1.6666665459e-1f + r * (4.1665795894e-2f + r * (8.3334519073e-3f + r * (1.3981999e-3f + r * 1.9875691e-4f))))));
    return p * (v16)((e + 127) << 23);
}
static inline v16 log16(v16 x)                          /* ln x for x > 0 */
{
    i16 b = (i16)x, e = (b >> 23) - 127;
    v16 m = (v16)((b & 0x7fffff) | 0x3f800000);
    const i16 big = m > 1.41421356f;
    m = pick(big, m * .5f, m), e = e - big;             /* a true comparison is -1 */
    const v16 f = m - 1.f, s = f / (2.f + f), z = s * s, n = __builtin_convertvector(e, v16);
    return n * .693359375f + (2.f * s * (1.f + z * (.33333333f + z * (.2f + z * (.142857143f + z * (.111111111f + z * .0909090909f))))) - n * 2.12194440e-4f);
}
static inline void *large(size_t bytes)                 /* memory not filled in; a big piece in big pages, so that the processor does not have to look up so many of them */
{
    const size_t page = 2 << 20, all = (bytes + 64 + (bytes >= page ? page : 64) - 1) / (bytes >= page ? page : 64) * (bytes >= page ? page : 64);
    void *a = aligned_alloc(bytes >= page ? page : 64, all);
#ifdef MADV_HUGEPAGE
    if (a && bytes >= page) madvise(a, all, MADV_HUGEPAGE);
#endif
    return a;
}
