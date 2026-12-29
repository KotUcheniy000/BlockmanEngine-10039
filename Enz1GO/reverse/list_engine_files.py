
from pathlib import Path
r=Path(r'C:\Projects\bigprojects\Enz1GO\reverse\jadx_dex_only\sources')
for pat in ['*Echoes*','*GameActivity*','*Engine*','*GameParameter*','*AppBridge*']:
 print('\\n##',pat)
 xs=list(r.rglob(pat))
 for p in xs[:100]: print(p.relative_to(r))
 print('TOTAL',len(xs))