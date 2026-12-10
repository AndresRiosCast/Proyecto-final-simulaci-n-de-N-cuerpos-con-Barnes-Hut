/* util.c — RNG determinista, generación de distribuciones y oráculo O(N^2). */
#include "bh.h"
#include <math.h>
#include <stdlib.h>

#ifndef M_PI
#define M_PI 3.14159265358979323846
#endif

static unsigned long long rng_state = 88172645463325252ULL;

void rng_seed(unsigned long long s) {
    rng_state = s ? s : 88172645463325252ULL;
    /* calentar el xorshift */
    for (int i = 0; i < 8; i++) {
        rng_state ^= rng_state >> 12;
        rng_state ^= rng_state << 25;
        rng_state ^= rng_state >> 27;
    }
}

double rng_uniform(void) {
    rng_state ^= rng_state >> 12;
    rng_state ^= rng_state << 25;
    rng_state ^= rng_state >> 27;
    unsigned long long v = rng_state * 2685821657736338717ULL;
    return (double)(v >> 11) / 9007199254740992.0; /* [0,1) */
}

double rng_normal(void) {
    double u1 = rng_uniform() + 1e-12, u2 = rng_uniform();
    return sqrt(-2.0 * log(u1)) * cos(2.0 * M_PI * u2); /* Box-Muller */
}

/* Generación de distribuciones. Masa total = 1 (cada cuerpo 1/n). */
void generar(const Params *p, double *px, double *py, double *pz,
             double *vx, double *vy, double *vz, double *mass) {
    int n = p->n;
    rng_seed(p->seed * 2654435761ULL + 0x9E3779B97F4A7C15ULL);
    for (int i = 0; i < n; i++) mass[i] = 1.0 / n;

    if (p->dist == 1) {
        /* Cúmulo denso tipo Plummer: radio con cola, más masa al centro. */
        for (int i = 0; i < n; i++) {
            double u = rng_uniform();
            double r = 1.0 / sqrt(pow(u, -2.0 / 3.0) - 1.0 + 1e-9); /* Plummer */
            if (r > 12.0) r = 12.0;
            double ct = 2.0 * rng_uniform() - 1.0;
            double st = sqrt(fmax(0.0, 1.0 - ct * ct));
            double ph = 2.0 * M_PI * rng_uniform();
            px[i] = 0.08 * r * st * cos(ph);
            py[i] = 0.08 * r * st * sin(ph);
            pz[i] = 0.08 * r * ct;
            vx[i] = 0.05 * rng_normal();
            vy[i] = 0.05 * rng_normal();
            vz[i] = 0.05 * rng_normal();
        }
    } else if (p->dist == 2) {
        /* Dos galaxias: dos discos separados con velocidad relativa. */
        for (int i = 0; i < n; i++) {
            int g = (i < n / 2) ? 0 : 1;
            double cx = g ? 0.6 : -0.6;
            double r = 0.25 * sqrt(rng_uniform());
            double ph = 2.0 * M_PI * rng_uniform();
            px[i] = cx + r * cos(ph) + 0.01 * rng_normal();
            py[i] = r * sin(ph) + 0.01 * rng_normal();
            pz[i] = 0.02 * rng_normal();
            vx[i] = (g ? -0.05 : 0.05) - 0.1 * r * sin(ph);
            vy[i] = 0.1 * r * cos(ph);
            vz[i] = 0.01 * rng_normal();
        }
    } else {
        /* Uniforme en cubo [-1,1]^3. */
        for (int i = 0; i < n; i++) {
            px[i] = 2.0 * rng_uniform() - 1.0;
            py[i] = 2.0 * rng_uniform() - 1.0;
            pz[i] = 2.0 * rng_uniform() - 1.0;
            vx[i] = 0.02 * rng_normal();
            vy[i] = 0.02 * rng_normal();
            vz[i] = 0.02 * rng_normal();
        }
    }
}

/* Oráculo O(N^2) directo: útil para validar el recorrido Barnes-Hut. */
void direct_forces(const double *px, const double *py, const double *pz,
                   const double *mass, int n, double eps,
                   double *ax, double *ay, double *az) {
    double eps2 = eps * eps;
    for (int i = 0; i < n; i++) {
        double axi = 0.0, ayi = 0.0, azi = 0.0;
        double xi = px[i], yi = py[i], zi = pz[i];
        for (int j = 0; j < n; j++) {
            if (j == i) continue;
            double dx = px[j] - xi, dy = py[j] - yi, dz = pz[j] - zi;
            double r2 = dx * dx + dy * dy + dz * dz + eps2;
            double inv = mass[j] / (r2 * sqrt(r2));
            axi += dx * inv; ayi += dy * inv; azi += dz * inv;
        }
        ax[i] = axi; ay[i] = ayi; az[i] = azi;
    }
}

double rel_error(const double *ax, const double *ay, const double *az,
                 const double *bx, const double *by, const double *bz, int n) {
    double num = 0.0, den = 0.0;
    for (int i = 0; i < n; i++) {
        double dx = ax[i] - bx[i], dy = ay[i] - by[i], dz = az[i] - bz[i];
        num += dx*dx + dy*dy + dz*dz;
        den += bx[i]*bx[i] + by[i]*by[i] + bz[i]*bz[i];
    }
    return sqrt(num / (den > 0.0 ? den : 1.0));
}
