
from pathlib import Path
import re
r=Path(r'C:\Projects\bigprojects\Enz1GO\reverse\jadx_dex_only\sources\com\sandboxol')
patterns=['new GameParameter','GameParameter(','getGameAddr()','getSignature()','nativeInitGameV3','CustomRoomApi']
files=list(r.rglob('*.java'))
print('FILES',len(files))
for pat in patterns:
    print('\\n##',pat)
    n=0
    for f in files:
        try:
            lines=f.read_text(encoding='utf-8',errors='ignore').splitlines()
        except Exception:
            continue
        for i,line in enumerate(lines,1):
            if pat in line:
                print(f.relative_to(r),i,line.strip()[:350])
                n+=1
                if n>=60: break
        if n>=60: break
    print('SHOWN',n)