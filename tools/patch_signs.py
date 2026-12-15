# -*- coding: utf-8 -*-
"""v0.9 빌드본 EVENT.DAT 위에 나중에 고친 표지판만 덮어씀(2026-12-15 케드론·필리포) — tools/build_install.sh 가 EVENT 복사 뒤에 부름
  그림 = my files/한글화/event<번호>_ko.png (tools/ui_render.py + work/trans/ui_sign<번호>.tsv)"""
import os, sys, shutil
import build_event as B
FIX = (105, 107)


def main():
    orig = open(os.path.join(B.SRC, 'EVENT.DAT'), 'rb').read(); offs = B.pvrt_offsets(orig)
    d2 = open(os.path.join(B.ROOT, 'work', 'disc2', 'EVENT.DAT'), 'rb').read()
    t = sys.argv[1] if len(sys.argv) > 1 else os.path.join(B.BUILD, 'EVENT.DAT')
    data = bytearray(open(t, 'rb').read()); assert len(data) == len(orig); os.makedirs(B.TMP, exist_ok=True)
    try:
        for n in FIX:
            o = offs[n]; old = orig[o:o + B.PVR_SIZE]
            assert B.encode(os.path.join(B.EXT, '%03d.png' % n), 'o%03d' % n) == old, n
            assert old not in d2, '디스크 2 에도 같은 표지판이 있음 %d' % n
            data[o:o + B.PVR_SIZE] = B.encode(os.path.join(B.KO, 'event%03d_ko.png' % n), 'k%03d' % n)
            print('표지판 %03d → 0x%X' % (n, o))
    finally: shutil.rmtree(B.TMP, ignore_errors=True)
    open(t, 'wb').write(data)


if __name__ == '__main__': main()
