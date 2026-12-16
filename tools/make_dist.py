# -*- coding: utf-8 -*-
r"""드캐 배포 묶음 (2026-12-14 밤, 전면 재번역 v0.91): dist/<NAME>/ : 디스크마다 트랙 3 xdelta + xdelta.exe + readme.txt(CP949) + 한글패치_적용.bat + zip
  입력 = work/track_v10/discN/…(Track 3).bin (tools/build_track3.py) · 검증: 원본 → xdelta → md5 = 빌드 트랙 md5(readme 패치md5)
  python tools/make_dist.py"""
import re, hashlib, os, shutil, subprocess, sys, zipfile
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
VER = 'v0.91'; NAME = 'BlackMatrixAdvanced_KR_' + VER
XDELTA = r'C:\claude\utils\xdelta.exe'
ORIG = {1: r'D:/hospi/My Documents/한글패치/DC/dc/Black-Matrix Advanced (Japan) (Disc 1)/Black-Matrix Advanced (Japan) (Disc 1) (Track 3).bin',
        2: r'D:/hospi/My Documents/한글패치/DC/dc/Black-Matrix Advanced (Japan) (Disc 2)/Black-Matrix Advanced (Japan) (Disc 2)/Black-Matrix Advanced (Japan) (Disc 2) (Track 3).bin'}


def md5(p):
    h = hashlib.md5()
    with open(p, 'rb') as f:
        for b in iter(lambda: f.read(1 << 22), b''): h.update(b)
    return h.hexdigest().upper()


README = """블랙/매트릭스 어드밴스드 (드림캐스트 일본판) 한글 패치 {ver}
============================================================

3개의 트랙으로 이루어진 Black-Matrix Advanced (Japan) (Disc 1) 의
트랙 3번에 패치하시면 됩니다.

원본md5 : {o1}
패치md5 : {d1}

입니다.

3개의 트랙으로 이루어진 Black-Matrix Advanced (Japan) (Disc 2) 의
트랙 3번에 패치하시면 됩니다.

원본md5 : {o2}
패치md5 : {d2}

입니다.


[ 적용 방법 ]

동봉한 xdelta.exe(xdelta3) 로 원본에 적용합니다. 원본이 다르면 xdelta 가 적용을 거부합니다.

  xdelta.exe -d -s "Black-Matrix Advanced (Japan) (Disc 1) (Track 3).bin" "{name}_Disc1.xdelta" "결과 파일"
  xdelta.exe -d -s "Black-Matrix Advanced (Japan) (Disc 2) (Track 3).bin" "{name}_Disc2.xdelta" "결과 파일"

(Delta Patcher 같은 xdelta3 GUI 도구로 적용해도 됩니다.)
또는 원본 Track 3 두 개를 이 폴더에 두고 '한글패치_적용.bat' 을 실행하세요.
만든 결과 파일은 원본 트랙 파일 이름으로 바꿔 넣고, 나머지 트랙과 cue/gdi 는 그대로 쓰세요.


[ {ver} 에서 바뀐 것 ]
  - 본편 대사 전면 재번역: 화면 칸에 맞추려고 줄였던 문장을 '줄이지 않은' 번역으로 바꿈
    (대본 해석기를 다시 짜 문장 길이 제한을 없앰, 음성이 붙은 대사는 원본처럼 한 창에)
  - 새턴판 한글 패치와 같은 이름·용어 표기(요하네·필리포·사도기사·이단심문관·일곱 대죄 등)
  - 이름 입력 표 고침: 기본 이름 크레이쥬·미셰트·쥬르짱을 지운 뒤에도 다시 칠 수 있게(쥬·짱·셰 칸)
  - 반각 부호를 전각으로(!?→！？)
  - 전투 소개 카드 51장(종이 조각 글자), 전투 결과 화면 글자, 표지판 2장(케드론의 계곡·필리포의 본가)
  - 시스템 설명·도움말 다시 번역, 아이템 이름 뒤에 남던 빈칸 없앰

[ v0.9 까지 들어간 것 ]
  - 동영상 자막 31편, 장 제목·장 끝·전환 화면, 조작설명 4화면, 디스크 교체 경고, 엔딩 글 화면 52장
  - 아이템/기술/설명, 시스템/메뉴/상점 메시지, 메뉴 UI 텍스처, 필드 조작 라벨, 장소 표지판 49장
  - 이름 입력 화면 (한글)

[ 확인된 제약 ]
  - 시험 단계 패치입니다. 전면 재번역 대사의 실기 확인을 마치지 않았습니다. 잘못된 곳을 알려 주시면 고치겠습니다.
  - 이름은 세이브에 복사됩니다. 이름 입력 화면 확인은 새 게임으로 하세요.
  - 스태프 롤 동영상은 원본 그대로입니다.
"""


def main():
    sys.stdout.reconfigure(encoding='utf-8')
    d = os.path.join(ROOT, 'dist', NAME)
    if os.path.isdir(d): shutil.rmtree(d)
    os.makedirs(d); md = {}
    for n in (1, 2):
        src = ORIG[n]; out = os.path.join(ROOT, 'work', 'track_v10', 'disc%d' % n, os.path.basename(src))
        patch = '%s_Disc%d.xdelta' % (NAME, n); pp = os.path.join(d, patch)
        subprocess.run([XDELTA, '-e', '-9', '-B', '1073741824', '-f', '-s', src, out, pp], check=True)
        chk = os.path.join(d, '_check.bin'); subprocess.run([XDELTA, '-d', '-f', '-s', src, pp, chk], check=True)
        o, want, got = md5(src), md5(out), md5(chk); os.remove(chk)
        assert got == want, ('패치 적용 결과가 빌드와 다름', n, got, want)
        md['o%d' % n], md['d%d' % n] = o, want
        print('디스크 %d 트랙 3 원본md5 %s → 패치md5 %s · %s %d B' % (n, o, want, patch, os.path.getsize(pp)), flush=True)
    shutil.copy2(XDELTA, os.path.join(d, 'xdelta.exe'))
    open(os.path.join(d, 'readme.txt'), 'wb').write(README.format(ver=VER, name=NAME, **md).replace('\n', '\r\n').encode('cp949'))
    bat = open(os.path.join(ROOT, 'dist', 'BlackMatrixAdvanced_KR_v0.9', '한글패치_적용.bat'), 'rb').read().decode('cp949')
    bat = re.sub(r'v0\.9(?![0-9])', VER, bat)      # ★예전엔 replace 를 두 번 해 «v0.911» 이 됐음(12-16 하스피 «배치파일에 오타») — 한 번에, 뒤에 숫자 없는 것만
    for x in re.findall(r'"([^"%]*?)%N%(\.xdelta)"', bat): assert all(os.path.exists(os.path.join(d, x[0] + str(n) + x[1])) for n in (1, 2)), ('bat 이 없는 xdelta 를 가리킴', x)
    open(os.path.join(d, '한글패치_적용.bat'), 'wb').write(bat.encode('cp949'))
    z = os.path.join(ROOT, 'dist', NAME + '.zip')
    with zipfile.ZipFile(z, 'w', zipfile.ZIP_DEFLATED) as zf:
        for f in sorted(os.listdir(d)): zf.write(os.path.join(d, f), NAME + '/' + f)
    print('✅', d)
    for f in sorted(os.listdir(d)): print('  %-48s %12d' % (f, os.path.getsize(os.path.join(d, f))))
    print('  zip %s %d B · md5 %s' % (os.path.basename(z), os.path.getsize(z), md5(z)))


if __name__ == '__main__':
    main()
