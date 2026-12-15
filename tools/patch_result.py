# -*- coding: utf-8 -*-
"""전투 결과 화면 글자판(PARAMETA.DAT 0x1BFDD0, 256×256 ARGB1555 트위들) 한글 — 2026-12-15 하스피 스샷(이월·커맨드 시간·턴 수)
  화면 = 가로 1:1 · 세로 2배 → 세로 2배로 그려 반으로 줄임. 색 = 원문 낱말의 줄별 가장 밝은 색(주황 그라데이션), 테두리 = 원문 어두운 색 1px(불투명), 가장자리는 테두리 색과 섞음(알파 1비트)
  콜론과 영어는 원본 그대로. 두 디스크 PARAMETA 는 같은 파일(build_install.sh 가 build → build2 복사)
  python tools/patch_result.py [PARAMETA.DAT]  (기본 work/build/PARAMETA.DAT)"""
import os, sys
import numpy as np, cv2
from PIL import Image, ImageDraw, ImageFont
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE); sys.path.insert(0, HERE)
from twiddle import detwiddle_indices
OFF = 0x1BFDD0; I = np.array(detwiddle_indices(256, 256), np.int64); FONT = r'C:\claude\utils\font\nanum-gothic\NanumGothic.ttf'; SS = 6
JOBS = [('이월', (0, 112, 106, 128)), ('커맨드 시간', (0, 161, 145, 175)), ('턴 수', (0, 176, 100, 192))]     # (x0, y0, x1, y1) 끝 제외 — 콜론 앞까지


def read(d): return np.frombuffer(bytes(d), '<u2', 65536, OFF + 16)[I].reshape(256, 256).copy()


def rgb(a): return np.stack([(a >> s & 31) << 3 for s in (10, 5, 0)], -1).astype(float)


def draw(t):
    o = t.copy(); c = rgb(t); op = t >> 15 > 0; lum = c.sum(-1) * op
    for s, (x0, y0, x1, y1) in JOBS:
        sub = lum[y0:y1, x0:x1]; rows = [c[y0 + r, x0 + int(sub[r].argmax())] if sub[r].max() > 330 else None for r in range(y1 - y0)]
        known = [r for r, v in enumerate(rows) if v is not None]; col = np.array([rows[min(known, key=lambda k: abs(k - r))] for r in range(len(rows))])
        dark = c[y0:y1, x0:x1][(op[y0:y1, x0:x1]) & (sub < 60)]; edge = np.median(dark, 0) if len(dark) else np.zeros(3)
        o[y0:y1, x0:x1] = 0
        H = y1 - y0; h = H - 3; f = ImageFont.truetype(FONT, 30 * SS); im = Image.new('L', (len(s) * 34 * SS, 48 * SS)); ImageDraw.Draw(im).text((6 * SS, 4 * SS), s, font=f, fill=255)
        a = np.array(im); ys, xs = np.where(a > 60); a = a[ys.min():ys.max() + 1, xs.min():xs.max() + 1]
        dh = 2 * h; w = int(round(a.shape[1] * dh / a.shape[0] * 1.14)); cov = cv2.resize(a, (w, h), interpolation=cv2.INTER_AREA) / 255.
        assert w + 2 <= x1 - x0, (s, w)
        C = np.zeros((H, x1 - x0)); C[1:1 + h, 1:1 + w] = np.clip((cov - .1) * 1.75, 0, 1)
        ink = C > 0.12; ol = cv2.dilate(ink.astype(np.uint8), np.ones((3, 3), np.uint8)) > 0
        px = edge * (1 - C[..., None]) + col[:, None] * C[..., None]; v = (px / 8).round().clip(0, 31).astype(np.uint16)
        new = 0x8000 | v[..., 0] << 10 | v[..., 1] << 5 | v[..., 2]; o[y0:y1, x0:x1] = np.where(ol, new, 0)
    return o


def main():
    sys.stdout.reconfigure(encoding='utf-8')
    p = sys.argv[1] if len(sys.argv) > 1 else os.path.join(ROOT, 'work', 'build', 'PARAMETA.DAT')
    org = open(os.path.join(ROOT, 'work', 'disc1', 'PARAMETA.DAT'), 'rb').read(); d = bytearray(open(p, 'rb').read()); assert len(d) == len(org)
    assert org[OFF:OFF + 4] == b'PVRT'; new = draw(read(org)); raw = np.empty(65536, '<u2'); raw[I] = new.reshape(-1)
    d[OFF + 16:OFF + 16 + 131072] = raw.tobytes(); open(p, 'wb').write(d); print('결과 화면 글자판 한글 3곳')


if __name__ == '__main__': main()
