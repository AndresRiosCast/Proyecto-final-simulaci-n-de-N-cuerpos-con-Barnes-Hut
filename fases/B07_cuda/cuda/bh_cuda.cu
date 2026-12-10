/* bh_cuda.cu — Barnes-Hut en CUDA C (versión de referencia para Google Colab).
 *
 * ESTADO EN ESTA MÁQUINA: NO VERIFICADO.
 *   Esta máquina Windows tiene GPU NVIDIA (GTX 1050 Ti) y driver, pero NO el
 *   CUDA Toolkit (`nvcc`). Por eso este archivo .cu NO se compiló aquí. Su
 *   gemelo funcional y SÍ ejecutado es `../src/nucleo_gpu.py` (numba.cuda),
 *   que reproduce exactamente la misma matemática y se validó contra el
 *   oráculo O(N^2) en la GPU real.
 *
 * Compilar/ejecutar en Colab (GPU T4) o Linux con CUDA >= 11:
 *   nvcc -O3 -arch=sm_75 -o bh_cuda bh_cuda.cu
 *   ./bh_cuda --n 20000 --steps 3 --theta 0.5
 *   compute-sanitizer --tool memcheck  ./bh_cuda --n 2000 --mode 1
 *   compute-sanitizer --tool racecheck ./bh_cuda --n 2000 --mode 1
 *
 * Diseño (idéntico a nucleo_gpu.py):
 *   - Octree plano construido en CPU con arreglos contiguos (sin punteros).
 *   - Se suben: centro/semiancho/COM/masa por nodo, children[8], y las hojas
 *     (leaf_start, leaf_count, leaf_particles) a memoria global del device.
 *   - Un hilo de GPU por cuerpo objetivo recorre el árbol con PILA EXPLÍCITA
 *     local (sin recursión). Criterio theta y suavizado Plummer idénticos a
 *     recorrido.c (B04/B05).
 */
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <cmath>
#include <vector>
#include <algorithm>
#include <cuda_runtime.h>

#define LEAF_CAP 32
#define MAX_DEPTH 40
#define STACK_SIZE (64 + MAX_DEPTH * 8)   /* 384, igual que recorrido.c */
#define THREADS 128

#define CUDA_CHECK(x) do { cudaError_t e = (x); if (e != cudaSuccess) { \
    fprintf(stderr, "CUDA error %s:%d: %s\n", __FILE__, __LINE__, \
            cudaGetErrorString(e)); exit(1);} } while (0)

/* ---------------- Árbol plano en CPU (port de arbol.c) ---------------- */
struct Node {
    double cx, cy, cz, half;
    double comx, comy, comz, mass;
    int child[8];
    int leaf_start, leaf_count;
};

struct Tree {
    std::vector<Node> nodes;
    std::vector<int> leaf;
};

static int new_node(Tree &t) {
    Node nd; std::memset(&nd, 0, sizeof(nd));
    for (int i = 0; i < 8; i++) nd.child[i] = -1;
    nd.leaf_start = -1; nd.leaf_count = 0;
    t.nodes.push_back(nd);
    return (int)t.nodes.size() - 1;
}

static int build_node(Tree &t, int *ids, int n,
                      double cx, double cy, double cz, double half, int depth,
                      const double *px, const double *py, const double *pz,
                      const double *mass, int leaf_cap, int max_depth) {
    int id = new_node(t);
    double m = 0, sx = 0, sy = 0, sz = 0;
    for (int k = 0; k < n; k++) { int i = ids[k];
        m += mass[i]; sx += px[i]*mass[i]; sy += py[i]*mass[i]; sz += pz[i]*mass[i]; }
    Node &nd = t.nodes[id];
    nd.cx = cx; nd.cy = cy; nd.cz = cz; nd.half = half; nd.mass = m;
    nd.comx = m > 0 ? sx/m : cx; nd.comy = m > 0 ? sy/m : cy; nd.comz = m > 0 ? sz/m : cz;

    int same = 1;
    for (int k = 1; k < n; k++)
        if (px[ids[k]] != px[ids[0]] || py[ids[k]] != py[ids[0]] || pz[ids[k]] != pz[ids[0]]) { same = 0; break; }

    if (n <= leaf_cap || depth >= max_depth || same) {
        nd.leaf_start = (int)t.leaf.size(); nd.leaf_count = n;
        for (int k = 0; k < n; k++) t.leaf.push_back(ids[k]);
        return id;
    }
    int counts[8] = {0}, start[8] = {0};
    for (int k = 0; k < n; k++) {
        int i = ids[k];
        int o = (px[i] >= cx ? 1 : 0) | (py[i] >= cy ? 2 : 0) | (pz[i] >= cz ? 4 : 0);
        counts[o]++;
    }
    int acc = 0;
    for (int o = 0; o < 8; o++) { start[o] = acc; acc += counts[o]; }
    std::vector<int> tmp(n); int fill[8];
    for (int o = 0; o < 8; o++) fill[o] = start[o];
    for (int k = 0; k < n; k++) {
        int i = ids[k];
        int o = (px[i] >= cx ? 1 : 0) | (py[i] >= cy ? 2 : 0) | (pz[i] >= cz ? 4 : 0);
        tmp[fill[o]++] = i;
    }
    for (int o = 0; o < 8; o++) {
        if (counts[o] == 0) continue;
        double ox = (o & 1) ? 0.5 : -0.5, oy = (o & 2) ? 0.5 : -0.5, oz = (o & 4) ? 0.5 : -0.5;
        int c = build_node(t, &tmp[start[o]], counts[o],
                           cx + ox*half, cy + oy*half, cz + oz*half, half*0.5, depth+1,
                           px, py, pz, mass, leaf_cap, max_depth);
        t.nodes[id].child[o] = c;   /* re-tomar la referencia: vector pudo reubicarse */
    }
    return id;
}

static void build_tree(Tree &t, const double *px, const double *py, const double *pz,
                       const double *mass, int n, int leaf_cap, int max_depth) {
    double mnx=px[0],mny=py[0],mnz=pz[0],mxx=px[0],mxy=py[0],mxz=pz[0];
    for (int i=1;i<n;i++){ mnx=std::min(mnx,px[i]); mxx=std::max(mxx,px[i]);
        mny=std::min(mny,py[i]); mxy=std::max(mxy,py[i]);
        mnz=std::min(mnz,pz[i]); mxz=std::max(mxz,pz[i]); }
    double cx=0.5*(mnx+mxx), cy=0.5*(mny+mxy), cz=0.5*(mnz+mxz);
    double d=std::max(mxx-mnx,std::max(mxy-mny,mxz-mnz));
    double half=0.5*d; if (half<=0) half=1.0; half*=1.0+1e-9;
    std::vector<int> ids(n); for (int i=0;i<n;i++) ids[i]=i;
    t.nodes.clear(); t.leaf.clear(); t.nodes.reserve(1024);
    build_node(t, ids.data(), n, cx, cy, cz, half, 0, px, py, pz, mass, leaf_cap, max_depth);
}

/* ---------------- Kernel de fuerzas (recorrido con pila explícita) ---------------- */
__global__ void kernel_fuerzas(const double *px, const double *py, const double *pz,
                               const double *mass, int n,
                               const double *ccx, const double *ccy, const double *ccz,
                               const double *half, const int *child,
                               const double *comx, const double *comy, const double *comz,
                               const double *nmass, const int *lstart, const int *lcount,
                               const int *lpart, double theta, double eps2,
                               double *ax, double *ay, double *az) {
    int t = blockIdx.x * blockDim.x + threadIdx.x;
    if (t >= n) return;
    double xi = px[t], yi = py[t], zi = pz[t];
    double axi = 0, ayi = 0, azi = 0;
    int stack[STACK_SIZE]; int top = 0; stack[top++] = 0;
    while (top > 0) {
        int node = stack[--top];
        int cnt = lcount[node];
        if (cnt > 0) {
            int s = lstart[node];
            for (int k = 0; k < cnt; k++) {
                int j = lpart[s + k];
                if (j == t) continue;
                double dx = px[j]-xi, dy = py[j]-yi, dz = pz[j]-zi;
                double r2 = dx*dx + dy*dy + dz*dz + eps2;
                double inv = mass[j] / (r2 * sqrt(r2));
                axi += dx*inv; ayi += dy*inv; azi += dz*inv;
            }
            continue;
        }
        double dx = comx[node]-xi, dy = comy[node]-yi, dz = comz[node]-zi;
        double r2 = dx*dx + dy*dy + dz*dz + eps2;
        double hw = half[node];
        int inside = (fabs(xi-ccx[node]) <= hw) & (fabs(yi-ccy[node]) <= hw) & (fabs(zi-ccz[node]) <= hw);
        if (!inside && r2 > 0.0 && (2.0*hw/sqrt(r2) < theta)) {
            double inv = nmass[node] / (r2 * sqrt(r2));
            axi += dx*inv; ayi += dy*inv; azi += dz*inv;
        } else {
            for (int o = 0; o < 8; o++) { int c = child[node*8 + o]; if (c >= 0) stack[top++] = c; }
        }
    }
    ax[t] = axi; ay[t] = ayi; az[t] = azi;
}

/* ---------------- Utilidades numéricas ---------------- */
static unsigned long long rs;
static void set_seed(unsigned long long s) { rs = s ? s : 1; }
static double u01() { rs ^= rs << 13; rs ^= rs >> 7; rs ^= rs << 17; return ((rs >> 11) + 0.5) * (1.0/9007199254740992.0); }

static void direct_forces(const double *px,const double *py,const double *pz,const double *mass,
                          int n,double eps,double *ax,double *ay,double *az){
    double eps2=eps*eps;
    for(int i=0;i<n;i++){ double a=0,b=0,c=0;
        for(int j=0;j<n;j++){ if(j==i) continue;
            double dx=px[j]-px[i],dy=py[j]-py[i],dz=pz[j]-pz[i];
            double r2=dx*dx+dy*dy+dz*dz+eps2; double inv=mass[j]/(r2*sqrt(r2));
            a+=dx*inv; b+=dy*inv; c+=dz*inv; }
        ax[i]=a; ay[i]=b; az[i]=c; }
}
static double rel_error(const double *ax,const double *ay,const double *az,
                        const double *bx,const double *by,const double *bz,int n){
    double num=0,den=0;
    for(int i=0;i<n;i++){ double dx=ax[i]-bx[i],dy=ay[i]-by[i],dz=az[i]-bz[i];
        num+=dx*dx+dy*dy+dz*dz; den+=bx[i]*bx[i]+by[i]*by[i]+bz[i]*bz[i]; }
    return den>0? sqrt(num/den): sqrt(num);
}

int main(int argc, char **argv) {
    int n=20000, steps=20, mode=0, leaf=LEAF_CAP;
    double theta=0.5, eps=0.02, dt=0.005; unsigned long long seed=1; int dist=0;
    for (int i=1;i<argc;i++){
        if(!strcmp(argv[i],"--n")) n=atoi(argv[++i]);
        else if(!strcmp(argv[i],"--steps")) steps=atoi(argv[++i]);
        else if(!strcmp(argv[i],"--theta")) theta=atof(argv[++i]);
        else if(!strcmp(argv[i],"--eps")) eps=atof(argv[++i]);
        else if(!strcmp(argv[i],"--dt")) dt=atof(argv[++i]);
        else if(!strcmp(argv[i],"--seed")) seed=strtoull(argv[++i],0,10);
        else if(!strcmp(argv[i],"--leaf")) leaf=atoi(argv[++i]);
        else if(!strcmp(argv[i],"--mode")) mode=atoi(argv[++i]);
        else if(!strcmp(argv[i],"--dist")) dist=atoi(argv[++i]);
    }
    std::vector<double> px(n),py(n),pz(n),vx(n),vy(n),vz(n),mass(n);
    set_seed(seed);
    for(int i=0;i<n;i++){
        if(dist==1){ /* Plummer simple en esfera */ double u=u01();
            double r=0.2/sqrt(pow(u,-2.0/3.0)-1.0+1e-12);
            double z=2*u01()-1, ph=6.283185307179586*u01(), sr=sqrt(fmax(0,1-z*z));
            px[i]=r*sr*cos(ph); py[i]=r*sr*sin(ph); pz[i]=r*z; }
        else { px[i]=2*u01()-1; py[i]=2*u01()-1; pz[i]=2*u01()-1; }
        vx[i]=(u01()-0.5)*0.04; vy[i]=(u01()-0.5)*0.04; vz[i]=(u01()-0.5)*0.04;
        mass[i]=1.0/n;
    }

    /* subir árbol + estado a la GPU y calcular fuerzas */
    auto calcular = [&](double *AX, double *AY, double *AZ) {
        Tree tr; build_tree(tr, px.data(),py.data(),pz.data(),mass.data(),n,leaf,MAX_DEPTH);
        int m = (int)tr.nodes.size();
        std::vector<double> ccx(m),ccy(m),ccz(m),hh(m),cmx(m),cmy(m),cmz(m),nm(m);
        std::vector<int> ch(m*8),ls(m),lc(m);
        for(int i=0;i<m;i++){ ccx[i]=tr.nodes[i].cx; ccy[i]=tr.nodes[i].cy; ccz[i]=tr.nodes[i].cz; hh[i]=tr.nodes[i].half;
            cmx[i]=tr.nodes[i].comx; cmy[i]=tr.nodes[i].comy; cmz[i]=tr.nodes[i].comz; nm[i]=tr.nodes[i].mass;
            ls[i]=tr.nodes[i].leaf_start; lc[i]=tr.nodes[i].leaf_count;
            for(int o=0;o<8;o++) ch[i*8+o]=tr.nodes[i].child[o]; }
        int kl=(int)tr.leaf.size();
        double *d_px,*d_py,*d_pz,*d_mass,*d_ccx,*d_ccy,*d_ccz,*d_h,*d_cmx,*d_cmy,*d_cmz,*d_nm,*d_ax,*d_ay,*d_az;
        int *d_ch,*d_ls,*d_lc,*d_lp;
        CUDA_CHECK(cudaMalloc(&d_px,n*8)); CUDA_CHECK(cudaMalloc(&d_py,n*8)); CUDA_CHECK(cudaMalloc(&d_pz,n*8));
        CUDA_CHECK(cudaMalloc(&d_mass,n*8)); CUDA_CHECK(cudaMalloc(&d_ax,n*8)); CUDA_CHECK(cudaMalloc(&d_ay,n*8)); CUDA_CHECK(cudaMalloc(&d_az,n*8));
        CUDA_CHECK(cudaMalloc(&d_ccx,m*8)); CUDA_CHECK(cudaMalloc(&d_ccy,m*8)); CUDA_CHECK(cudaMalloc(&d_ccz,m*8));
        CUDA_CHECK(cudaMalloc(&d_h,m*8)); CUDA_CHECK(cudaMalloc(&d_cmx,m*8)); CUDA_CHECK(cudaMalloc(&d_cmy,m*8)); CUDA_CHECK(cudaMalloc(&d_cmz,m*8)); CUDA_CHECK(cudaMalloc(&d_nm,m*8));
        CUDA_CHECK(cudaMalloc(&d_ch,m*8*sizeof(int))); CUDA_CHECK(cudaMalloc(&d_ls,m*sizeof(int))); CUDA_CHECK(cudaMalloc(&d_lc,m*sizeof(int)));
        CUDA_CHECK(cudaMalloc(&d_lp,(kl>0?kl:1)*sizeof(int)));
        cudaMemcpy(d_px,px.data(),n*8,cudaMemcpyHostToDevice); cudaMemcpy(d_py,py.data(),n*8,cudaMemcpyHostToDevice); cudaMemcpy(d_pz,pz.data(),n*8,cudaMemcpyHostToDevice);
        cudaMemcpy(d_mass,mass.data(),n*8,cudaMemcpyHostToDevice);
        cudaMemcpy(d_ccx,ccx.data(),m*8,cudaMemcpyHostToDevice); cudaMemcpy(d_ccy,ccy.data(),m*8,cudaMemcpyHostToDevice); cudaMemcpy(d_ccz,ccz.data(),m*8,cudaMemcpyHostToDevice);
        cudaMemcpy(d_h,hh.data(),m*8,cudaMemcpyHostToDevice); cudaMemcpy(d_cmx,cmx.data(),m*8,cudaMemcpyHostToDevice);
        cudaMemcpy(d_cmy,cmy.data(),m*8,cudaMemcpyHostToDevice); cudaMemcpy(d_cmz,cmz.data(),m*8,cudaMemcpyHostToDevice); cudaMemcpy(d_nm,nm.data(),m*8,cudaMemcpyHostToDevice);
        cudaMemcpy(d_ch,ch.data(),m*8*sizeof(int),cudaMemcpyHostToDevice); cudaMemcpy(d_ls,ls.data(),m*sizeof(int),cudaMemcpyHostToDevice); cudaMemcpy(d_lc,lc.data(),m*sizeof(int),cudaMemcpyHostToDevice);
        if(kl>0) cudaMemcpy(d_lp,tr.leaf.data(),kl*sizeof(int),cudaMemcpyHostToDevice);
        int blocks=(n+THREADS-1)/THREADS;
        kernel_fuerzas<<<blocks,THREADS>>>(d_px,d_py,d_pz,d_mass,n, d_ccx,d_ccy,d_ccz,d_h,d_ch,d_cmx,d_cmy,d_cmz,d_nm,d_ls,d_lc,d_lp, theta, eps*eps, d_ax,d_ay,d_az);
        CUDA_CHECK(cudaGetLastError()); CUDA_CHECK(cudaDeviceSynchronize());
        cudaMemcpy(AX,d_ax,n*8,cudaMemcpyDeviceToHost); cudaMemcpy(AY,d_ay,n*8,cudaMemcpyDeviceToHost); cudaMemcpy(AZ,d_az,n*8,cudaMemcpyDeviceToHost);
        cudaFree(d_px);cudaFree(d_py);cudaFree(d_pz);cudaFree(d_mass);cudaFree(d_ax);cudaFree(d_ay);cudaFree(d_az);
        cudaFree(d_ccx);cudaFree(d_ccy);cudaFree(d_ccz);cudaFree(d_h);cudaFree(d_cmx);cudaFree(d_cmy);cudaFree(d_cmz);cudaFree(d_nm);
        cudaFree(d_ch);cudaFree(d_ls);cudaFree(d_lc);cudaFree(d_lp);
        return m;
    };

    std::vector<double> ax(n),ay(n),az(n);
    if (mode==1) {
        int m=calcular(ax.data(),ay.data(),az.data());
        std::vector<double> dx(n),dy(n),dz(n);
        direct_forces(px.data(),py.data(),pz.data(),mass.data(),n,eps,dx.data(),dy.data(),dz.data());
        double err=rel_error(ax.data(),ay.data(),az.data(),dx.data(),dy.data(),dz.data(),n);
        printf("validacion CUDA: N=%d theta=%.3f nodos=%d\n  error_rel_fuerza = %.3e\n",n,theta,m,err);
        return 0;
    }

    cudaEvent_t e0,e1; cudaEventCreate(&e0); cudaEventCreate(&e1);
    int m=calcular(ax.data(),ay.data(),az.data());
    float total=0;
    for(int s=0;s<steps;s++){
        for(int i=0;i<n;i++){ vx[i]+=0.5*dt*ax[i]; vy[i]+=0.5*dt*ay[i]; vz[i]+=0.5*dt*az[i];
            px[i]+=dt*vx[i]; py[i]+=dt*vy[i]; pz[i]+=dt*vz[i]; }
        cudaEventRecord(e0);
        m=calcular(ax.data(),ay.data(),az.data());
        cudaEventRecord(e1); cudaEventSynchronize(e1);
        float ms=0; cudaEventElapsedTime(&ms,e0,e1); total+=ms;
        for(int i=0;i<n;i++){ vx[i]+=0.5*dt*ax[i]; vy[i]+=0.5*dt*ay[i]; vz[i]+=0.5*dt*az[i]; }
    }
    printf("N=%d steps=%d nodos=%d theta=%.3f\n  t_force_kernel_total=%.3fs (media %.2f ms/paso)\n", n,steps,m,theta,total/1e3f,total/(float)steps);
    return 0;
}
