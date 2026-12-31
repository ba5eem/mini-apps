/* A page that may not be touched, right behind every array of 4 KB and more (FENCE=before: right in front of it).  Whoever steps over the edge ends by signal 11, whatever instruction it was.
   -fsanitize=address does not see the masked loads and stores and the gathers of 512 bits that photo.c and cells.c use on this processor; this does.
     cc -O2 -shared -fPIC fence.c -o fence.so -lpthread;   LD_PRELOAD=./fence.so python3 ../read.py photo
   The end is met to the byte if the size can be divided by 4, else to 15 bytes. */
#define _GNU_SOURCE
#include <errno.h>
#include <pthread.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/mman.h>
#include <unistd.h>
extern void *__libc_malloc(size_t), *__libc_calloc(size_t, size_t), *__libc_realloc(void *, size_t), *__libc_memalign(size_t, size_t);
extern void __libc_free(void *);
enum { MANY = 1 << 18, PAGE = 4096 };
static struct { char *p, *base; size_t size, all; } kept[MANY];              /* p: 0 never used, 1 used before */
static pthread_mutex_t lock = PTHREAD_MUTEX_INITIALIZER;
static int before = -1;
static long made;
static size_t at(const void *p) { return ((uintptr_t)p >> 4) * 0x9E3779B97F4A7C15ull >> 46; }
static void *fenced(size_t size, size_t align)
{
    if (before < 0) { const char *e = getenv("FENCE"); before = e && !strcmp(e, "before"); }
    const size_t body = (size + PAGE - 1) / PAGE * PAGE, all = body + 2 * PAGE;
    char *base = mmap(0, all, PROT_NONE, MAP_PRIVATE | MAP_ANONYMOUS | MAP_NORESERVE, -1, 0);
    if (base == MAP_FAILED) return 0;
    if (mprotect(base + PAGE, body, PROT_READ | PROT_WRITE)) { munmap(base, all); return 0; }
    size_t a = align ? align : size % 16 == 0 ? 16 : size % 8 == 0 ? 8 : size % 4 == 0 ? 4 : 16;
    char *p = before ? base + PAGE : base + PAGE + (body - size) / a * a;
    pthread_mutex_lock(&lock);
    size_t k = at(p) % MANY;
    while ((uintptr_t)kept[k].p > 1) k = (k + 1) % MANY;
    kept[k].p = p, kept[k].base = base, kept[k].size = size, kept[k].all = all, made++;
    pthread_mutex_unlock(&lock);
    return p;
}
static long find(void *p)
{
    size_t k = at(p) % MANY;
    for (; kept[k].p; k = (k + 1) % MANY) if (kept[k].p == p) return (long)k;
    return -1;
}
void *malloc(size_t n) { void *p = n >= PAGE ? fenced(n, 0) : 0; return p ? p : __libc_malloc(n); }
void *calloc(size_t a, size_t b) { size_t n; if (__builtin_mul_overflow(a, b, &n)) return 0; void *p = n >= PAGE ? fenced(n, 0) : 0; return p ? p : __libc_calloc(a, b); }
void free(void *p)
{
    if (!p) return;
    pthread_mutex_lock(&lock);
    const long k = find(p);
    char *base = 0; size_t all = 0;
    if (k >= 0) base = kept[k].base, all = kept[k].all, kept[k].p = (char *)1;
    pthread_mutex_unlock(&lock);
    if (base) munmap(base, all); else __libc_free(p);
}
void *realloc(void *p, size_t n)
{
    if (!p) return malloc(n);
    pthread_mutex_lock(&lock);
    const long k = find(p);
    const size_t had = k >= 0 ? kept[k].size : 0;
    pthread_mutex_unlock(&lock);
    if (k < 0) return __libc_realloc(p, n);
    void *q = malloc(n);
    if (q) memcpy(q, p, had < n ? had : n), free(p);
    return q;
}
void *memalign(size_t a, size_t n) { void *p = n >= PAGE && a <= PAGE ? fenced(n, a) : 0; return p ? p : __libc_memalign(a, n); }
void *aligned_alloc(size_t a, size_t n) { return memalign(a, n); }
int posix_memalign(void **o, size_t a, size_t n) { return (*o = memalign(a, n)) ? 0 : ENOMEM; }
size_t malloc_usable_size(void *p)
{
    if (!p) return 0;
    pthread_mutex_lock(&lock);
    const long k = find(p);
    const size_t n = k >= 0 ? kept[k].size : 0;
    pthread_mutex_unlock(&lock);
    return n ? n : ((size_t *)p)[-1] / 16 * 16 - 8;
}
__attribute__((destructor)) static void say(void) { fprintf(stderr, "fence: %ld arrays with a page nobody may touch %s them\n", made, before == 1 ? "in front of" : "behind"); }
