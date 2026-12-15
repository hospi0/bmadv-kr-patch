# -*- coding: utf-8 -*-
r"""드캐 시스템 설명·도움말 배치(2026-12-15 하스피 «알아서 번역해») — 고정 칸(n)·한 줄 19칸
  입력 KO: «/» = 강제 줄바꿈 · «>» 뒤 = 그 줄 오른쪽 끝에 붙임(활 «사정５») · 낱말(공백) 경계로 19칸 접기 · 반각 → 전각
  layout(ko, n) → 전각 n칸 문자열(ValueError 면 안 들어감)"""
import re
ROW = 19


def full(s):
    out = []
    for c in s:
        if c == ' ': out.append('　')
        elif c == '~': out.append('～')
        elif '!' <= c <= '}': out.append(chr(ord(c) + 0xFEE0))
        elif c == '·': out.append('・')
        else: out.append(c)
    return ''.join(out)


def wrap(seg, width=ROW):
    words = seg.split(' '); rows = []; cur = ''
    for w in words:
        if not w: continue
        cand = w if not cur else cur + ' ' + w
        if len(cand) <= width: cur = cand
        else:
            if cur: rows.append(cur)
            while len(w) > width: rows.append(w[:width]); w = w[width:]
            cur = w
    if cur or not rows: rows.append(cur)
    return rows


PUNCT_SP = re.compile(r'([,.!?…:，．！？：])[ 　]+')                    # ★부호 뒤 공백 무조건 지움(전 프로젝트 규칙)


def layout(ko, n):
    ko = PUNCT_SP.sub(r'\1', ko)
    if n < ROW + 1 and '/' not in ko and '>' not in ko:
        s = full(ko)
        if len(s) > n: raise ValueError('%d칸 > %d' % (len(s), n))
        return s + '　' * (n - len(s))
    rows = []
    for seg in ko.split('/'):
        right = ''
        if '>' in seg: seg, right = seg.split('>', 1)
        rs = wrap(seg) if seg else ['']
        if right:
            if len(rs[-1]) + 1 + len(right) <= ROW: rs[-1] = rs[-1] + ' ' * (ROW - len(rs[-1]) - len(right)) + right
            else: rs.append(' ' * (ROW - len(right)) + right)
        rows += rs
    out = ''
    for i, r in enumerate(rows):
        last = i == len(rows) - 1
        out += r if last else r + ' ' * (ROW - len(r))
    s = full(out)
    if len(s) > n: raise ValueError('%d칸 > %d (%d줄)' % (len(s), n, len(rows)))
    return s + '　' * (n - len(s))
