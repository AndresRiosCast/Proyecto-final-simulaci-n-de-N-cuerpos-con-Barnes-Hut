/* main_threads.c — driver con HILOS (B05, versión pthreads).
 *
 * Portabilidad: usa POSIX `pthread` en Linux/WSL y la API nativa de Windows
 * (`CreateThread`) en MSVC, detrás de un mismo `worker`. Así el MISMO algoritmo
 * se ejecuta en esta máquina (Windows) para obtener mediciones reales, y en
 * Linux con `gcc -pthread` produce el binario pthreads de verdad.
 *
 * Reparto de trabajo sobre las fuerzas (fase dominante):
 *   --schedule static  : cada hilo recibe un rango contiguo [lo,hi) fijo.
 *   --schedule dynamic : se divide en más bloques que hilos; cada hilo toma el
 *                        siguiente bloque de un contador atómico compartido.
 *
 * Uso:
 *   bh_threads --n 20000 --steps 20 --threads 4 --schedule dynamic --mode 0
 *              --mode 1 valida BH vs oráculo O(N^2).
 */
#include "bh.h"
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <math.h>

#ifdef _WIN32
#include <windows.h>
typedef HANDLE th_t;
static double now(void) {
    LARGE_INTEGER f, c;
    QueryPerformanceFrequency(&f);
    QueryPerformanceCounter(&c);
    return (double)c.QuadPart / (double)f.QuadPart;
}
#else
#include <pthread.h>
#include <time.h>
typedef pthread_t th_t;
static double now(void) {
    struct timespec t;
    clock_gettime(CLOCK_MONOTONIC, &t);
    return (double)t.tv_sec + 1e-9 * (double)t.tv_nsec;
}
#endif

typedef struct {
    const Builder *b;
    const double *px, *py, *pz, *mass;
    int n;
    double theta, eps;
    double *ax, *ay, *az;
    /* reparto */
    int dyn;
    int lo, hi;         /* static */
    int *next;          /* dynamic: contador de bloque compartido */
    int nblocks, blocksz;
} Work;

static int take_block(Work *w) {
#ifdef _WIN32
    int v = (int)InterlockedIncrement((volatile LONG *)w->next);
    return v - 1;
#else
    return __sync_fetch_and_add(w->next, 1);
#endif
}

static void worker(Work *w) {
    if (!w->dyn) {
        compute_forces_range(w->b, w->px, w->py, w->pz, w->mass, w->n,
                             w->theta, w->eps, w->lo, w->hi, w->ax, w->ay, w->az);
        return;
    }
    for (;;) {
        int blk = take_block(w);
        if (blk >= w->nblocks) break;
        int lo = blk * w->blocksz;
        int hi = lo + w->blocksz;
        if (hi > w->n) hi = w->n;
        compute_forces_range(w->b, w->px, w->py, w->pz, w->mass, w->n,
                             w->theta, w->eps, lo, hi, w->ax, w->ay, w->az);
    }
}

#ifdef _WIN32
static DWORD WINAPI tramp(LPVOID p) { worker((Work *)p); return 0; }
#else
static void *tramp(void *p) { worker((Work *)p); return NULL; }
#endif

static void parallel_forces(const Builder *b,
                            const double *px, const double *py, const double *pz,
                            const double *mass, int n, double theta, double eps,
                            double *ax, double *ay, double *az,
                            int T, int dyn) {
    Work *works = (Work *)malloc(sizeof(Work) * T);
    th_t *ths = (th_t *)malloc(sizeof(th_t) * T);
    int next = 0;
    int nblocks = T * 4, blocksz = (n + nblocks - 1) / nblocks;
    if (dyn && blocksz < 1) { blocksz = 1; nblocks = n; }

    for (int t = 0; t < T; t++) {
        Work *w = &works[t];
        w->b = b; w->px = px; w->py = py; w->pz = pz; w->mass = mass;
        w->n = n; w->theta = theta; w->eps = eps;
        w->ax = ax; w->ay = ay; w->az = az;
        w->dyn = dyn; w->next = &next;
        w->nblocks = nblocks; w->blocksz = blocksz;
        w->lo = (int)((long long)n * t / T);
        w->hi = (int)((long long)n * (t + 1) / T);
#ifdef _WIN32
        ths[t] = CreateThread(NULL, 0, tramp, w, 0, NULL);
#else
        pthread_create(&ths[t], NULL, tramp, w);
#endif
    }
    for (int t = 0; t < T; t++) {
#ifdef _WIN32
        WaitForSingleObject(ths[t], INFINITE);
        CloseHandle(ths[t]);
#else
        pthread_join(ths[t], NULL);
#endif
    }
    free(works);
    free(ths);
}

int main(int argc, char **argv) {
    Params p;
    p.n = 20000; p.steps = 20; p.threads = 4;
    p.leaf_cap = LEAF_CAP; p.max_depth = MAX_DEPTH;
    p.theta = 0.5; p.eps = 0.02; p.dt = 0.005; p.seed = 1;
    p.dist = 0; p.mode = 0;
    int csv = 0, dyn = 0;
    for (int i = 1; i < argc; i++) {
        if      (!strcmp(argv[i], "--n"))       p.n = atoi(argv[++i]);
        else if (!strcmp(argv[i], "--steps"))   p.steps = atoi(argv[++i]);
        else if (!strcmp(argv[i], "--theta"))   p.theta = atof(argv[++i]);
        else if (!strcmp(argv[i], "--eps"))     p.eps = atof(argv[++i]);
        else if (!strcmp(argv[i], "--dt"))      p.dt = atof(argv[++i]);
        else if (!strcmp(argv[i], "--seed"))    p.seed = (unsigned long long)atoll(argv[++i]);
        else if (!strcmp(argv[i], "--threads")) p.threads = atoi(argv[++i]);
        else if (!strcmp(argv[i], "--leaf"))    p.leaf_cap = atoi(argv[++i]);
        else if (!strcmp(argv[i], "--dist"))    p.dist = atoi(argv[++i]);
        else if (!strcmp(argv[i], "--mode"))    p.mode = atoi(argv[++i]);
        else if (!strcmp(argv[i], "--schedule")) { dyn = !strcmp(argv[++i], "dynamic"); }
        else if (!strcmp(argv[i], "--csv"))     csv = 1;
    }
    if (p.threads < 1) p.threads = 1;

    int n = p.n;
    double *px = malloc(sizeof(double)*n), *py = malloc(sizeof(double)*n), *pz = malloc(sizeof(double)*n);
    double *vx = malloc(sizeof(double)*n), *vy = malloc(sizeof(double)*n), *vz = malloc(sizeof(double)*n);
    double *ax = malloc(sizeof(double)*n), *ay = malloc(sizeof(double)*n), *az = malloc(sizeof(double)*n);
    double *mass = malloc(sizeof(double)*n);
    generar(&p, px, py, pz, vx, vy, vz, mass);

    if (p.mode == 1) {
        Builder t;
        double t0 = now();
        build_tree(&t, px, py, pz, mass, n, p.leaf_cap, p.max_depth);
        double t_build = now() - t0;
        double *dx = malloc(sizeof(double)*n), *dy = malloc(sizeof(double)*n), *dz = malloc(sizeof(double)*n);
        t0 = now();
        parallel_forces(&t, px, py, pz, mass, n, p.theta, p.eps, ax, ay, az, p.threads, dyn);
        double t_par = now() - t0;
        direct_forces(px, py, pz, mass, n, p.eps, dx, dy, dz);
        double err = rel_error(ax, ay, az, dx, dy, dz, n);
        printf("validacion: N=%d threads=%d dyn=%d nodos=%d\n", n, p.threads, dyn, t.n_nodes);
        printf("  error_rel_fuerza = %.3e\n", err);
        printf("  t_build=%.4fs t_par=%.4fs\n", t_build, t_par);
        if (csv) printf("CSV,validate,%d,%d,%d,%.3e,%.4f,%.4f\n", n, p.threads, dyn, err, t_build, t_par);
        builder_free(&t);
        free(px);free(py);free(pz);free(vx);free(vy);free(vz);
        free(ax);free(ay);free(az);free(mass);free(dx);free(dy);free(dz);
        return 0;
    }

    Builder tree;
    double t_build = 0.0, t_force = 0.0, e0 = 0.0, e1 = 0.0;
    double t0 = now();
    build_tree(&tree, px, py, pz, mass, n, p.leaf_cap, p.max_depth);
    t_build += now() - t0;
    if (n <= 4000) e0 = total_energy(px, py, pz, vx, vy, vz, mass, n, p.eps);

    t0 = now();
    parallel_forces(&tree, px, py, pz, mass, n, p.theta, p.eps, ax, ay, az, p.threads, dyn);
    t_force += now() - t0;

    double tw0 = now();
    for (int step = 0; step < p.steps; step++) {
        leapfrog_kick(vx, vy, vz, ax, ay, az, n, p.dt);
        leapfrog_drift(px, py, pz, vx, vy, vz, n, p.dt);
        double tb = now(); builder_free(&tree);
        build_tree(&tree, px, py, pz, mass, n, p.leaf_cap, p.max_depth);
        t_build += now() - tb;
        double tf = now();
        parallel_forces(&tree, px, py, pz, mass, n, p.theta, p.eps, ax, ay, az, p.threads, dyn);
        t_force += now() - tf;
        leapfrog_kick(vx, vy, vz, ax, ay, az, n, p.dt);
    }
    double t_wall = now() - tw0;
    double t_integ = t_wall - t_force - t_build;
    if (t_integ < 0.0) t_integ = 0.0;

    if (n <= 4000) {
        e1 = total_energy(px, py, pz, vx, vy, vz, mass, n, p.eps);
        printf("energia: E0=%.6e E1=%.6e deriva_rel=%.3e\n", e0, e1, fabs((e1-e0)/(e0!=0?e0:1.0)));
    }
    double tot = t_build + t_force + t_integ; if (tot <= 0.0) tot = 1.0;
    printf("N=%d threads=%d nodes=%d sched=%s dist=%d steps=%d\n",
           n, p.threads, tree.n_nodes, dyn ? "dynamic" : "static", p.dist, p.steps);
    printf("t_build=%.4fs t_force=%.4fs t_integ=%.4fs t_wall=%.4fs\n", t_build, t_force, t_integ, t_wall);
    printf("fase: build=%.1f%% force=%.1f%% integ=%.1f%%\n",
           100.0*t_build/tot, 100.0*t_force/tot, 100.0*t_integ/tot);
    if (csv) printf("CSV,run,%d,%d,%d,%.4f,%.4f,%.4f,%.4f,%d\n",
                    n, p.threads, dyn, t_build, t_force, t_integ, t_wall, tree.n_nodes);

    builder_free(&tree);
    free(px);free(py);free(pz);free(vx);free(vy);free(vz);
    free(ax);free(ay);free(az);free(mass);
    return 0;
}
