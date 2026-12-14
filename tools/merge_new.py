# -*- coding: utf-8 -*-
r"""드캐 새 번역분(bmadv_new) 병합 (2026-12-14 밤, 하스피 «my files\Download 이거 병합하고 하자»)
  입력  my files/Download/bmadv_new_001~023.tsv (하스피 번역, 3,312줄 — 읽기만)
  출력  work/trans/new_ko.tsv (id·종류·위치·예산·JP·KO, 정리본) · 바꾼 기록 work/review/changes_new.tsv · 문제 work/review/qa_new.tsv
  자동 고침(새턴 tools/merge_scen.py·dc_sim_check.py 와 같은 규칙, 새턴 저장소 도구를 불러 씀):
    ① 괄호 복원: 원문 『』「」 자리를 '…'/“…” 로 쓴 것 → 원문 괄호(개수 맞을 때만)
    ② 줄임표: …… / .. 이상 / ‥ → … 한 칸   ③ 한글 사이 가운뎃점 → ・(원문처럼)   ④ 부호 뒤 공백 삭제
    ⑤ 이름·용어 규칙(새턴 data/trans/name_rules.tsv, 원문에 그 낱말 있는 줄만, 조사·서술격 받침 교정)
    ⑥ 대사·나레이션 줄 폭 18칸 넘으면 공백·부호 뒤에서 다시 접기(내용 그대로, 들여쓰기 　 유지) — 쪽 나누기는 빌더(psi2_build)
  ⛔ 말투·내용은 안 고침(검사 목록으로만) · 반각 !? → 전각, 공백 → 전각 공백은 빌더에서
  검사: 괄호 수 · 남은 일본어 · 18칸 못 접음 · 선택항목/선택지 원문 칸 넘침 · 빈 KO · 원문 이름 → 바른 표기 누락(data/names_ko.tsv 화자 표)
  python tools/merge_new.py"""
import os, sys, re, glob, collections
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
SS = r'C:\claude\project\blackmatrix-kr-patch'; sys.path.insert(0, os.path.join(SS, 'tools'))
import merge_scen as M, name_fix
SRC = os.path.join(ROOT, 'my files', 'Download')
OUT = os.path.join(ROOT, 'work', 'trans', 'new_ko.tsv')
LOG = os.path.join(ROOT, 'work', 'review', 'changes_new.tsv'); QA = os.path.join(ROOT, 'work', 'review', 'qa_new.tsv')
W = 18
QUOTE = re.compile(r"[‘'](.+?)[’']"); DQ = re.compile(r'[“"](.+?)[”"]')


def cells(s): return len(s)


def wrap(line, w):
    M.WIDTH = w; r = M.wrap(line); M.WIDTH = 17; return r


def main():
    sys.stdout.reconfigure(encoding='utf-8')
    rows = []
    for f in sorted(glob.glob(os.path.join(SRC, 'bmadv_new_0*.tsv'))):
        for l in open(f, encoding='utf-8-sig').read().splitlines()[1:]:
            if l: rows.append(l.split('\t'))
    rules = name_fix.load_rules()
    global MAN
    MAN = {}
    mp = os.path.join(ROOT, 'work', 'trans', 'new_manual.tsv')          # 손 고침(id → KO 통째, 사유)
    if os.path.exists(mp):
        for l in open(mp, encoding='utf-8').read().splitlines()[1:]:
            c = l.split('\t')
            if len(c) >= 2: MAN[c[0]] = c[1]
    log = []; qa = []; st = collections.Counter()

    def ch(i, why, a, b):
        if a != b: st[why] += 1; log.append((i, why, a, b))
        return b
    for r in rows:
        i, kind, bud, jp, ko = r[0], r[1], r[3], r[4], r[5]
        for (o, c), pat in ((('『', '』'), QUOTE), (('「', '」'), DQ)):
            need = jp.count(o) - ko.count(o)
            if need > 0 and len(pat.findall(ko)) == need: ko = ch(i, '괄호 복원', ko, pat.sub(lambda m: o + m.group(1) + c, ko))
        ko = ch(i, '줄임표', ko, re.sub(r'(…{2,}|\.{2,}|‥+)', '…', ko))
        ko = ch(i, '가운뎃점', ko, re.sub(r'(?<=[가-힣]) ?[·・] ?(?=[가-힣])', '・', ko))
        ko = ch(i, '부호 뒤 공백', ko, M.squeeze(ko))
        ko = ch(i, '이름·용어', ko, name_fix.apply(jp, ko, rules))
        if kind in ('대사', '나레이션'):
            out = []
            for x in ko.split('⏎'):
                if cells(x) > W:
                    ind = '　' if x.startswith('　') else ''
                    ws = wrap(x.lstrip('　'), W - len(ind)); out += [ind + y for y in ws]
                else: out.append(x)
            ko = ch(i, '다시 접기', ko, '⏎'.join(M.squeeze(x) for x in out))
        if i in MAN: ko = ch(i, '손 고침', ko, MAN[i])
        r[5] = ko
        # 검사
        kc = ko.replace('(', '（').replace(')', '）')                 # 반각 () 는 빌더가 전각으로 — 같은 괄호로 셈
        for a, b in ('『』', '「」', '（）', '【】'):
            if jp.count(a) != kc.count(a) or jp.count(b) != kc.count(b): qa.append((i, '괄호 %s%s' % (a, b), jp, ko))
        if re.search(r'[぀-ヺー-ヿ一-鿿]', ko.replace('ー', '')): qa.append((i, '남은 일본어', jp, ko))
        if not ko.strip(): qa.append((i, '빈 번역', jp, ko))
        if kind in ('대사', '나레이션') and any(cells(x) > W for x in ko.split('⏎')): qa.append((i, '18칸 못 접음', jp, ko))
        m = re.match(r'원문 (\d+)칸', bud)
        if m and kind in ('선택항목', '선택지'):
            cap = int(m.group(1))
            cap = max(cap, max(len(x) for x in jp.split('／')))           # 예산 열이 원문보다 작게 적힌 줄(　４章　= 4칸)
            for it in ko.split('／'):
                if cells(it) > cap: qa.append((i, '칸 넘침 %d>%d' % (cells(it), cap), jp, ko))
        if re.search(r'[.,!?…][ 　]', ko): qa.append((i, '부호 뒤 공백 남음', jp, ko))
    # 원문 이름 → 바른 표기 전수(이름 규칙표의 원문 낱말이 있는데 바른 표기가 KO 에 없는 줄)
    for jw, wrong, right in rules:
        for r in rows:
            if jw in r[4] and right not in r[5] and not (jw == '女の子' and '여자애' in r[5]):   # 입말 여자애는 그대로(하스피)
                qa.append((r[0], '이름 «%s»→%s 없음' % (jw, right), r[4], r[5]))
    os.makedirs(os.path.dirname(LOG), exist_ok=True)
    open(OUT, 'w', encoding='utf-8', newline='\n').write('id\t종류\t위치\t예산\tJP\tKO\n' + '\n'.join('\t'.join(r[:6]) for r in rows) + '\n')
    open(LOG, 'w', encoding='utf-8', newline='\n').write('id\t사유\t전\t후\n' + '\n'.join('\t'.join(x) for x in log) + '\n')
    open(QA, 'w', encoding='utf-8', newline='\n').write('id\t문제\tJP\tKO\n' + '\n'.join('\t'.join(x) for x in qa) + '\n')
    print('병합 %d줄 → %s' % (len(rows), OUT)); print('자동 고침', dict(st))
    print('문제', dict(collections.Counter(q[1].split(' ')[0] if not q[1].startswith('이름') else '이름' for q in qa)))
    for q in qa[:25]: print('  ', q[0], q[1], '|', q[2][:30].replace('⏎', '/'), '|', q[3][:40].replace('⏎', '/'))


if __name__ == '__main__':
    main()
