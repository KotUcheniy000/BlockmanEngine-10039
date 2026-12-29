
import json,re
from pathlib import Path
root=Path(r'C:\\Projects\\bigprojects\\Enz1GO\\unpacked\\apk_contents\\com.sandboxol.blockymods-5821\\assets')
d=json.loads((root/'game_list.json').read_text(encoding='utf-8-sig'))
print('GAME_NAME_TRANSLATIONS_COUNT',len(d))
for gid,v in d.items():
 print(gid+' | RU='+str(v.get('ru',''))+' | EN='+str(v.get('en','')))
for fn in ['most_online.json','most_appreciate.json','last_online.json']:
 a=json.loads((root/fn).read_text(encoding='utf-8-sig'))
 print('\\nFILE',fn,'COUNT',len(a))
 for x in a:
  print(x.get('gameId'), '|',x.get('gameTitle'), '| version',x.get('version'), '| mode',x.get('gameMode'), '| visitors',x.get('visitorEnter'), '| types',','.join(x.get('gameTypes',[])))