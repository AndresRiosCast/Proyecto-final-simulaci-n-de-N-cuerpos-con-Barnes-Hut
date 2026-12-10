/* integracion.c — paso leapfrog (kick/drift) SERIAL (versión pthreads).
 *
 * La integración es O(N) y trivial; en B05 se hace en el hilo principal tras
 * unir los hilos de fuerzas. Si se quisiera, podría repartirse igual que las
 * fuerzas, pero el coste es despreciable frente al recorrido.
 */
#include "bh.h"

void leapfrog_kick(double *vx, double *vy, double *vz,
                   const double *ax, const double *ay, const double *az,
                   int n, double dt) {
    double half = 0.5 * dt;
    for (int i = 0; i < n; i++) {
        vx[i] += half * ax[i];
        vy[i] += half * ay[i];
        vz[i] += half * az[i];
    }
}

void leapfrog_drift(double *px, double *py, double *pz,
                    const double *vx, const double *vy, const double *vz,
                    int n, double dt) {
    for (int i = 0; i < n; i++) {
        px[i] += dt * vx[i];
        py[i] += dt * vy[i];
        pz[i] += dt * vz[i];
    }
}
