/* arbol.c — construcción del octree plano (arrays contiguos, índices enteros). */
#include "bh.h"
#include <stdlib.h>
#include <string.h>

void builder_init(Builder *b) {
    b->cap_nodes = 1024; b->n_nodes = 0;
    b->nodes = (Node *)malloc(sizeof(Node) * b->cap_nodes);
    b->cap_leaf = 1024; b->n_leaf = 0;
    b->leaf_particles = (int *)malloc(sizeof(int) * b->cap_leaf);
}

static int builder_new_node(Builder *b) {
    if (b->n_nodes == b->cap_nodes) {
        b->cap_nodes *= 2;
        b->nodes = (Node *)realloc(b->nodes, sizeof(Node) * b->cap_nodes);
    }
    int id = b->n_nodes++;
    Node *nd = &b->nodes[id];
    memset(nd, 0, sizeof(*nd));
    for (int i = 0; i < 8; i++) nd->child[i] = -1;
    nd->leaf_start = -1; nd->leaf_count = 0;
    return id;
}

static void builder_push_leaf(Builder *b, const int *ids, int n) {
    if (b->n_leaf + n > b->cap_leaf) {
        while (b->n_leaf + n > b->cap_leaf) b->cap_leaf *= 2;
        b->leaf_particles = (int *)realloc(b->leaf_particles, sizeof(int) * b->cap_leaf);
    }
    memcpy(b->leaf_particles + b->n_leaf, ids, sizeof(int) * n);
    b->n_leaf += n;
}

void builder_free(Builder *b) {
    free(b->nodes);
    free(b->leaf_particles);
    b->nodes = NULL;
    b->leaf_particles = NULL;
    b->n_nodes = b->n_leaf = 0;
}

/* Construcción recursiva sobre un slice de índices. */
static int build_node(Builder *b, int *ids, int n,
                      double cx, double cy, double cz, double half, int depth,
                      const double *px, const double *py, const double *pz,
                      const double *mass, int leaf_cap, int max_depth) {
    int id = builder_new_node(b);

    double m = 0.0, sx = 0.0, sy = 0.0, sz = 0.0;
    for (int k = 0; k < n; k++) {
        int i = ids[k];
        m += mass[i];
        sx += px[i] * mass[i];
        sy += py[i] * mass[i];
        sz += pz[i] * mass[i];
    }
    Node *nd = &b->nodes[id];
    nd->cx = cx; nd->cy = cy; nd->cz = cz; nd->half = half;
    nd->mass = m;
    nd->comx = m > 0.0 ? sx / m : cx;
    nd->comy = m > 0.0 ? sy / m : cy;
    nd->comz = m > 0.0 ? sz / m : cz;

    /* ¿todos los cuerpos coinciden? -> hoja forzada (evita recursión infinita) */
    int same = 1;
    for (int k = 1; k < n; k++) {
        if (px[ids[k]] != px[ids[0]] || py[ids[k]] != py[ids[0]] ||
            pz[ids[k]] != pz[ids[0]]) { same = 0; break; }
    }
    if (n <= leaf_cap || depth >= max_depth || same) {
        nd->leaf_start = b->n_leaf;
        nd->leaf_count = n;
        builder_push_leaf(b, ids, n);
        return id;
    }

    int counts[8], start[8];
    int *tmp = (int *)malloc(sizeof(int) * n);
    particionar_octantes(px, py, pz, ids, n, cx, cy, cz, counts, start, tmp);
    for (int o = 0; o < 8; o++) {
        if (counts[o] == 0) continue;
        double ox = (o & 1) ? 0.5 : -0.5;
        double oy = (o & 2) ? 0.5 : -0.5;
        double oz = (o & 4) ? 0.5 : -0.5;
        int c = build_node(b, tmp + start[o], counts[o],
                           cx + ox * half, cy + oy * half, cz + oz * half,
                           half * 0.5, depth + 1, px, py, pz, mass,
                           leaf_cap, max_depth);
        b->nodes[id].child[o] = c; /* re-tomar por si realloc movió b->nodes */
    }
    free(tmp);
    return id;
}

void build_tree(Builder *b, const double *px, const double *py, const double *pz,
                const double *mass, int n, int leaf_cap, int max_depth) {
    double mnx = px[0], mny = py[0], mnz = pz[0];
    double mxx = px[0], mxy = py[0], mxz = pz[0];
    for (int i = 1; i < n; i++) {
        if (px[i] < mnx) mnx = px[i];
        if (px[i] > mxx) mxx = px[i];
        if (py[i] < mny) mny = py[i];
        if (py[i] > mxy) mxy = py[i];
        if (pz[i] < mnz) mnz = pz[i];
        if (pz[i] > mxz) mxz = pz[i];
    }
    double cx = 0.5 * (mnx + mxx), cy = 0.5 * (mny + mxy), cz = 0.5 * (mnz + mxz);
    double hx = mxx - mnx, hy = mxy - mny, hz = mxz - mnz;
    double d = hx > hy ? (hx > hz ? hx : hz) : (hy > hz ? hy : hz);
    double half = 0.5 * d;
    if (half <= 0.0) half = 1.0;
    half *= 1.0 + 1e-9;

    int *ids = (int *)malloc(sizeof(int) * n);
    for (int i = 0; i < n; i++) ids[i] = i;
    builder_init(b);
    build_node(b, ids, n, cx, cy, cz, half, 0, px, py, pz, mass,
               leaf_cap, max_depth);
    free(ids);
}
