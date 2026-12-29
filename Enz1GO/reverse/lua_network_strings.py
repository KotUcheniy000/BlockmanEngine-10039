
import re
from pathlib import Path
root=Path(r'C:\\Projects\\bigprojects\\Enz1GO\\unpacked\\apk_contents\\com.sandboxol.blockymods-5821\\assets\\resourcesv2\\lua')
files=[
'client/network_mgr.lua','client/package_handlers.lua','client/client.lua','client/game_service.lua','client/game.lua',
'server/server.lua','server/package_handlers.lua','server/player/player_packet.lua','server/player/player.lua','server/entry.lua',
'server/game/game.lua','server/game/game_service.lua','server/world/world.lua']
pat=re.compile(r'(?i)(raknet|packet|network|socket|http|tcp|udp|connect|disconnect|send|receive|handler|protocol|client|server|gameid|roomid|player|world|command|port|host|ping|session|channel|server_ip)')
for rel in files:
 p=root/rel
 if not p.exists(): continue
 b=p.read_bytes()
 ss=[]
 for m in re.finditer(rb'[ -~]{4,}',b):
  s=m.group().decode('ascii','ignore')
  if pat.search(s) and s not in ss: ss.append(s)
 print('\\n###',rel,'size',len(b),'strings',len(ss))
 for s in ss[:220]: print(s[:250])