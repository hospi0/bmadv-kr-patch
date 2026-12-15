# -*- coding: utf-8 -*-
r"""드캐 대본 표(scen_full.tsv) ↔ 드캐 원문 구조 전수 대조(2026-12-15 하스피 «번역을 갖다 쓴 게 문제면 들여쓰기·줄바꿈·토큰 문제가 더 있을 수»)
  원문 명령 종류(대사 0x15 · 나레이션 0x14 · 선택지 등)별로: 앞뒤 줄바꿈 · 빈 줄 · 줄 첫머리 들여쓰기 · 이름 토큰 · 【】 · 끝 공백 · 선택지 줄 수
  → work/review/dc_구조검사_1215.tsv"""
import os, sys, re, collections, csv
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE); sys.path.insert(0, HERE)
import psi2
from extract_new_tsv import dec, KIND


def main():
    sys.stdout.reconfigure(encoding='utf-8')
    kind = {}
    for disc in ('disc1', 'disc2'):
        d = open(os.path.join(ROOT, 'work', disc, 'SCENARIO.DAT'), 'rb').read()
        for i, blk, base in psi2.entries(d):
            L, p, e = psi2.disasm(blk)
            for s, e2, info in L:
                if info['text']: kind.setdefault(dec(blk, *info['text']), (KIND.get(info['op'], '기타'), info['op']))
    rows = [l.split('\t') for l in open(os.path.join(ROOT, 'work', 'trans', 'scen_full.tsv'), encoding='utf-8').read().splitlines()[1:]]
    out = []; cnt = collections.Counter()
    for r in rows:
        ja, ko, src = r[0], r[1], r[2] if len(r) > 2 else ''
        if not ko or ko == ja: continue
        k = kind.get(ja, ('?', None))
        jl, kl = ja.split('⏎'), ko.split('⏎')
        probs = []
        if ja.startswith('⏎') != ko.startswith('⏎'): probs.append('앞 줄바꿈')
        if ja.endswith('⏎') != ko.endswith('⏎'): probs.append('뒤 줄바꿈')
        if ('⏎⏎' in ja) != ('⏎⏎' in ko): probs.append('빈 줄')
        jt = re.findall(r'ｰ.|\{B00[01]\}', ja); kt = re.findall(r'\{B00[01]\}', ko)
        if len(jt) != len(kt): probs.append('이름 토큰 %d≠%d' % (len(jt), len(kt)))
        if ja.count('【') != ko.count('【'): probs.append('화자 줄')
        if ko != ko.rstrip('　 ') and ja == ja.rstrip('　 '): probs.append('끝 공백')
        if k[0] not in ('대사', '나레이션') and len(kl) != len(jl): probs.append('선택지·기타 줄 수 %d≠%d' % (len(jl), len(kl)))
        # 줄 첫머리 들여쓰기: 원문 첫 줄이 들여쓰기 없는데 번역 첫 줄 들여쓰기 / 반대(첫 줄만 — 뒷줄은 다시 접기로 바뀜)
        ji = len(re.match(r'^　*', jl[0]).group(0)); ki = len(re.match(r'^[　 ]*', kl[0]).group(0))
        if (ji == 0) != (ki == 0) and k[0] != '선택항목': probs.append('첫 줄 들여쓰기 %d→%d' % (ji, ki))
        for p in probs:
            cnt[(p.split(' ')[0] if not p.startswith('첫') else '첫 줄 들여쓰기', src)] += 1
            out.append((p, k[0], src, ja, ko))
    pth = os.path.join(ROOT, 'work', 'review', 'dc_구조검사_1215.tsv')
    with open(pth, 'w', encoding='utf-8-sig', newline='') as fo:
        w = csv.writer(fo, delimiter='\t'); w.writerow(['문제', '종류', '출처', 'JP', 'KO']); w.writerows(out)
    for k2, v in sorted(cnt.items(), key=lambda t: -t[1]): print(v, k2)
    print('→', pth)


if __name__ == '__main__':
    main()
