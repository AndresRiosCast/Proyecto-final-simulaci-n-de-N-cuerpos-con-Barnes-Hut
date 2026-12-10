/* integracion.c — paso leapfrog (kick-drift-kick) paralelizado con OpenMP.
 *
 * kick (medio paso) + drift (paso completo) + recomputar fuerzas + kick.
 * El llamador intercala compute_forces() entre kick y drift para el esquema
 * completo. Aquí se exponen kick y drift por separado.
 */
#include "bh.h"
#ifdef _OPENMP
#include <omp.h>
#endif

void leapfrog_kick(double *vx, double *vy, double *vz,
                   const double *ax, const double *ay, const double *az,
                   int n, double dt) {
    double half = 0.5 * dt;
    int i;
    #pragma omp parallel for schedule(static)
    for (i = 0; i < n; i++) {
        vx[i] += half * ax[i];
        vy[i] += half * ay[i];
        vz[i] += half * az[i];
    }
}

void leapfrog_drift(double *px, double *py, double *pz,
                    const double *vx, const double *vy, const double *vz,
                    int n, double dt) {
    int i;
    #pragma omp parallel for schedule(static)
    for (i = 0; i < n; i++) {
        px[i] += dt * vx[i];
        py[i] += dt * vy[i];
        pz[i] += dt * vz[i];
    }
}
