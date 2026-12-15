# -*- coding: utf-8 -*-
r"""드캐 대본 전면 재번역 표 (2026-12-14 밤, 하스피 «드림캐스트판은 새 번역으로 빌드») — 두 디스크 SCENARIO 글 명령의 고유 원문 → 한글
  출처 차례:
    ① 새 번역 work/trans/new_ko.tsv(하스피 3,312줄, tools/merge_new.py 병합본)
    ② 비슷한 줄 my files/tsv/bmadv_sim_*.tsv KO(1,306줄, 새턴 번역을 드캐 원문에 맞춰 옮긴 것)
    ③ 새턴에 있는 줄 = 새턴 병합본(blackmatrix data/trans/scen_ko.tsv):
       a 정규화 원문이 새턴 한 줄과 같음 → 그 번역(드캐에 화자 줄이 없으면 【】 줄 뺌)
       b 새턴 대본 차례로 이어진 2~4줄을 합친 것과 같음 → 번역을 이어 붙임
       c 새턴 한 줄의 «이어진 몇 줄»과 같음(원문·번역 줄 수 같을 때) → 그 번역 줄
    ④ 그래도 없으면 옛 드캐 번역(work/trans/SCENARIO_text.tsv, 축약판)
  드캐 꼴로: 반각 영숫자·부호 → 전각 · 공백 → 전각 공백 · 줄 폭 18칸(넘으면 다시 접기) · 쪽 나눔은 빌더
  출력 work/trans/scen_full.tsv (JP · KO · 출처) + 출처별 수
  python tools/dc_full_ko.py"""
import os, sys, re, glob, collections
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE); sys.path.insert(0, HERE)
SS = r'C:/claude/project/blackmatrix-kr-patch'; sys.path.insert(1, SS + '/tools')
import psi2, dc_match, merge_scen as M
from extract_new_tsv import dec, KIND
OUT = os.path.join(ROOT, 'work', 'trans', 'scen_full.tsv'); W = 18
norm = dc_match.norm


def dcize(ko):
    """반각 → 전각(드캐 글꼴은 cp932 2바이트만) · 공백 → 전각 공백"""
    ko = ko.replace('ｰ\x00', '{B000}').replace('ｰ\x01', '{B001}')       # 이름 변수 워드 B000/B001 (dec 가 cp932 로 «ｰ»+제어 문자로 풀어 둔 것)
    out = []
    for part in re.split(r'(\{[0-9A-F]{4}\})', ko):                  # {B000} 같은 이름 변수 토큰은 그대로
        if re.fullmatch(r'\{[0-9A-F]{4}\}', part): out.append(part); continue
        out.append(_dc(part))
    return ''.join(out)


def _dc(ko):
    out = []
    for c in ko:
        if c == ' ': out.append('　')
        elif c == '~': out.append('～')
        elif '!' <= c <= '}' : out.append(chr(ord(c) + 0xFEE0))
        elif c == '·': out.append('・')
        else: out.append(c)
    return ''.join(out)


def rewrap(ko):
    ls = []
    for x in ko.split('⏎'):
        if len(x) <= W: ls.append(x); continue
        ind = '　' if x.startswith('　') else ''
        M.WIDTH = W - len(ind)
        ws = M.wrap(x.lstrip('　').replace('　', ' ')); M.WIDTH = 17
        ls += [ind + y.replace(' ', '　') for y in ws]
    return '⏎'.join(ls)


def align_brackets(ja, ko):
    """★드캐 원문 부호에 맞춤(2026-12-15 하스피 «용어 다시 점검» 중 발견, 새턴에서 가져온 1,260줄)
    새턴 번역은 새턴 원문 『』 강조를 따르는데 드캐 원문은 강조가 없거나 「」 · 속말 （ ） 은 새턴 번역에 없음.
    → 원문에 『 없으면 『』 빼기 · 원문이 「」 만 쓰고 개수 같으면 『』→「」 · 원문 전체가 （…）이면 감싸기(이어지는 줄 들여쓰기 원문대로)
    돌려줌 (새 번역, 남은 어긋남 목록)"""
    nj, nk = ja.count('『'), ko.count('『')
    if nj == 0 and nk and ja.count('「') == nk and '「' not in ko:
        ko = ko.replace('『', '「').replace('』', '」')
    elif nj == 0 and nk:
        ko = ko.replace('『', '').replace('』', '')
    jl = ja.split('⏎'); body = ja.strip('　 ')
    if body.startswith('（') and body.endswith('）') and body.count('（') == 1 and '（' not in ko and '(' not in ko:
        kl = ko.split('⏎')
        ind = '　' if any(x.startswith('　') for x in jl[1:]) else ''
        kl = ['（' + kl[0].lstrip('　')] + [ind + x.lstrip('　') for x in kl[1:]]
        kl[-1] = kl[-1] + '）'; ko = '⏎'.join(kl)
    if '（' not in ja and '）' not in ja and ('(' in ko or '（' in ko):     # 원문에 없는 속말 괄호 빼기
        ko = re.sub(r'[()（）]', '', ko)
    jb, kb = ja.strip('　 '), ko.strip('　 ')
    if jb.startswith('「') and jb.endswith('」') and jb.count('「') == 1 and '「' not in ko:
        ko = '「' + kb + '」'
    elif '「' not in ja and kb.startswith('「') and kb.endswith('」'):
        ko = re.sub(r'[「」]', '', ko)
    left = [a for a in '『「（' if ja.count(a) != ko.count(a) + (ko.count('(') if a == '（' else 0)]
    return ko, left


JOSA_FIX = [('펫로', '펫으로'), ('배덕의 거리이라', '배덕의 거리라'), ('요하네을', '요하네를'), ('샴셸가', '샴셸이'), ('요하네이⏎', '요하네가⏎'), ('루피루피을', '루피루피를'), ('루피루피이냐', '루피루피냐')]   # 12-15 조사 전수 검사(용어 바꾸며 받침 바뀜)
NAME_FIX = [('クレージュ', ('클레주', '크레주'), '크레이쥬'), ('シャムシェル', ('샴셰르',), '샴셸'),
            ('メフィスト・フェレス', ('메피스토펠레스',), '메피스토 펠레스'), ('ハルマゲドン', ('하르마게돈',), '아마겟돈')]   # 12-15 판 대조


def main():
    sys.stdout.reconfigure(encoding='utf-8')
    # 드캐 고유 원문
    U = collections.OrderedDict()
    for disc in ('disc1', 'disc2'):
        d = open(os.path.join(ROOT, 'work', disc, 'SCENARIO.DAT'), 'rb').read()
        for i, blk, base in psi2.entries(d):
            L, p, e = psi2.disasm(blk)
            for s, e2, info in L:
                if info['text']: U.setdefault(dec(blk, *info['text']), KIND.get(info['op'], '기타'))
    # ① ②
    NEW = {}
    for l in open(os.path.join(ROOT, 'work', 'trans', 'new_ko.tsv'), encoding='utf-8').read().splitlines()[1:]:
        c = l.split('\t'); NEW[c[4]] = c[5]
    SIM = {}
    for f in sorted(glob.glob(os.path.join(ROOT, 'my files', 'tsv', 'bmadv_sim_*.tsv'))):
        for l in open(f, encoding='utf-8-sig').read().splitlines()[1:]:
            c = l.split('\t')
            if len(c) >= 9 and c[8].strip(): SIM[c[7]] = c[8]
    # ③ 새턴: 대본 차례 메시지(psi_msgs) + 번역(scen_ko: (종류,원문) 차례 id)
    S = [l.split('\t') for l in open(SS + '/work/scen/psi_msgs.tsv', encoding='utf-8').read().splitlines()[1:]]
    K = {}
    for l in open(SS + '/data/trans/scen_ko.tsv', encoding='utf-8').read().splitlines()[1:]:
        c = l.split('\t'); K[norm(c[4].replace('⏎', '\\n'))] = (c[4], c[5])
    seq = []                                                             # 대본 차례 (정규화, 원문, 번역)
    for r in S:
        if r[1] != 'msg': continue
        ja = r[5]; n = norm(ja)
        if n in K: seq.append((n, K[n][0], K[n][1]))
    byfirst = collections.defaultdict(list)
    for i, (n, ja, ko) in enumerate(seq):
        if n: byfirst[n[:3]].append(i)
    def drop_spk(sja, sko, dja):
        if sja.startswith('【') and not dja.startswith('【') and '⏎' in sko and sko.startswith('【'): return sko.split('⏎', 1)[1]
        return sko
    def sat(dja):
        key = norm(dja.replace('⏎', '\\n'))
        if not key: return None, None
        if key in K: return drop_spk(K[key][0], K[key][1], dja), '새턴 같음'
        for i in byfirst.get(key[:3], []):                               # b: 이어진 줄 합침
            acc = ''; kos = []
            for j in range(i, min(i + 4, len(seq))):
                acc += seq[j][0]; kos.append(drop_spk(seq[j][1], seq[j][2], dja))
                if acc == key: return '⏎'.join(kos), '새턴 이어 붙임'
                if len(acc) >= len(key): break
        for n, sja, sko in seq:                                          # c: 한 줄 안 이어진 몇 줄
            if key not in n: continue
            jl = [x for x in re.split(r'\\n|⏎|\n', sja)]; kl = sko.split('⏎')
            if jl and jl[0].startswith('【') and kl and kl[0].startswith('【'): jl, kl = jl[1:], kl[1:]
            if len(jl) != len(kl): continue
            for a in range(len(jl)):
                for b in range(a + 1, len(jl) + 1):
                    if ''.join(norm(x) for x in jl[a:b]) == key: return '⏎'.join(kl[a:b]), '새턴 줄 일부'
        return None, None
    OLD = {}
    for l in open(os.path.join(ROOT, 'work', 'trans', 'SCENARIO_text.tsv'), encoding='utf-8').read().splitlines()[1:]:
        c = l.split('\t')
        if len(c) >= 6 and c[5].strip(): OLD.setdefault(norm(c[4]), c[5])
    MAN = {}
    mp = os.path.join(ROOT, 'work', 'trans', 'scen_full_manual.tsv')       # 출처 없는 줄 손 번역(12-14 밤 81줄)
    if os.path.exists(mp):
        for l in open(mp, encoding='utf-8').read().splitlines()[1:]:
            c = l.split('\t'); MAN[c[0]] = c[1]
    rows = []; st = collections.Counter(); miss = []; brk = []
    for ja, kind in U.items():
        if not norm(ja.replace('⏎', '\\n')):
            rows.append((ja, ja, '부호만')); st['부호만'] += 1; continue
        if ja in MAN: ko, src = MAN[ja], '손 번역'
        elif ja in NEW: ko, src = NEW[ja], '새 번역'
        elif ja in SIM: ko, src = SIM[ja], '비슷'
        else:
            ko, src = sat(ja)
            if ko is None:
                o = OLD.get(norm(ja.replace('⏎', '')))
                if o: ko, src = o.rstrip('　'), '옛 드캐'
                else: ko, src = None, '없음'; miss.append(ja)
        st[src] += 1
        if ko is None: rows.append((ja, '', src)); continue
        ko = M.squeeze(re.sub(r'(…{2,}|\.{2,}|‥+)', '…', ko))
        for sj, wrong, right in NAME_FIX:
            if sj in ja:
                for w in wrong: ko = ko.replace(w, right)
        for a, b in JOSA_FIX: ko = ko.replace(a, b).replace(a.replace(' ', '　'), b.replace(' ', '　'))
        if not ja.startswith('⏎') and ko.startswith('⏎'):                # ★12-15 실기: 새턴 줄에서 딸려 온 앞 줄바꿈 — 선택지에서 들여쓰기로 보임(최신 일곱 대죄 대사전)
            ko = ko.lstrip('⏎')
            jl, kl = ja.split('⏎'), ko.split('⏎')
            if len(jl) == len(kl):                                         # 원문 줄 첫머리 전각 공백(책 제목 들여쓰기) 그대로
                kl = [re.match(r'^　*', j).group(0) + k.lstrip('　 ') for j, k in zip(jl, kl)]; ko = '⏎'.join(kl)
        if src.startswith('새턴') or src == '옛 드캐':
            ko, left = align_brackets(ja, ko)
            if left: brk.append((ja, ko, src, ''.join(left)))
        if kind in ('대사', '나레이션', '기타'): ko = rewrap(ko)
        if kind == '선택항목':                                             # ★12-15 하스피: 메뉴·선택지 왼쪽 정렬(원문 가운데 맞춤 공백 뺌, «상 태»→«상태»)
            ko = '⏎'.join(re.sub(r'^([가-힣])[ 　]([가-힣])$', r'\1\2', x.strip(' 　')) for x in ko.split('⏎'))
        rows.append((ja, dcize(ko), src))
    open(OUT, 'w', encoding='utf-8', newline='\n').write('JP\tKO\t출처\n' + '\n'.join('\t'.join(r) for r in rows) + '\n')
    print('고유 원문', len(U), dict(st)); print('→', OUT)
    bp = os.path.join(ROOT, 'work', 'review', 'dc_부호어긋남_1215.tsv')
    open(bp, 'w', encoding='utf-8-sig', newline='\n').write('JP\tKO\t출처\t어긋난 부호\n' + '\n'.join('\t'.join(r) for r in brk) + '\n')
    print('부호 남은 어긋남', len(brk), '→', bp)
    for m in miss[:15]: print('  없음:', m[:60])


if __name__ == '__main__':
    main()
