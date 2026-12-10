/* recorrido.c — criterio theta y cálculo de fuerzas Barnes-Hut + energía total.
 *
 * El bucle sobre cuerpos es paralelo OpenMP. Se usa `schedule(runtime)` para que
 * el tipo de planificación (static / dynamic / guided) se elija por la variable
 * de entorno OMP_SCHEDULE sin recompilar (ver B04-S2). Por defecto es static.
 */
#include "bh.h"
#include <math.h>
#include <stdlib.h>
#ifdef _OPENMP
#include <omp.h>
#endif

void compute_forces(const Builder *b,
                    const double *px, const double *py, const double *pz,
                    const double *mass, int n, double theta, double eps,
                    double *ax, double *ay, double *az) {
    const Node *nodes = b->nodes;
    const int *leaf = b->leaf_particles;
    double eps2 = eps * eps;
    int i;

    #pragma omp parallel
    {
        int *stack = (int *)malloc(sizeof(int) * (64 + MAX_DEPTH * 8));
        #pragma omp for schedule(runtime)
        for (i = 0; i < n; i++) {
            double axi = 0.0, ayi = 0.0, azi = 0.0;
            double xi = px[i], yi = py[i], zi = pz[i];
            int sp = 0;
            stack[sp++] = 0; /* raíz */
            while (sp > 0) {
                int node = stack[--sp];
                const Node *nd = &nodes[node];
                if (nd->leaf_count) { /* hoja: suma directa cuerpo a cuerpo */
                    int s = nd->leaf_start, cnt = nd->leaf_count;
                    for (int k = 0; k < cnt; k++) {
                        int j = leaf[s + k];
                        if (j == i) continue;
                        double dx = px[j] - xi, dy = py[j] - yi, dz = pz[j] - zi;
                        double r2 = dx * dx + dy * dy + dz * dz + eps2;
                        double inv = mass[j] / (r2 * sqrt(r2));
                        axi += dx * inv; ayi += dy * inv; azi += dz * inv;
                    }
                    continue;
                }
                double dx = nd->comx - xi, dy = nd->comy - yi, dz = nd->comz - zi;
                double r2 = dx * dx + dy * dy + dz * dz + eps2;
                int inside = fabs(xi - nd->cx) <= nd->half &&
                             fabs(yi - nd->cy) <= nd->half &&
                             fabs(zi - nd->cz) <= nd->half;
                double size = 2.0 * nd->half;
                if (!inside && r2 > 0.0 && size / sqrt(r2) < theta) {
                    /* aceptar celda como masa puntual (criterio theta) */
                    double inv = nd->mass / (r2 * sqrt(r2));
                    axi += dx * inv; ayi += dy * inv; azi += dz * inv;
                } else {
                    for (int o = 0; o < 8; o++) {
                        int ch = nd->child[o];
                        if (ch >= 0) stack[sp++] = ch;
                    }
                }
            }
            ax[i] = axi; ay[i] = ayi; az[i] = azi;
        }
        free(stack);
    }
}

/* Energía total E = K + U con U suavizada por epsilon. O(N^2) serial
 * (sólo se usa para N pequeño en validación). */
double total_energy(const double *px, const double *py, const double *pz,
                    const double *vx, const double *vy, const double *vz,
                    const double *mass, int n, double eps) {
    double ke = 0.0;
    for (int i = 0; i < n; i++)
        ke += 0.5 * mass[i] * (vx[i]*vx[i] + vy[i]*vy[i] + vz[i]*vz[i]);
    double pe = 0.0, eps2 = eps * eps;
    for (int i = 0; i < n; i++)
        for (int j = i + 1; j < n; j++) {
            double dx = px[j]-px[i], dy = py[j]-py[i], dz = pz[j]-pz[i];
            double r = sqrt(dx*dx + dy*dy + dz*dz + eps2);
            pe -= mass[i] * mass[j] / r; /* G = 1 */
        }
    return ke + pe;
}
