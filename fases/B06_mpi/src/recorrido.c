/* recorrido.c — criterio theta y fuerzas Barnes-Hut (SERIAL, versión pthreads).
 *
 * A diferencia de B04 (OpenMP), aquí NO hay pragmas. El paralelismo lo aporta el
 * driver de hilos (main_threads.c), que reparte [lo,hi) entre hilos llamando a
 * compute_forces_range(). compute_forces() recorre todo [0,n) en serie.
 */
#include "bh.h"
#include <math.h>
#include <stdlib.h>

void compute_forces_range(const Builder *b,
                          const double *px, const double *py, const double *pz,
                          const double *mass, int n, double theta, double eps,
                          int lo, int hi,
                          double *ax, double *ay, double *az) {
    const Node *nodes = b->nodes;
    const int *leaf = b->leaf_particles;
    double eps2 = eps * eps;
    (void)n;

    int *stack = (int *)malloc(sizeof(int) * (64 + MAX_DEPTH * 8));
    for (int i = lo; i < hi; i++) {
        double axi = 0.0, ayi = 0.0, azi = 0.0;
        double xi = px[i], yi = py[i], zi = pz[i];
        int sp = 0;
        stack[sp++] = 0;
        while (sp > 0) {
            int node = stack[--sp];
            const Node *nd = &nodes[node];
            if (nd->leaf_count) {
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

void compute_forces(const Builder *b,
                    const double *px, const double *py, const double *pz,
                    const double *mass, int n, double theta, double eps,
                    double *ax, double *ay, double *az) {
    compute_forces_range(b, px, py, pz, mass, n, theta, eps, 0, n, ax, ay, az);
}

/* Energía total E = K + U con U suavizada por epsilon. O(N^2) serial. */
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
            pe -= mass[i] * mass[j] / r;
        }
    return ke + pe;
}
