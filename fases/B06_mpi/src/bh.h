/*
 * bh.h — interfaz común de la versión C (B04/B05).
 *
 * Módulos separados tal como exige el enunciado (README §1):
 *   (a) particionado  -> particionado.c
 *   (b) construcción  -> arbol.c
 *   (c) recorrido     -> recorrido.c   (criterio theta + fuerzas)
 *   (d) integración   -> integracion.c (leapfrog)
 * utilidades (RNG, generación de distribuciones, oráculo directo) en util.c.
 *
 * Estructuras planas: el octree son arrays contiguos de `Node` y los hijos se
 * referencian por índice entero (-1 = vacío). No hay punteros dinámicos dentro
 * de la estructura de datos.
 */
#ifndef BH_H
#define BH_H

#define LEAF_CAP 32
#define MAX_DEPTH 40

typedef struct {
    double cx, cy, cz;      /* centro geométrico de la celda */
    double half;            /* media anchura de la celda */
    double comx, comy, comz;/* centro de masas */
    double mass;            /* masa total de la celda */
    int child[8];           /* índice de hijos en nodes[], -1 = vacío */
    int leaf_start;         /* inicio en leaf_particles[] (o -1 si interno) */
    int leaf_count;         /* nº de cuerpos si es hoja (0 si interno) */
} Node;

typedef struct {
    Node *nodes;
    int n_nodes, cap_nodes;
    int *leaf_particles;
    int n_leaf, cap_leaf;
} Builder;

typedef struct {
    int n, steps, threads, leaf_cap, max_depth;
    double theta, eps, dt;
    unsigned long long seed;
    int dist;   /* 0 uniforme, 1 cúmulo denso (Plummer), 2 dos galaxias */
    int mode;   /* 0 = simular, 1 = validar (BH vs O(N^2) directo) */
} Params;

/* --- utilidades (util.c) --- */
void   rng_seed(unsigned long long s);
double rng_uniform(void);
double rng_normal(void);
void   generar(const Params *p,
               double *px, double *py, double *pz,
               double *vx, double *vy, double *vz, double *mass);
void   direct_forces(const double *px, const double *py, const double *pz,
                     const double *mass, int n, double eps,
                     double *ax, double *ay, double *az);
double rel_error(const double *ax, const double *ay, const double *az,
                 const double *bx, const double *by, const double *bz, int n);

/* --- (a) particionado (particionado.c) --- */
void particionar_octantes(const double *px, const double *py, const double *pz,
                          const int *ids, int n,
                          double cx, double cy, double cz,
                          int counts[8], int start[8], int *tmp);

/* --- (b) construcción (arbol.c) --- */
void builder_init(Builder *b);
void builder_free(Builder *b);
void build_tree(Builder *b, const double *px, const double *py, const double *pz,
                const double *mass, int n, int leaf_cap, int max_depth);

/* --- (c) recorrido (recorrido.c) --- */
void compute_forces_range(const Builder *b,
                          const double *px, const double *py, const double *pz,
                          const double *mass, int n, double theta, double eps,
                          int lo, int hi,
                          double *ax, double *ay, double *az);
void compute_forces(const Builder *b,
                    const double *px, const double *py, const double *pz,
                    const double *mass, int n, double theta, double eps,
                    double *ax, double *ay, double *az);
double total_energy(const double *px, const double *py, const double *pz,
                    const double *vx, const double *vy, const double *vz,
                    const double *mass, int n, double eps);

/* --- (d) integración (integracion.c) --- */
void leapfrog_kick(double *vx, double *vy, double *vz,
                   const double *ax, const double *ay, const double *az,
                   int n, double dt);
void leapfrog_drift(double *px, double *py, double *pz,
                    const double *vx, const double *vy, const double *vz,
                    int n, double dt);

#endif /* BH_H */
