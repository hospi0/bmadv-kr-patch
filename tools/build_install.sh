#!/bin/bash
# 드캐 두 장 전체 빌드 → 트랙 3 → CHD → F: dc roms 교체 (배포 zip·GitHub 은 안 함: tools/make_dist.py 따로) · 빌드 허락 받고 실행
cd /c/claude/project/bmadv-kr-patch/tools && export PYTHONIOENCODING=utf-8 && set -e -o pipefail && python build_all_text.py 2>&1 | grep "SCENARIO" && python patch_result.py && cd .. && python - <<'EOF'
import shutil,os
B='work/build'; B2='work/build2'; V1='work/build_v09_backup'; V2='work/build2_v09_backup'
new=bytearray(open(B+'/SYSTEM.DAT','rb').read()); o1=open('work/disc1/SYSTEM.DAT','rb').read()
diff=[i for i in range(len(o1)) if o1[i]!=new[i]]
assert 0x424E0<=min(diff) and max(diff)<0xD2500
for V,dst in ((V1,B),(V2,B2)):
    s=bytearray(open(V+'/SYSTEM.DAT','rb').read()); s[0x424E0:0xD2500]=new[0x424E0:0xD2500]
    open(dst+'/SYSTEM.DAT','wb').write(s)
    for f in ('EVENT.DAT','CHAR.DAT'):
        if os.path.exists(V+'/'+f): shutil.copyfile(V+'/'+f, dst+'/'+f)
for f in ('SCENARIO.DAT','PARAMETA.DAT','1ST_READ.BIN'): shutil.copyfile(B+'/'+f, B2+'/'+f)
EOF
cd tools && python patch_cards.py disc1 ../work/build && python patch_cards.py disc2 ../work/build2 && python patch_signs.py && python build_nameentry.py > /dev/null && python - <<'EOF'
b1=open('../work/build/SYSTEM.DAT','rb').read(); s=bytearray(open('../work/build2/SYSTEM.DAT','rb').read())
s[0x1CD6A0:0x1CDA60]=b1[0x1CD6A0:0x1CDA60]; open('../work/build2/SYSTEM.DAT','wb').write(s)
EOF
python build_apcost.py > /dev/null
D1="D:/hospi/My Documents/한글패치/DC/dc/Black-Matrix Advanced (Japan) (Disc 1)/Black-Matrix Advanced (Japan) (Disc 1) (Track 3).bin"; D2="D:/hospi/My Documents/한글패치/DC/dc/Black-Matrix Advanced (Japan) (Disc 2)/Black-Matrix Advanced (Japan) (Disc 2)/Black-Matrix Advanced (Japan) (Disc 2) (Track 3).bin"; S1=$(ls ../work/movie/kr/disc1); S2=$(ls ../work/movie/kr/disc2)
BMADV_BUILD=build BMADV_SRC=disc1 python build_track3.py "$D1" "../work/track_v10/disc1/Black-Matrix Advanced (Japan) (Disc 1) (Track 3).bin" SYSTEM.DAT SCENARIO.DAT PARAMETA.DAT 1ST_READ.BIN EVENT.DAT CHAR.DAT MAP.DAT $S1 > ../work/track_v10/log1.txt 2>&1; tail -1 ../work/track_v10/log1.txt
BMADV_BUILD=build2 BMADV_SRC=disc2 python build_track3.py "$D2" "../work/track_v10/disc2/Black-Matrix Advanced (Japan) (Disc 2) (Track 3).bin" SYSTEM.DAT SCENARIO.DAT PARAMETA.DAT 1ST_READ.BIN EVENT.DAT CHAR.DAT MAP.DAT $S2 > ../work/track_v10/log2.txt 2>&1; tail -1 ../work/track_v10/log2.txt
cd ../work/track_v10 && CH=C:/claude/utils/CHDMAN/chdman.exe
for n in 1 2; do "$CH" createcd -f -i "disc$n/Black-Matrix Advanced (Japan) (Disc $n).cue" -o "disc$n/Black-Matrix Advanced (Japan) (Disc $n).chd" > chd$n.log 2>&1; "$CH" extractcd -f -i "disc$n/Black-Matrix Advanced (Japan) (Disc $n).chd" -o chk$n.cue -ob chk$n.bin > /dev/null 2>&1; python -c "
import hashlib,os
p='chk$n.bin'; t=1185760800; h=hashlib.md5(); f=open(p,'rb'); f.seek(os.path.getsize(p)-t)
[h.update(b) for b in iter(lambda:f.read(1<<24),b'')]
h2=hashlib.md5(open('disc$n/Black-Matrix Advanced (Japan) (Disc $n) (Track 3).bin','rb').read()).hexdigest()
print('디스크$n CHD 트랙3', '일치' if h.hexdigest()==h2 else '다름', h2.upper())"; rm -f chk$n.bin chk$n.cue; cp -f "disc$n/Black-Matrix Advanced (Japan) (Disc $n).chd" "/f/hospi/roms/dc roms/" && cmp "disc$n/Black-Matrix Advanced (Japan) (Disc $n).chd" "/f/hospi/roms/dc roms/Black-Matrix Advanced (Japan) (Disc $n).chd" && echo "디스크$n F: 같음"; done
echo 빌드 끝
