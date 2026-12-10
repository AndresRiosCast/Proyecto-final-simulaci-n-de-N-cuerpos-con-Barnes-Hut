#!/usr/bin/env python3
"""Renderiza la simulación Barnes-Hut a PNG (zlib puro) y ensambla MP4/GIF.

Sin matplotlib ni PIL: escribe PNG a mano y usa ffmpeg para el video.
La demo interactiva es `nbody.html`; esto genera un artefacto para el informe.

Uso:
    python visualizacion/render_gif.py --n 3000 --frames 120 --out visualizacion/nbody
Produce visualizacion/frames/*.png y visualizacion/nbody.mp4 (+ nbody.gif).
"""

import argparse
import shutil
import struct
import subprocess
import sys
import zlib
from pathlib import Path

import numpy as np

FASES = Path(__file__).resolve().parents[1] / "fases"
sys.path.insert(0, str(FASES / "B02_arquitectura"))
sys.path.insert(0, str(FASES / "B03_python" / "nucleo"))

from comun import arbol  # noqa: E402
from vectorizado import aceleraciones_vectorizado  # noqa: E402
import gif_puro  # noqa: E402


def galaxia_colision(n, seed, sep=2.4, radio=1.0):
    """Dos discos galácticos que se aproximan; velocidad circular interna."""
    rng = np.random.default_rng(seed)
    mitades = [n // 2, n - n // 2]
    pos_todo, vel_todo, mas_todo = [], [], []
    for k, (cuenta, lado) in enumerate(zip(mitades, (-1.0, 1.0))):
        if cuenta == 0:
            continue
        r = radio * np.sqrt(rng.uniform(1e-4, 1.0, cuenta))
        ang = rng.uniform(0.0, 2.0 * np.pi, cuenta)
        z = rng.normal(0.0, 0.03, cuenta)
        pos = np.column_stack([r * np.cos(ang), r * np.sin(ang), z])
        pos[:, 0] += lado * sep
        mas = np.full(cuenta, 0.5 / cuenta)
        orden = np.argsort(r)
        m_enc = np.cumsum(mas[orden])
        v = np.sqrt(np.clip(m_enc, 1e-9, None) / np.clip(r[orden], 1e-6, None))
        vt = np.zeros(cuenta)
        vt[orden] = v
        vel = np.column_stack([-np.sin(ang) * vt, np.cos(ang) * vt, np.zeros(cuenta)])
        vel[:, 0] += -lado * 0.22          # aproximación mutua
        vel[:, 1] += 0.10 * lado           # momento angular -> no colisión frontal
        mas[orden[0]] = 0.5 * 2.5           # núcleo pesado
        pos_todo.append(pos)
        vel_todo.append(vel)
        mas_todo.append(mas)
    return np.vstack(pos_todo), np.vstack(vel_todo), np.concatenate(mas_todo)


def escribir_png(ruta, img):
    """Escribe un arreglo (h,w,3) uint8 como PNG RGB usando solo zlib."""
    h, w, _ = img.shape
    raw = b"".join(b"\x00" + img[y].tobytes() for y in range(h))

    def chunk(tipo, datos):
        return (struct.pack(">I", len(datos)) + tipo + datos
                + struct.pack(">I", zlib.crc32(tipo + datos) & 0xFFFFFFFF))

    ihdr = struct.pack(">IIBBBBB", w, h, 8, 2, 0, 0, 0)
    idat = zlib.compress(raw, 6)
    with open(ruta, "wb") as f:
        f.write(b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr)
                + chunk(b"IDAT", idat) + chunk(b"IEND", b""))


def render_frame(pos, vel, w, h, escala, angulo):
    """Proyecta y colorea por rapidez con mezcla aditiva (glow)."""
    img = np.zeros((h, w, 3), dtype=np.float64)
    ca, sa = np.cos(angulo), np.sin(angulo)
    x = pos[:, 0] * ca + pos[:, 2] * sa
    z = -pos[:, 0] * sa + pos[:, 2] * ca
    tilt = 0.55
    y = pos[:, 1] * np.cos(tilt) - z * np.sin(tilt)
    prof = z + 6.0
    f = escala / np.clip(prof, 0.5, None)
    sx = (w * 0.5 + x * f).astype(np.int64)
    sy = (h * 0.5 + y * f).astype(np.int64)
    rapidez = np.linalg.norm(vel, axis=1)
    rapidez = rapidez / (rapidez.max() + 1e-9)
    valido = (sx >= 1) & (sx < w - 1) & (sy >= 1) & (sy < h - 1)
    for i in np.flatnonzero(valido):
        b = 0.35 + 0.65 * rapidez[i]
        r = int(120 + 135 * rapidez[i])
        g = int(160 * (1.0 - rapidez[i]) + 200 * rapidez[i])
        bl = int(255 * (1.0 - 0.5 * rapidez[i]))
        for dx, dy, wgt in ((0, 0, 1.0), (1, 0, 0.35), (-1, 0, 0.35), (0, 1, 0.35), (0, -1, 0.35)):
            px, py = sx[i] + dx, sy[i] + dy
            img[py, px, 0] += r * b * wgt
            img[py, px, 1] += g * b * wgt
            img[py, px, 2] += bl * b * wgt
    img = 255.0 * (1.0 - np.exp(-img / 255.0))  # tonemap
    return np.clip(img, 0, 255).astype(np.uint8)


def generar(n, frames, steps, dt, epsilon, theta, out_base, w=520, h=520):
    out_base = Path(out_base)
    frames_dir = out_base.parent / "frames"
    if frames_dir.exists():
        for f in frames_dir.glob("*.png"):
            f.unlink()
    frames_dir.mkdir(parents=True, exist_ok=True)

    pos, vel, mas = galaxia_colision(n, 2026)
    print(f"render: N={n} frames={frames} steps/frame={steps}")
    escala = 0.9 * min(w, h) / 5.0
    imgs = []
    for f in range(frames):
        for _ in range(steps):
            tree = arbol.construir(pos, mas)
            acc = aceleraciones_vectorizado(tree, theta, epsilon)
            vel += dt * acc
            pos += dt * vel
        img = render_frame(pos, vel, w, h, escala, angulo=0.25 + 0.004 * f)
        escribir_png(frames_dir / f"frame_{f:04d}.png", img)
        imgs.append(img)
        if f % 20 == 0:
            print(f"  frame {f}/{frames}")

    gif = str(out_base) + ".gif"
    print("  codificando GIF (LZW puro)...")
    gif_puro.escribir_gif(gif, imgs, delay_cs=4)
    print(f"GIF listo: {gif}")

    ffmpeg = shutil.which("ffmpeg")
    if ffmpeg:
        mp4 = str(out_base) + ".mp4"
        subprocess.run([ffmpeg, "-y", "-framerate", "24", "-i", str(frames_dir / "frame_%04d.png"),
                        "-vf", "format=yuv420p", "-c:v", "libx264", "-crf", "20", mp4],
                       check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        print(f"MP4 listo: {mp4}")
    else:
        print("ffmpeg no disponible: GIF + PNG generados (suficiente para ver).")


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--n", type=int, default=3000)
    p.add_argument("--frames", type=int, default=120)
    p.add_argument("--steps", type=int, default=3)
    p.add_argument("--dt", type=float, default=3e-3)
    p.add_argument("--epsilon", type=float, default=0.03)
    p.add_argument("--theta", type=float, default=0.6)
    p.add_argument("--out", default=str(Path(__file__).resolve().parent / "nbody"))
    a = p.parse_args()
    generar(a.n, a.frames, a.steps, a.dt, a.epsilon, a.theta, a.out)


if __name__ == "__main__":
    main()
