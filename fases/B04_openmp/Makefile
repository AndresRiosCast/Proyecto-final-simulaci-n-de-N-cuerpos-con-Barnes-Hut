# Makefile — Barnes-Hut C + OpenMP (B04)
#
# Compilación (gcc / MinGW):
#   make            -> binario bh_omp
#   make build-asan -> ASan + UBSan (memoria y comportamiento indefinido)
#   make build-tsan -> ThreadSanitizer (carreras de datos)
#   make clean
#
# En Windows con MSVC usa build_msvc.bat (no hay gcc instalado en esta máquina).

CC      ?= gcc
CFLAGS  ?= -O2 -std=c11 -fopenmp -Wall -Wextra
LDLIBS  ?= -lm
SRCS    := $(wildcard src/*.c)
BIN     := bh_omp

$(BIN): $(SRCS) src/bh.h
	$(CC) $(CFLAGS) -o $@ $(SRCS) $(LDLIBS)

build-asan: $(SRCS) src/bh.h
	$(CC) -O1 -g -std=c11 -fopenmp -fsanitize=address,undefined -fno-omit-frame-pointer \
		-o bh_omp_asan $(SRCS) $(LDLIBS)

build-tsan: $(SRCS) src/bh.h
	$(CC) -O1 -g -std=c11 -fopenmp -fsanitize=thread \
		-o bh_omp_tsan $(SRCS) $(LDLIBS)

clean:
	rm -f $(BIN) bh_omp_asan bh_omp_tsan

.PHONY: clean build-asan build-tsan
