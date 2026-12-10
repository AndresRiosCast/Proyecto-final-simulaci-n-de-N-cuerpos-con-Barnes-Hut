# Makefile — Barnes-Hut C + pthreads (B05)
#
# gcc/clang (Linux/WSL/MinGW con pthreads):
#   make            -> binario bh_threads (pthreads reales)
#   make build-asan -> ASan + UBSan
#   make build-tsan -> ThreadSanitizer
#   make clean
#
# Windows/MSVC (sin pthreads): usar build_msvc.bat -> usa CreateThread (mismo
# algoritmo, hilos nativos de Windows). Ver README §entorno.

CC      ?= gcc
CFLAGS  ?= -O2 -std=c11 -pthread -Wall -Wextra
LDLIBS  ?= -lm -pthread
SRCS    := $(wildcard src/*.c)
BIN     := bh_threads

$(BIN): $(SRCS) src/bh.h
	$(CC) $(CFLAGS) -o $@ $(SRCS) $(LDLIBS)

build-asan: $(SRCS) src/bh.h
	$(CC) -O1 -g -std=c11 -pthread -fsanitize=address,undefined -fno-omit-frame-pointer \
		-o bh_threads_asan $(SRCS) $(LDLIBS)

build-tsan: $(SRCS) src/bh.h
	$(CC) -O1 -g -std=c11 -pthread -fsanitize=thread \
		-o bh_threads_tsan $(SRCS) $(LDLIBS)

clean:
	rm -f $(BIN) bh_threads_asan bh_threads_tsan

.PHONY: clean build-asan build-tsan
