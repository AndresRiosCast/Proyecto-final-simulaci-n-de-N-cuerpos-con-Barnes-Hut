/* particionado.c — reparto por octante (counting sort) para construir el árbol.
 *
 * Dado el slice de índices `ids[0..n)`, calcula en qué octante cae cada cuerpo
 * respecto del centro (cx,cy,cz), cuenta cuántos hay por octante y produce en
 * `tmp` los índices reordenados por octante. `counts` y `start` describen el
 * reparto para que el constructor de árbol recorra los 8 sub-slices contiguos.
 */
#include "bh.h"
#include <stdlib.h>

void particionar_octantes(const double *px, const double *py, const double *pz,
                          const int *ids, int n,
                          double cx, double cy, double cz,
                          int counts[8], int start[8], int *tmp) {
    for (int o = 0; o < 8; o++) counts[o] = 0;

    /* 1) contar por octante (oct[] es buffer auxiliar, tmp es la salida) */
    int *oct = (int *)malloc(sizeof(int) * n);
    for (int k = 0; k < n; k++) {
        int i = ids[k];
        int o = (px[i] >= cx ? 1 : 0) | (py[i] >= cy ? 2 : 0) | (pz[i] >= cz ? 4 : 0);
        oct[k] = o;
        counts[o]++;
    }

    /* 2) prefijo: inicio de cada octante en el array reordenado */
    int s = 0;
    for (int o = 0; o < 8; o++) { start[o] = s; s += counts[o]; }

    /* 3) scatter estable: colocar ids[] en tmp[] agrupados por octante */
    int fill[8];
    for (int o = 0; o < 8; o++) fill[o] = start[o];
    for (int k = 0; k < n; k++) tmp[fill[oct[k]]++] = ids[k];

    free(oct);
}
