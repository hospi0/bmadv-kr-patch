# -*- coding: utf-8 -*-
r"""드림캐스트 SCENARIO.DAT 다시 짜기 — 대사 길이 자유 (2026-12-14, 하스피 «드림캐스트 대사 확장해서 축약 없이»)
  명령을 문법(tools/psi2.py)대로 다시 씀: A(4바이트 맞춤 u32)는 새 위치 기준 채움 다시 계산, N(개수+워드) 글은 바꿔 넣음,
  점프(0x02·0x03·0x1D 의 A, 본문 0x10 기준)는 «옛 명령 시작 → 새 명령 시작» 표로 고침, 머리 +0x0C = 본문 길이.
  CMP2 묶음은 원래 차례로 섹터 단위 다시 깔고 표 갱신(v[2i] = 직전 구획 섹터 수, v[2i+1] = 시작 섹터).
  rebuild(d, text={(항목, 글 시작): [워드…]}) · python tools/psi2_build.py → 무변경 왕복 검사"""
import os, sys, struct
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE); sys.path.insert(0, HERE)
import psi2


def emit_expr(d, p, out):
    while True:
        t = psi2.W(d, p); p += 2; out += struct.pack('<H', t)
        if t == 0: return p
        if t == 1:
            p = psi2.align(p); v = d[p:p + 4]; p += 4
            while len(out) % 4: out += b'\0'
            out += v
        elif t in (2, 3, 4): out += d[p:p + 2]; p += 2


def emit_op(blk, s, info, out, fix, text, ei, words_override=None):
    q = s; tab, sub = info['op']
    out += blk[q:q + 2]; q += 2
    if tab: out += blk[q:q + 2]; q += 2
    for c in psi2.SIG[tab][sub]:
        if c == 'w': out += blk[q:q + 2]; q += 2
        elif c == 'A':
            q = psi2.align(q)
            while len(out) % 4: out += b'\0'
            if q == info['tgt_at']: fix.append((len(out), info['tgt']))
            out += blk[q:q + 4]; q += 4
        elif c == 'e': q = emit_expr(blk, q, out)
        elif c == 'N':
            n = psi2.W(blk, q); words = words_override if words_override is not None else text.get((ei, q + 2))
            if words is None: words = [psi2.W(blk, q + 2 + 2 * k) for k in range(n)]
            out += struct.pack('<H%dH' % len(words), len(words), *words); q += 2 + 2 * n
    return q


def rebuild_entry(blk, ei, text):
    """text 값 = 워드 목록, 또는 쪽 목록(목록의 목록) — 쪽이 여럿이면 원문 관례대로 이어 붙임:
       0x15: [15 쪽1] 18 17 [15 쪽2](0x1A 복제 안 함 — 음성 두 번) …   0x14: [14 쪽1] 18 17 [14 쪽2] …"""
    L, p, end = psi2.disasm(blk)
    out = bytearray(blk[:0x10]); newpos = {}; fix = []; last1a = None
    for k, (s, e, info) in enumerate(L):
        if info['op'] == (0, 0x1A): last1a = (s, info)
        t = info['text']
        v = text.get((ei, t[0])) if t else None
        if v and isinstance(v[0], list) and info['op'] in ((0, 0x14), (0, 0x15)):
            newpos[s] = len(out)
            for j, page in enumerate(v):
                if j:
                    out += struct.pack('<HH', 0x18, 0x17)
                    # ★12-15 하스피 «같은 음성이 두번»: 0x1A = 음성 번호 → 복제하면 다음 쪽에서 같은 음성 재생.
                    #   원문 관례(항목 336 0x63A «ご心配されずとも» 15 18 17 15)대로 0x1A 없이 바로 다음 쪽
                q = emit_op(blk, s, info, out, fix if j == 0 else [], text, ei, words_override=page)
            assert q == e
            continue
        newpos[s] = len(out)
        q = emit_op(blk, s, info, out, fix, text, ei)
        assert q == e, (ei, hex(s), hex(q), hex(e))
    newpos[end] = len(out)
    for at, old in fix: struct.pack_into('<I', out, at, newpos[old + 0x10] - 0x10)
    struct.pack_into('<I', out, 12, len(out) - 0x10)
    tail = blk[end:]
    if len(out) == end: out += tail
    else: out += b'\0' * ((-len(out)) % 2048)
    return bytes(out)


def _old_rebuild_entry(blk, ei, text):
    L, p, end = psi2.disasm(blk)
    out = bytearray(blk[:0x10]); newpos = {}; fix = []
    for s, e, info in L:
        newpos[s] = len(out)
        q = s; tab, sub = info['op']
        out += blk[q:q + 2]; q += 2
        if tab: out += blk[q:q + 2]; q += 2
        for c in psi2.SIG[tab][sub]:
            if c == 'w': out += blk[q:q + 2]; q += 2
            elif c == 'A':
                q = psi2.align(q)
                while len(out) % 4: out += b'\0'
                if q == info['tgt_at']: fix.append((len(out), info['tgt']))
                out += blk[q:q + 4]; q += 4
            elif c == 'e': q = emit_expr(blk, q, out)
            elif c == 'N':
                n = psi2.W(blk, q); words = text.get((ei, q + 2))
                if words is None: words = [psi2.W(blk, q + 2 + 2 * k) for k in range(n)]
                out += struct.pack('<H%dH' % len(words), len(words), *words); q += 2 + 2 * n
        assert q == e, (ei, hex(s), hex(q), hex(e))
    newpos[end] = len(out)
    for at, old in fix: struct.pack_into('<I', out, at, newpos[old + 0x10] - 0x10)
    struct.pack_into('<I', out, 12, len(out) - 0x10)
    tail = blk[end:]
    if len(out) == end: out += tail
    else: out += b'\0' * ((-len(out)) % 2048)
    return bytes(out)


def rebuild(d, text=None):
    text = text or {}
    n = struct.unpack_from('<I', d, 8)[0]; v = list(struct.unpack_from('<%dI' % (2 * n), d, 12))
    st = [v[2 * i + 1] for i in range(n)] + [len(d) // 2048]
    hdr_secs = st[0]; out = bytearray(d[:hdr_secs * 2048]); prev = hdr_secs
    for i in range(n):
        blk = d[st[i] * 2048:st[i + 1] * 2048]
        nb = rebuild_entry(blk, i, text) if blk[:4] == b'PSI2' else blk
        sec = len(out) // 2048
        v[2 * i] = prev; v[2 * i + 1] = sec; prev = len(nb) // 2048
        out += nb
    struct.pack_into('<%dI' % (2 * n), out, 12, *v)
    return bytes(out)


if __name__ == '__main__':
    sys.stdout.reconfigure(encoding='utf-8')
    for disc in ('disc1', 'disc2'):
        path = os.path.join(ROOT, 'work', disc, 'SCENARIO.DAT')
        if not os.path.exists(path): continue
        d = open(path, 'rb').read(); o = rebuild(d)
        print(disc, '무변경 왕복', '같음' if o == d else '다름', len(o), len(d))
        if o != d:
            k = next(i for i in range(min(len(o), len(d))) if o[i] != d[i]); print('  첫 차이', hex(k), d[k - 8:k + 8].hex(' '), o[k - 8:k + 8].hex(' '))
