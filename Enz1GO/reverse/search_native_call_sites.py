
from pathlib import Path
r=Path(r'C:\Projects\bigprojects\Enz1GO\reverse\jadx_dex_only\sources\com\sandboxol')
pats=['nativeConnectServer','nativeGetRaknetPing','EchoesRenderer.','getGameAddr()','setIp(','setPort(','handlePreInit','setEngine2(']
files=list(r.rglob('*.java'))
print('FILES',len(files))
for pat in pats:
 print('\n###',pat)
 out=[]
 for f in files:
  try: lines=f.read_text(encoding='utf-8',errors='ignore').splitlines()
  except: continue
  for i,line in enumerate(lines,1):
   if pat in line:
    out.append((str(f.relative_to(r)),i,line.strip()[:300]))
    if len(out)>=100: break
  if len(out)>=100: break
 for x in out: print(*x,sep=' | ')
 print('SHOWN',len(out))