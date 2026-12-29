
import re
from pathlib import Path
root=Path(r'C:\Projects\bigprojects\Enz1GO\unpacked\apk_contents\config.arm64_v8a-5821\lib\arm64-v8a')
pat=re.compile(r'(?i)(raknet|netclient|server.?ip|server.?port|udp|packet|bitstream|peer|socket|connection|disconnect|connect|handshake|join.?game|game.?server|gameaddr|port)')
for fn in ['libBlockMan.so','libBlockManv2.so','libBlockManv4.so']:
 p=root/fn
 if not p.exists(): continue
 b=p.read_bytes()
 out=[]
 for m in re.finditer(rb'[ -~]{4,}',b):
  s=m.group().decode('ascii','ignore')
  if pat.search(s) and s not in out: out.append(s)
 print('\\n###',fn,'matches',len(out))
 for s in out[:180]: print(s[:300])