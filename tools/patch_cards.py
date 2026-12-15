# -*- coding: utf-8 -*-
"""전투 소개 카드(MAP.DAT SCL 640×240, 두 디스크 55자리) 한글 그림 넣기 — 그림 = work/battle_card_out/<번호>.npy(tools/battle_card/all.py 로 그림, work/card 에서 실행)
  자리 = work/trans/battle_cards.tsv. 원본 work/discN/MAP.DAT → <출력>/MAP.DAT (크기 그대로)
  python tools/patch_cards.py disc1 work/build  ·  인자 없으면 메모리 시험만"""
import os, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE); sys.path.insert(0, HERE)
import scl_ko as K, scl_screen as S


def u16(a): a = a.astype(np.uint16); return (a[..., 0] >> 3) << 11 | (a[..., 1] >> 2) << 5 | a[..., 2] >> 3


def make(disc):
    o = open(os.path.join(ROOT, 'work', disc, 'MAP.DAT'), 'rb').read(); d = bytearray(o); pv = S.pvrt_index(o); n = 0; rng = []
    for l in open(os.path.join(ROOT, 'work', 'trans', 'battle_cards.tsv'), encoding='utf-8').read().splitlines()[1:]:
        c = l.split('\t'); scr = u16(np.load(os.path.join(ROOT, 'work', 'battle_card_out', '%02d.npy' % int(c[0]))))
        for pl in c[1].split():
            a, p = pl.split(':'); p = int(p, 16)
            if a != disc: continue
            info = K.read(bytes(d), p, pv); K.write(d, info, scr); back = K.read(bytes(d), p, pv)['screen']
            assert (back == scr).all(), (disc, hex(p)); n += 1; rng.append((p, max(info['pvrt']) + 16 + 131072))
    assert len(d) == len(o)
    a = np.frombuffer(o, np.uint8) != np.frombuffer(bytes(d), np.uint8); m = np.zeros(len(o), bool)
    for x, y in rng: m[x:y] = True
    assert not (a & ~m).any(), '카드 밖이 바뀜'
    return bytes(d), n


if __name__ == '__main__':
    for disc in ([sys.argv[1]] if len(sys.argv) > 1 else ('disc1', 'disc2')):
        d, n = make(disc); print(disc, '카드', n, '자리 · 되읽기 같음 · 카드 밖 변화 없음 ·', len(d), 'B')
        if len(sys.argv) > 2: open(os.path.join(sys.argv[2], 'MAP.DAT'), 'wb').write(d)
