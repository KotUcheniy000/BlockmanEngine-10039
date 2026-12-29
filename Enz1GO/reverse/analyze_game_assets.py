
import json,re,csv
from pathlib import Path
root=Path(r'C:\\Projects\\bigprojects\\Enz1GO\\unpacked\\apk_contents\\com.sandboxol.blockymods-5821\\assets')
gd=json.loads((root/'game_list.json').read_text(encoding='utf-8-sig'))
with (Path(r'C:\\Projects\\bigprojects\\Enz1GO\\reverse')/'game_catalog.csv').open('w',encoding='utf-8-sig',newline='') as f:
 w=csv.writer(f); w.writerow(['game_id','name_en','name_ru','name_zh'])
 for k,v in gd.items(): w.writerow([k,v.get('en',''),v.get('ru',''),v.get('zh','')])
print('catalog csv:',len(gd),'entries')
game_root=root/'resources'/'Media'/'Scripts'/'Game'
for d in sorted(x for x in game_root.iterdir() if x.is_dir()):
 print('\\n### GAME ASSET FOLDER',d.name)
 for jf in d.rglob('*.json'):
  if jf.name.lower() in ('setting.json','game.json','manifest.json','zombie.json'):
   try:
    j=json.loads(jf.read_text(encoding='utf-8-sig'))
    if isinstance(j,dict):
     show={k:j[k] for k in j if k.lower() in ('name','gametype','plugins','description','version','id','title','gameid','game_name')}
     if show: print(jf.relative_to(d),json.dumps(show,ensure_ascii=False)[:1400])
   except Exception as e: print('JSONERR',jf.relative_to(d),str(e)[:100])
for rel in [r'resourcesv2/lua/server/server.lua',r'resourcesv2/lua/server/game/game_service.lua',r'resourcesv2/lua/server/package_handlers.lua',r'resourcesv2/lua/server/player/player_packet.lua',r'resourcesv2/lua/server/entry.lua',r'resourcesv2/lua/client/game_service.lua',r'resourcesv2/lua/client/entry.lua']:
 p=root/rel; b=p.read_bytes()
 print('\\n### LUA',rel,'bytes',len(b),'head',b[:20].hex())
 strings=[]
 for m in re.finditer(rb'[ -~]{4,}',b):
  s=m.group().decode('ascii','ignore')
  if s not in strings: strings.append(s)
 print('string count',len(strings))
 key=re.compile(r'(?i)(net|packet|socket|rak|server|client|game|player|world|http|request|connect|send|recv|login|room|message|protocol|port|host|channel|session|data)')
 for s in strings:
  if key.search(s): print(s[:200])