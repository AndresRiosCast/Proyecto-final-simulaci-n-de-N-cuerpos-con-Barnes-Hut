@echo off
REM build_msvc.bat — compila la versión de hilos (B05) con MSVC (Windows).
REM En Windows no hay pthreads: main_threads.c usa CreateThread (mismo algoritmo).
REM Uso:  build_msvc.bat          (release)
REM       build_msvc.bat asan     (AddressSanitizer)
setlocal
set VCVARS="C:\Program Files (x86)\Microsoft Visual Studio\2022\BuildTools\VC\Auxiliary\Build\vcvars64.bat"
if not exist %VCVARS% (
  echo [ERROR] No se encontro vcvars64.bat. Ajusta la ruta.
  exit /b 1
)
call %VCVARS% >nul 2>&1

set SRC=src\util.c src\particionado.c src\arbol.c src\recorrido.c src\integracion.c src\main_threads.c

if /I "%1"=="asan" (
  cl /nologo /O1 /Zi /fsanitize=address /Fe:bh_threads_asan.exe %SRC%
) else (
  cl /nologo /O2 /Fe:bh_threads.exe %SRC%
)
endlocal
