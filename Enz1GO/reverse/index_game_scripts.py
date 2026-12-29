
from pathlib import Path
import re, json
root=Path(r'C:\Projects\bigprojects\Enz1GO\unpacked\apk_contents\com.sandboxol.blockymods-5821\assets\resources\Media\Scripts\Game')
for d in sorted(x for x in root.iterdir() if x.is_dir()):
 print('\n###',d.name)
 for p in list(d.rglob('*'))[:160]:
  if p.is_file():
   try: size=p.stat().st_size
   except: continue
   print(p.relative_to(d),size)
   if p.suffix.lower()=='.json' and size<40000:
    try:
     obj=json.loads(p.read_text(encoding='utf-8-sig'))
     if isinstance(obj,dict):
      keep={k:v for k,v in obj.items() if any(t in k.lower() for t in ['name','game','title','scene','mode','engine','desc','type','version'])}
      if keep: print(' JSON_FIELDS',json.dumps(keep,ensure_ascii=False)[:1600])
    except Exception: pass