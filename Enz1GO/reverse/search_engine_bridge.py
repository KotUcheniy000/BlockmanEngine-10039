
from pathlib import Path
import re
r=Path(r'C:\Projects\bigprojects\Enz1GO\reverse\jadx_dex_only\sources\com\sandboxol')
files=list(r.rglob('*.java'))
patterns=['interface IAppBridgeService','class IAppBridgeService','E5(Context','nativeInitGame','setEngine2','toJson()','new EnterRealmsResult','EnterRealmsResult(']
print('FILES',len(files))
for pat in patterns:
 print('\\n##',pat)
 n=0
 for f in files:
  try: ls=f.read_text(encoding='utf-8',errors='ignore').splitlines()
  except: continue
  for i,s in enumerate(ls,1):
   if pat in s:
    print(f.relative_to(r),i,s.strip()[:400]); n+=1
    if n>=35: break
  if n>=35: break
 print('SHOWN',n)