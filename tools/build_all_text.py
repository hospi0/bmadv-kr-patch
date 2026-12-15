# -*- coding: utf-8 -*-
"""전체 텍스트 빌더 — SCENARIO/PARAMETA/1ST_READ 를 **하나의 폰트**로 함께 짓는다.

⚠️★★ 세 파일이 `SYSTEM.DAT` 폰트 청크를 공유한다. `build_script.py` 를 파일별로
   따로 돌리면 그때마다 SYSTEM.DAT 를 원본에서 새로 복사해 «그 파일의 음절만» 같은
   코드 구간(0x889F~)에 배정한다 — 나중 빌드가 앞 빌드의 배정을 덮어써, 이미 지은
   파일의 한글이 «다른 글자»로 나온다. 그래서 여기서는 **모든 대상의 음절을 먼저
   합쳐 한 번만 배정**하고, 그 배정표로 SYSTEM.DAT 와 각 대상 파일을 순서대로 짓는다.

절차
  1) SCENARIO/PARAMETA/1ST_READ 세 표에서 번역된 행의 한글 음절을 모아 **하나의 codemap**.
  2) work/build/SYSTEM.DAT = 원본 복사 + 그 codemap 의 글리프.
  3) 각 대상 파일을 codemap 으로 인코딩해 work/build/ 에 쓴다.
  4) `--roundtrip`: 모든 ko 를 무시하고(마치 전부 빈칸인 것처럼) 원본과 바이트
     동일한지 검증한다. 새 대상(1ST_READ.BIN 등)에 처음 걸 때 반드시 이걸로 먼저 검산.
"""
import os
import re
import shutil
import struct
import sys

import mfdfont as F
from hangul_raster import Rasterizer

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
SRC = os.path.join(ROOT, "work", "disc1")
BUILD = os.path.join(ROOT, "work", "build")
TRANS = os.path.join(ROOT, "work", "trans")
KANJI_START = 0x889F
TOKEN = re.compile(r"\{([0-9A-Fa-f]{4})\}")

TARGETS = {
    "SCENARIO_text.tsv": "SCENARIO.DAT",
    "PARAMETA_text.tsv": "PARAMETA.DAT",
    "1ST_READ_text.tsv": "1ST_READ.BIN",
}


def parse_ko(s):
    out, i = [], 0
    while i < len(s):
        m = TOKEN.match(s, i)
        if m:
            out.append(int(m.group(1), 16))
            i = m.end()
        else:
            out.append(s[i])
            i += 1
    return out


def load(path):
    rows = []
    with open(path, encoding="utf-8") as f:
        for k, line in enumerate(f):
            if k == 0 or not line.strip():
                continue
            p = line.rstrip("\n").split("\t")
            while len(p) < 6:
                p.append("")
            rows.append(dict(key=p[0], n=int(p[1]), copies=int(p[2]),
                             offs=[int(x, 16) for x in p[3].split(",") if x],
                             ja=p[4], ko=p[5]))
    return rows


GROWN = []
SHRUNK = []


def build_target(target, todo, orig_dir, codemap, roundtrip):
    orig = open(os.path.join(orig_dir, target), "rb").read()
    out = bytearray(orig)
    placed = 0
    for r in todo:
        chars = parse_ko(r["ko"])
        if len(chars) > r["n"]:
            raise SystemExit("[%s:%s] 길이 초과 %d > %d : %s" % (target, r["key"], len(chars), r["n"], r["ko"]))
        chars += ["　"] * (r["n"] - len(chars))
        buf = bytearray()
        for ch in chars:
            if isinstance(ch, int):
                c = ch
            elif ch in codemap:
                c = codemap[ch]
            else:
                try:
                    b = ch.encode("cp932")
                except Exception:
                    raise SystemExit("[%s:%s] 인코딩 불가: %r" % (target, r["key"], ch))
                if len(b) != 2:
                    raise SystemExit("[%s:%s] 2바이트가 아님: %r" % (target, r["key"], ch))
                c = int.from_bytes(b, "big")
                if F.sjis_to_index(c) is None:
                    raise SystemExit("[%s:%s] 폰트에 주소 불가한 코드 %04X (%r)" % (target, r["key"], c, ch))
            buf += struct.pack("<H", c)
        # ★★ 문자열 «바로 앞 u16 LE» 는 게임이 그릴 «글자 수» 다.
        #    이걸 안 고치면 번역이 원문보다 길 때 그 수만큼만 그려 «잘린다»
        #    (「木の棒」3 → 「나무막대」4 인데 화면엔 「나무막」).
        #    원본 값이 실제로 그 길이일 때만 손댄다 — 아니면 길이 필드가 아니다.
        core_ja = r["ja"].rstrip("　")
        core_ko = r["ko"].rstrip("　")
        for o in r["offs"]:
            if out[o:o + len(buf)] != orig[o:o + len(buf)]:
                raise SystemExit("[%s:%s] 0x%X 오프셋 충돌" % (target, r["key"], o))
            out[o:o + len(buf)] = buf
            placed += 1
            if o >= 2:
                v = struct.unpack_from("<H", orig, o - 2)[0]
                want = len(parse_ko(core_ko))
                if v == len(core_ja) and v < want <= r["n"]:
                    struct.pack_into("<H", out, o - 2, want)
                    GROWN.append((target, r["key"], core_ja, core_ko, v, want))
                # ★12-15 하스피 «『포션   』 입수»: 짧아진 이름도 길이를 줄임 — 안 줄이면 채움 공백까지 그려 』 앞이 빔.
                #   원본 값이 «채움 뺀 원문 길이» 일 때만(채움까지 세는 칸 v == n 은 원본이 그렇게 그리는 칸)
                elif target == "PARAMETA.DAT" and v == len(core_ja) and want and want < v:
                    struct.pack_into("<H", out, o - 2, want)
                    SHRUNK.append((r["key"], core_ja, core_ko, v, want))
    dst = os.path.join(BUILD, target)
    open(dst, "wb").write(out)
    same = bytes(out) == orig
    tag = "✅ 원본과 바이트 동일" if same else ("변경 %d곳" % placed)
    print("%-16s : %5d행 번역 / %5d곳 반영  %s" % (target, len(todo), placed, tag))
    g = [x for x in GROWN if x[0] == target]
    if g:
        print("  ★길이필드(문자열 앞 u16) 늘림 %d곳 — 안 늘리면 화면에서 잘린다" % len(g))
        for _, key, ja, ko, v, want in sorted(set(g))[:40]:
            print("     key %-6s %s(%d) → %s(%d)" % (key, ja, v, ko, want))
    if target == "PARAMETA.DAT": print("  이름 길이 줄임 %d곳(고유 %d)" % (len(SHRUNK), len(set(SHRUNK))))
    if roundtrip and not same:
        raise SystemExit("[%s] 무변경 왕복 실패 — 빌더가 무언가를 건드렸다" % target)
    if len(out) != len(orig):
        raise SystemExit("[%s] 크기가 변했다" % target)


FULL = os.path.join(TRANS, "scen_full.tsv")      # 12-14 밤 전면 재번역(tools/dc_full_ko.py) — 있으면 SCENARIO 는 psi2_build 로 길이 자유 + 쪽 나눔


def load_full():
    rows = {}
    for line in open(FULL, encoding="utf-8").read().splitlines()[1:]:
        c = line.split("\t")
        if len(c) >= 2 and c[1]: rows[c[0]] = c[1]
    return rows


def encode_words(ko, codemap, where):
    out = []
    for ch in parse_ko(ko):
        if isinstance(ch, int): out.append(ch); continue
        if ch == "⏎": out.append(0xA0FF); continue
        if ch in codemap: out.append(codemap[ch]); continue
        try: b = ch.encode("cp932")
        except Exception: raise SystemExit("[%s] 인코딩 불가: %r (%s)" % (where, ch, ko))
        if len(b) != 2: raise SystemExit("[%s] 2바이트가 아님: %r (%s)" % (where, ch, ko))
        c = int.from_bytes(b, "big")
        if F.sjis_to_index(c) is None: raise SystemExit("[%s] 폰트 밖 코드 %04X %r" % (where, c, ch))
        out.append(c)
    return out


DC_MID, DC_LAST = 16, 17      # ★드캐 대사 창: 17칸을 꽉 채우면 저절로 줄이 넘어가 뒤 줄바꿈과 겹쳐 빈 줄 → 마지막 줄 밀려 사라짐(2026-12-15 하스피 스샷)
                              #   원본도 가운데 줄 17칸 11개뿐(16칸 270), 끝 줄은 17칸 238 → 가운데 ≤16 · 끝 ≤17


def dc_width(s):
    return len(TOKEN.sub("XXXX", s))                                     # 이름 변수 {B000}/{B001} = 4칸으로 셈


def dc_wrap(lines):
    """A = 번역자 줄마다 따로 고르게 접기 · B = 메시지 통째로 다시 흘리기 → 쪽 수(3줄/쪽)가 같으면 A(줄바꿈 자리 보존), 아니면 B"""
    if all(dc_width(x) <= DC_MID for x in lines[:-1]) and dc_width(lines[-1]) <= DC_LAST:
        return lines
    ind = "　" if any(x.startswith("　") for x in lines[1:]) else ""       # 괄호 속 이어지는 줄 들여쓰기 관례
    a = []
    for k, x in enumerate(lines):
        a += _dc_flow([x], last=(k == len(lines) - 1), ind=ind)
    b = _dc_flow(lines, last=True, ind=ind)
    return a if -(-len(a) // 3) <= -(-len(b) // 3) else b


def _dc_flow(lines, last=True, ind=""):
    """폭 넘는 줄이 있으면 메시지 전체를 낱말(전각 공백) 단위로 다시 흘려 «가장 적은 줄 수 + 줄 길이 고르게» 나눔.
    번역자 줄이 다 맞으면 그대로. 이어지는 줄 들여쓰기(　)가 원래 있었으면 유지."""
    if len(lines) == 1 and dc_width(lines[0]) <= (DC_LAST if last else DC_MID):
        return lines
    indent = ind
    lead = "　" if len(lines) == 1 and lines[0].startswith("　") else ""
    words = []; brk = set()                                              # brk = 번역자 줄바꿈 자리(낱말 색인) — 같은 줄 수면 많이 살림
    for x in lines:
        if words: brk.add(len(words))
        words += [w for w in x.strip("　").split("　") if w]
    n = len(words); W = [dc_width(w) for w in words]
    def width(i, j, first):                                              # words[i:j] 한 줄 폭
        return sum(W[i:j]) + (j - i - 1) + (dc_width(lead) if first else dc_width(indent))
    INF = (10 ** 9, 0, 0)
    best = [INF] * (n + 1); best[n] = (0, 0, 0); cut = [n] * (n + 1)  # best[i] = (줄 수, −살린 줄바꿈, 가장 긴 줄 폭) — words[i:]
    for i in range(n - 1, -1, -1):
        for j in range(i + 1, n + 1):
            w = width(i, j, i == 0)
            lim = DC_LAST if (j == n and last) else DC_MID
            if w > lim and j > i + 1: break
            if w > lim:                                                  # 낱말 하나가 줄보다 길면 그대로(아래 글자 단위)
                pass
            r = best[j]; c = (r[0] + 1, r[1] - (j in brk), max(r[2], w))
            if c < best[i]: best[i] = c; cut[i] = j
    out = []; i = 0
    while i < n:
        j = cut[i]; ln = "　".join(words[i:j]); out.append((lead + ln) if i == 0 else indent + ln); i = j
    res = []
    for ln in out:                                                       # 그래도 넘치면(띄어쓰기 없는 긴 낱말) 글자 단위
        while dc_width(ln) > DC_MID and (ln is not out[-1] or not last):
            res.append(ln[:DC_MID]); ln = ln[DC_MID:]
        res.append(ln)
    return res


def build_scen_full(codemap):
    """두 디스크 SCENARIO(바이트 같음)를 scen_full.tsv 로 다시 짬 — 0x14/0x15 는 3줄마다 쪽 나눔(psi2_build 원문 관례)"""
    import psi2, psi2_build
    from extract_new_tsv import dec
    full = load_full()
    d = open(os.path.join(SRC, "SCENARIO.DAT"), "rb").read()
    text = {}; npage = 0; nmsg = 0; nwrap = 0; vsplit = []
    for i, blk, base in psi2.entries(d):
        L, p, e = psi2.disasm(blk)
        for s, e2, info in L:
            if not info["text"]: continue
            ja = dec(blk, *info["text"]); ko = full.get(ja)
            if not ko or ko == ja: continue
            ls = ko.split("⏎")
            if info["op"] in ((0, 0x14), (0, 0x15)):
                ls = dc_wrap(ls); nwrap += ls != ko.split("⏎")
            ls = [re.sub(r'([,.!?…，．！？、。])[ 　]+(?=\S)', r'\1', x) for x in ls]   # ★12-15 하스피: 다시 접은 뒤 부호 뒤 공백 지움
            if info["op"] == (0, 0x15) and len(ls) > 3: vsplit.append("%d:0x%X %s" % (i, s, "⏎".join(ls)))   # ★음성 대사(0x1A+0x15)는 창을 나누면 음성이 끊김
            if info["op"] in ((0, 0x14), (0, 0x15)) and len(ls) > 3:
                np_ = -(-len(ls) // 3); sz = [len(ls) // np_ + (1 if k < len(ls) % np_ else 0) for k in range(np_)]; pages = []; at = 0
                for z in sz: pages.append(encode_words("⏎".join(ls[at:at + z]), codemap, "SCEN %d" % i)); at += z
                text[(i, info["text"][0])] = pages; npage += 1
            else:
                text[(i, info["text"][0])] = encode_words("⏎".join(ls), codemap, "SCEN %d" % i)   # ★12-15: 다시 접은 줄(ls)로 — 예전엔 ko 를 넣어 줄 나눔이 안 먹었음
            nmsg += 1
    if vsplit: raise SystemExit("음성 대사 %d곳이 3줄을 넘어 창이 나뉨 — 번역을 3줄(16·16·17칸)로 고칠 것:\n%s" % (len(vsplit), "\n".join(vsplit)))
    out = psi2_build.rebuild(d, text)
    for i, blk, base in psi2.entries(out):                                # 다시 풀기 검산
        L, p, e = psi2.disasm(blk); assert p == e, i
        assert len(blk) <= 44 * 1024 or True
    big = max(len(blk) for i, blk, base in psi2.entries(out))
    if big > 44 * 1024: raise SystemExit("항목 %d B > 적재 한도 44 KB" % big)
    if len(out) < len(d): out = out + bytes(len(d) - len(out))         # 원본보다 작으면 0 으로 채워 같은 크기(트랙 제자리 쓰기·디렉터리 그대로)
    elif len(out) > len(d): raise SystemExit("SCENARIO %d B > 원본 %d B — 트랙 앞 빈 구간 재배치 필요" % (len(out), len(d)))
    open(os.path.join(BUILD, "SCENARIO.DAT"), "wb").write(out)
    print("SCENARIO.DAT 전면 재번역: 글 %d · 다시 줄 나눔 %d · 쪽 나눔 %d · %d → %d B (가장 큰 항목 %d B)" % (nmsg, nwrap, npage, len(d), len(out), big))


def main():
    roundtrip = "--roundtrip" in sys.argv
    full = not roundtrip and os.path.exists(FULL)
    tsvs = {name: load(os.path.join(TRANS, name)) for name in TARGETS}
    todos = {}
    for name, rows in tsvs.items():
        todos[name] = [] if roundtrip or (full and name == "SCENARIO_text.tsv") else [r for r in rows if r["ko"].strip()]

    # 1) 전 대상의 한글 음절을 합쳐 한 번만 배정
    syll = []
    for rows in todos.values():
        for r in rows:
            for ch in parse_ko(r["ko"]):
                if isinstance(ch, str) and "가" <= ch <= "힣" and ch not in syll:
                    syll.append(ch)
    # ★이름 입력 화면(NAME 청크)의 음절도 «같은 배정표» 에 넣어야 한다.
    #   따로 배정하면 본문 글리프를 덮어써 대사가 다른 글자로 나온다.
    ne = os.path.join(TRANS, "nameentry.tsv")
    if not roundtrip and os.path.exists(ne):
        for line in open(ne, encoding="utf-8").read().splitlines()[1:]:
            if not line.strip():
                continue
            for ch in line.split("	")[1]:
                if "가" <= ch <= "힣" and ch not in syll:
                    syll.append(ch)
    if full:                                                            # 전면 재번역 음절도 같은 배정표에
        for ko in load_full().values():
            for ch in parse_ko(ko):
                if isinstance(ch, str) and "가" <= ch <= "힣" and ch not in syll:
                    syll.append(ch)
    codemap = {}
    code = KANJI_START
    for ch in syll:
        while F.sjis_to_index(code) is None:
            code += 1
        codemap[ch] = code
        code += 1
    print("한글 음절 %d종 (전 대상 통합)" % len(syll))
    os.makedirs(TRANS, exist_ok=True)
    with open(os.path.join(TRANS, "charmap.tsv"), "w", encoding="utf-8", newline="") as f:
        f.write("hangul\tsjis\tglyph_index\n")
        for ch, c in codemap.items():
            f.write("%s\t%04X\t%d\n" % (ch, c, F.sjis_to_index(c)))
    if syll:
        print("배정표 → work/trans/charmap.tsv (SJIS %04X~%04X)" % (min(codemap.values()), max(codemap.values())))

    # 2) SYSTEM.DAT = 원본 + 통합 폰트
    os.makedirs(BUILD, exist_ok=True)
    sysdat = os.path.join(BUILD, "SYSTEM.DAT")
    shutil.copyfile(os.path.join(SRC, "SYSTEM.DAT"), sysdat)
    if syll:
        data = bytearray(open(sysdat, "rb").read())
        r = Rasterizer()
        miss = [ch for ch in syll if r.glyph(ch) is None]
        if miss:
            raise SystemExit("폰트에 없는 음절: %s" % "".join(miss))
        for ch, c in codemap.items():
            F.write_glyph(data, F.sjis_to_index(c), r.glyph(ch))
        open(sysdat, "wb").write(data)
        print("SYSTEM.DAT 폰트 기록 %d자" % len(syll))

    # 3) 각 대상 파일
    for name, target in TARGETS.items():
        if full and target == "SCENARIO.DAT":
            build_scen_full(codemap); continue
        build_target(target, todos[name], SRC, codemap, roundtrip)

    print("완료 — work/build/ 에 SYSTEM.DAT + %s" % ", ".join(TARGETS.values()))


if __name__ == "__main__":
    main()
