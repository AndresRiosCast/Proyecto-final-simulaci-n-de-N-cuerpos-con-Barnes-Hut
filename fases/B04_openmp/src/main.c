/* main.c — driver de la versión C/OpenMP (B04).
 *
 * Uso:
 *   bh_omp --n 20000 --steps 20 --theta 0.5 --eps 0.02 --dt 0.005
 *          --seed 1 --threads 4 --leaf 32 --dist 0 [--mode 0|1] [--csv]
 *
 * --dist : 0 uniforme, 1 cúmulo denso (Plummer), 2 dos galaxias.
 * --mode : 0 simular (pasos leapfrog), 1 validar (BH vs O(N^2) directo).
 * --csv  : imprime una línea CSV machine-readable al final.
 */
#include "bh.h"
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <math.h>

#ifdef _OPENMP
#include <omp.h>
#else
#include <time.h>
static double omp_get_wtime(void) { return (double)clock() / CLOCKS_PER_SEC; }
static void omp_set_num_threads(int t) { (void)t; }
#endif

static double now(void) { return omp_get_wtime(); }

int main(int argc, char **argv) {
    Params p;
    p.n = 20000; p.steps = 20; p.threads = 4;
    p.leaf_cap = LEAF_CAP; p.max_depth = MAX_DEPTH;
    p.theta = 0.5; p.eps = 0.02; p.dt = 0.005; p.seed = 1;
    p.dist = 0; p.mode = 0;
    int csv = 0;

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
        else if (!strcmp(argv[i], "--csv"))     csv = 1;
    }

    int n = p.n;
    double *px = malloc(sizeof(double)*n), *py = malloc(sizeof(double)*n), *pz = malloc(sizeof(double)*n);
    double *vx = malloc(sizeof(double)*n), *vy = malloc(sizeof(double)*n), *vz = malloc(sizeof(double)*n);
    double *ax = malloc(sizeof(double)*n), *ay = malloc(sizeof(double)*n), *az = malloc(sizeof(double)*n);
    double *mass = malloc(sizeof(double)*n);
    if (!px || !vx || !ax || !mass) { fprintf(stderr, "sin memoria\n"); return 1; }

    generar(&p, px, py, pz, vx, vy, vz, mass);

#ifdef _OPENMP
    omp_set_num_threads(p.threads);
#endif

    if (p.mode == 1) {
        /* ---- Validación numérica: Barnes-Hut vs oráculo O(N^2) ---- */
        Builder t;
        double t0 = now();
        build_tree(&t, px, py, pz, mass, n, p.leaf_cap, p.max_depth);
        double t_build = now() - t0;

        double *bx = malloc(sizeof(double)*n), *by = malloc(sizeof(double)*n), *bz = malloc(sizeof(double)*n);
        double *dx = malloc(sizeof(double)*n), *dy = malloc(sizeof(double)*n), *dz = malloc(sizeof(double)*n);
        t0 = now();
        compute_forces(&t, px, py, pz, mass, n, p.theta, p.eps, bx, by, bz);
        double t_bh = now() - t0;
        t0 = now();
        direct_forces(px, py, pz, mass, n, p.eps, dx, dy, dz);
        double t_direct = now() - t0;

        double err = rel_error(bx, by, bz, dx, dy, dz, n);
        printf("validacion: N=%d theta=%.3f nodos=%d\n", n, p.theta, t.n_nodes);
        printf("  error_rel_fuerza_theta = %.3e\n", err);
        printf("  t_build=%.4fs t_bh=%.4fs t_direct=%.4fs\n", t_build, t_bh, t_direct);
        if (csv)
            printf("CSV,validate,%d,%d,%.3f,%.3e,%.4f,%.4f,%.4f\n",
                   n, p.threads, p.theta, err, t_build, t_bh, t_direct);

        double e0 = total_energy(px, py, pz, vx, vy, vz, mass, n, p.eps);
        /* comprobar theta=0 reproduce el oráculo (recorrido completo) */
        compute_forces(&t, px, py, pz, mass, n, 0.0, p.eps, bx, by, bz);
        printf("  error_rel_fuerza_theta0 = %.3e (theta=0 == directo)\n",
               rel_error(bx, by, bz, dx, dy, dz, n));
        printf("  energia_init = %.6e\n", e0);

        free(bx);free(by);free(bz);free(dx);free(dy);free(dz);
        builder_free(&t);
        free(px);free(py);free(pz);free(vx);free(vy);free(vz);
        free(ax);free(ay);free(az);free(mass);
        return 0;
    }

    /* ---- Modo simulación ---- */
    Builder tree;
    double t_build = 0.0, t_force = 0.0;
    double e0 = 0.0, e1 = 0.0;

    double t0 = now();
    build_tree(&tree, px, py, pz, mass, n, p.leaf_cap, p.max_depth);
    t_build += now() - t0;

    if (n <= 4000) e0 = total_energy(px, py, pz, vx, vy, vz, mass, n, p.eps);

    t0 = now();
    compute_forces(&tree, px, py, pz, mass, n, p.theta, p.eps, ax, ay, az);
    t_force += now() - t0;

    double tw0 = now();
    for (int step = 0; step < p.steps; step++) {
        leapfrog_kick(vx, vy, vz, ax, ay, az, n, p.dt);
        leapfrog_drift(px, py, pz, vx, vy, vz, n, p.dt);
        double tb = now();
        builder_free(&tree);
        build_tree(&tree, px, py, pz, mass, n, p.leaf_cap, p.max_depth);
        t_build += now() - tb;
        double tf = now();
        compute_forces(&tree, px, py, pz, mass, n, p.theta, p.eps, ax, ay, az);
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

    double total_fases = t_build + t_force + t_integ;
    if (total_fases <= 0.0) total_fases = 1.0;
    printf("N=%d threads=%d nodes=%d leaf=%d dist=%d steps=%d\n",
           n, p.threads, tree.n_nodes, p.leaf_cap, p.dist, p.steps);
    printf("t_build=%.4fs t_force=%.4fs t_integ=%.4fs t_wall=%.4fs\n",
           t_build, t_force, t_integ, t_wall);
    printf("fase: build=%.1f%% force=%.1f%% integ=%.1f%%\n",
           100.0*t_build/total_fases, 100.0*t_force/total_fases, 100.0*t_integ/total_fases);
    if (csv)
        printf("CSV,run,%d,%d,%.4f,%.4f,%.4f,%.4f,%d\n",
               n, p.threads, t_build, t_force, t_integ, t_wall, tree.n_nodes);

    builder_free(&tree);
    free(px);free(py);free(pz);free(vx);free(vy);free(vz);
    free(ax);free(ay);free(az);free(mass);
    return 0;
}
