"""Folha de quadros para marcar onde o pregador está. Uso: python ferramentas/quadros.py <video em midia/videos> <ini_s> <fim_s>
Um quadro a cada 3 s, com o segundo escrito e linhas a cada 10% da largura."""
import subprocess, sys
from pathlib import Path

R = Path(__file__).resolve().parents[1]
video, ini, fim = sys.argv[1], float(sys.argv[2]), float(sys.argv[3])
n = max(1, int((fim - ini) // 3) + 1)
saida = R / ".cache" / "quadros.jpg"
saida.parent.mkdir(exist_ok=True)
vf = (f"fps=1/3:round=up,scale=480:-2,drawgrid=w=iw/10:h=ih:c=white@0.4,"
      f"drawtext=fontfile=C\\\\:/Windows/Fonts/arial.ttf:text='%{{pts\\:hms\\:{ini}}}':fontcolor=yellow:fontsize=22,tile=4x{(n + 3) // 4}")
subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", str(ini), "-t", str(fim - ini), "-i", str(R / "midia/videos" / video),
                "-vf", vf, "-frames:v", "1", str(saida)], check=True)
print(saida)
