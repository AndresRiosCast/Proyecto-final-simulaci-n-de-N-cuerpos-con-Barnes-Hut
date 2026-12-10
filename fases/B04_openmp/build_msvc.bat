@echo off
REM build_msvc.bat — compila la versión C/OpenMP con MSVC (Windows, sin gcc).
REM Uso:  build_msvc.bat            (release)
REM       build_msvc.bat asan       (AddressSanitizer)
setlocal
set VCVARS="C:\Program Files (x86)\Microsoft Visual Studio\2022\BuildTools\VC\Auxiliary\Build\vcvars64.bat"
if not exist %VCVARS% (
  echo [ERROR] No se encontro vcvars64.bat. Ajusta la ruta.
  exit /b 1
)
call %VCVARS% >nul 2>&1

set SRC=src\util.c src\particionado.c src\arbol.c src\recorrido.c src\integracion.c src\main.c

if /I "%1"=="asan" (
  cl /nologo /O1 /Zi /openmp /fsanitize=address /Fe:bh_omp_asan.exe %SRC%
) else (
  cl /nologo /O2 /openmp /Fe:bh_omp.exe %SRC%
)
endlocal
