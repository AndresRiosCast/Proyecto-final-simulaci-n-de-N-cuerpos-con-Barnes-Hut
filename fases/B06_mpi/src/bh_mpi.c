/* bh_mpi.c — Barnes-Hut con MPI (B06, versión 4).
 *
 * Esquema de paralelización (reparto por objetivos, árbol replicado):
 *   1. El rango 0 genera el estado completo (posiciones, velocidades, masas)
 *      y lo difunde con MPI_Bcast.
 *   2. Todos los rangos construyen el MISMO octree localmente (redundante, pero
 *      evita comunicar el árbol y mantiene el código simple y correcto).
 *   3. Cada rango calcula las fuerzas sólo para SU rebanada de cuerpos
 *      [lo,hi) (compute_forces_range) -> cómputo distribuido.
 *   4. MPI_Allgatherv reúne las aceleraciones; todos tienen el vector completo.
 *   5. Cada rango integra el estado completo localmente (leapfrog) -> idéntico.
 *
 * No hay comunicación punto a punto ni esperas circulares: sólo colectivas
 * (Bcast, Allgatherv) -> sin deadlocks por diseño.
 *
 * Uso (necesita mpicc/mpiexec; NO disponible en esta máquina):
 *   mpicc -O2 -o bh_mpi src/*.c
 *   mpiexec -n 4 ./bh_mpi --n 20000 --steps 20 --theta 0.5 --eps 0.02 --mode 0
 *
 * Distribuciones, parámetros y validación como en B04/B05.
 */
#include "bh.h"
#include <mpi.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <math.h>

int main(int argc, char **argv) {
    MPI_Init(&argc, &argv);
    int rank, size;
    MPI_Comm_rank(MPI_COMM_WORLD, &rank);
    MPI_Comm_size(MPI_COMM_WORLD, &size);

    Params p;
    p.n = 20000; p.steps = 20; p.threads = 1;
    p.leaf_cap = LEAF_CAP; p.max_depth = MAX_DEPTH;
    p.theta = 0.5; p.eps = 0.02; p.dt = 0.005; p.seed = 1;
    p.dist = 0; p.mode = 0;
    int csv = 0;
    for (int i = 1; i < argc; i++) {
        if      (!strcmp(argv[i], "--n"))     p.n = atoi(argv[++i]);
        else if (!strcmp(argv[i], "--steps")) p.steps = atoi(argv[++i]);
        else if (!strcmp(argv[i], "--theta")) p.theta = atof(argv[++i]);
        else if (!strcmp(argv[i], "--eps"))   p.eps = atof(argv[++i]);
        else if (!strcmp(argv[i], "--dt"))    p.dt = atof(argv[++i]);
        else if (!strcmp(argv[i], "--seed"))  p.seed = (unsigned long long)atoll(argv[++i]);
        else if (!strcmp(argv[i], "--leaf"))  p.leaf_cap = atoi(argv[++i]);
        else if (!strcmp(argv[i], "--dist"))  p.dist = atoi(argv[++i]);
        else if (!strcmp(argv[i], "--mode"))  p.mode = atoi(argv[++i]);
        else if (!strcmp(argv[i], "--csv"))   csv = 1;
    }
    int n = p.n;

    double *px = malloc(sizeof(double)*n), *py = malloc(sizeof(double)*n), *pz = malloc(sizeof(double)*n);
    double *vx = malloc(sizeof(double)*n), *vy = malloc(sizeof(double)*n), *vz = malloc(sizeof(double)*n);
    double *ax = malloc(sizeof(double)*n), *ay = malloc(sizeof(double)*n), *az = malloc(sizeof(double)*n);
    double *mass = malloc(sizeof(double)*n);

    /* 1) rango 0 genera y difunde */
    if (rank == 0) generar(&p, px, py, pz, vx, vy, vz, mass);
    MPI_Bcast(px, n, MPI_DOUBLE, 0, MPI_COMM_WORLD);
    MPI_Bcast(py, n, MPI_DOUBLE, 0, MPI_COMM_WORLD);
    MPI_Bcast(pz, n, MPI_DOUBLE, 0, MPI_COMM_WORLD);
    MPI_Bcast(vx, n, MPI_DOUBLE, 0, MPI_COMM_WORLD);
    MPI_Bcast(vy, n, MPI_DOUBLE, 0, MPI_COMM_WORLD);
    MPI_Bcast(vz, n, MPI_DOUBLE, 0, MPI_COMM_WORLD);
    MPI_Bcast(mass, n, MPI_DOUBLE, 0, MPI_COMM_WORLD);

    /* rebanada por rango: [lo,hi) */
    int *counts = malloc(sizeof(int)*size), *disp = malloc(sizeof(int)*size);
    int base = n / size, rem = n % size, off = 0;
    for (int r = 0; r < size; r++) {
        counts[r] = base + (r < rem ? 1 : 0);
        disp[r] = off; off += counts[r];
    }
    int lo = disp[rank], hi = lo + counts[rank];
    (void)p.threads;

    double t_build = 0.0, t_force = 0.0, t_comm = 0.0;
    Builder tree;

    if (p.mode == 1) {
        /* --- Validación: BH (repartido) vs oráculo O(N^2) en rango 0 --- */
        double t0 = MPI_Wtime();
        build_tree(&tree, px, py, pz, mass, n, p.leaf_cap, p.max_depth);
        t_build = MPI_Wtime() - t0;

        double *lx = malloc(sizeof(double)*counts[rank]), *ly = malloc(sizeof(double)*counts[rank]), *lz = malloc(sizeof(double)*counts[rank]);
        t0 = MPI_Wtime();
        compute_forces_range(&tree, px, py, pz, mass, n, p.theta, p.eps, lo, hi, lx, ly, lz);
        t_force = MPI_Wtime() - t0;

        MPI_Allgatherv(lx, counts[rank], MPI_DOUBLE, ax, counts, disp, MPI_DOUBLE, MPI_COMM_WORLD);
        MPI_Allgatherv(ly, counts[rank], MPI_DOUBLE, ay, counts, disp, MPI_DOUBLE, MPI_COMM_WORLD);
        MPI_Allgatherv(lz, counts[rank], MPI_DOUBLE, az, counts, disp, MPI_DOUBLE, MPI_COMM_WORLD);

        if (rank == 0) {
            double *dx = malloc(sizeof(double)*n), *dy = malloc(sizeof(double)*n), *dz = malloc(sizeof(double)*n);
            direct_forces(px, py, pz, mass, n, p.eps, dx, dy, dz);
            double err = rel_error(ax, ay, az, dx, dy, dz, n);
            printf("validacion MPI: N=%d ranks=%d theta=%.3f nodos=%d\n", n, size, p.theta, tree.n_nodes);
            printf("  error_rel_fuerza = %.3e\n", err);
            printf("  energia_init = %.6e\n", total_energy(px, py, pz, vx, vy, vz, mass, n, p.eps));
            if (csv) printf("CSV,validate,%d,%d,%.3f,%.3e,%.4f,%.4f\n", n, size, p.theta, err, t_build, t_force);
            free(dx);free(dy);free(dz);
        }
        free(lx);free(ly);free(lz);
        builder_free(&tree);
        free(px);free(py);free(pz);free(vx);free(vy);free(vz);
        free(ax);free(ay);free(az);free(mass);free(counts);free(disp);
        MPI_Finalize();
        return 0;
    }

    /* --- Modo simulación --- */
    double e0 = 0.0, e1 = 0.0;
    double t0 = MPI_Wtime();
    build_tree(&tree, px, py, pz, mass, n, p.leaf_cap, p.max_depth);
    t_build += MPI_Wtime() - t0;
    if (n <= 4000) e0 = total_energy(px, py, pz, vx, vy, vz, mass, n, p.eps);

    double *lx = malloc(sizeof(double) * (counts[rank] + 1));
    double *ly = malloc(sizeof(double) * (counts[rank] + 1));
    double *lz = malloc(sizeof(double) * (counts[rank] + 1));

    /* fuerza inicial (una vez, fuera del bucle para el primer kick) */
    t0 = MPI_Wtime();
    compute_forces_range(&tree, px, py, pz, mass, n, p.theta, p.eps, lo, hi, lx, ly, lz);
    t_force += MPI_Wtime() - t0;
    t0 = MPI_Wtime();
    MPI_Allgatherv(lx, counts[rank], MPI_DOUBLE, ax, counts, disp, MPI_DOUBLE, MPI_COMM_WORLD);
    MPI_Allgatherv(ly, counts[rank], MPI_DOUBLE, ay, counts, disp, MPI_DOUBLE, MPI_COMM_WORLD);
    MPI_Allgatherv(lz, counts[rank], MPI_DOUBLE, az, counts, disp, MPI_DOUBLE, MPI_COMM_WORLD);
    t_comm += MPI_Wtime() - t0;

    double tw0 = MPI_Wtime();
    for (int step = 0; step < p.steps; step++) {
        leapfrog_kick(vx, vy, vz, ax, ay, az, n, p.dt);
        leapfrog_drift(px, py, pz, vx, vy, vz, n, p.dt);
        double tb = MPI_Wtime(); builder_free(&tree);
        build_tree(&tree, px, py, pz, mass, n, p.leaf_cap, p.max_depth);
        t_build += MPI_Wtime() - tb;
        double tf = MPI_Wtime();
        compute_forces_range(&tree, px, py, pz, mass, n, p.theta, p.eps, lo, hi, lx, ly, lz);
        t_force += MPI_Wtime() - tf;
        double tc = MPI_Wtime();
        MPI_Allgatherv(lx, counts[rank], MPI_DOUBLE, ax, counts, disp, MPI_DOUBLE, MPI_COMM_WORLD);
        MPI_Allgatherv(ly, counts[rank], MPI_DOUBLE, ay, counts, disp, MPI_DOUBLE, MPI_COMM_WORLD);
        MPI_Allgatherv(lz, counts[rank], MPI_DOUBLE, az, counts, disp, MPI_DOUBLE, MPI_COMM_WORLD);
        t_comm += MPI_Wtime() - tc;
        leapfrog_kick(vx, vy, vz, ax, ay, az, n, p.dt);
    }
    double t_wall = MPI_Wtime() - tw0;
    double t_integ = t_wall - t_force - t_build - t_comm;
    if (t_integ < 0.0) t_integ = 0.0;

    if (n <= 4000) {
        e1 = total_energy(px, py, pz, vx, vy, vz, mass, n, p.eps);
        if (rank == 0)
            printf("energia: E0=%.6e E1=%.6e deriva_rel=%.3e\n", e0, e1, fabs((e1-e0)/(e0!=0?e0:1.0)));
    }
    if (rank == 0) {
        double tot = t_build + t_force + t_comm + t_integ; if (tot <= 0.0) tot = 1.0;
        printf("N=%d ranks=%d nodes=%d dist=%d steps=%d\n", n, size, tree.n_nodes, p.dist, p.steps);
        printf("t_build=%.4fs t_force=%.4fs t_comm=%.4fs t_integ=%.4fs t_wall=%.4fs\n",
               t_build, t_force, t_comm, t_integ, t_wall);
        printf("fase: build=%.1f%% force=%.1f%% comm=%.1f%% integ=%.1f%%\n",
               100.0*t_build/tot, 100.0*t_force/tot, 100.0*t_comm/tot, 100.0*t_integ/tot);
        if (csv) printf("CSV,run,%d,%d,%.4f,%.4f,%.4f,%.4f,%.4f,%d\n",
                        n, size, t_build, t_force, t_comm, t_integ, t_wall, tree.n_nodes);
    }

    builder_free(&tree);
    free(lx);free(ly);free(lz);
    free(px);free(py);free(pz);free(vx);free(vy);free(vz);
    free(ax);free(ay);free(az);free(mass);free(counts);free(disp);
    MPI_Finalize();
    return 0;
}
