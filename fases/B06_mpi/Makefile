# Makefile — Barnes-Hut con MPI (B06)
#
# Requiere MPI (mpicc/mpiexec). En Windows nativo no suele haber MPI; usar WSL2:
#   sudo apt-get install -y mpich        # o openmpi
#   make
#   mpiexec -n 4 ./bh_mpi --n 20000 --steps 20 --mode 0
#
# En esta máquina Windows NO hay mpicc/mpiexec instalados: compilación y
# ejecución quedaron NO VERIFICADO (ver README de cada subfase).

MPICC  ?= mpicc
CFLAGS ?= -O2 -std=c11 -Wall -Wextra
SRCS   := $(wildcard src/*.c)
BIN    := bh_mpi

$(BIN): $(SRCS) src/bh.h
	$(MPICC) $(CFLAGS) -o $@ $(SRCS) -lm

clean:
	rm -f $(BIN)

.PHONY: clean
