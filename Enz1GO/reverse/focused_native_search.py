
from pathlib import Path
import re
root=Path(r'C:\\Projects\\bigprojects\\Enz1GO\\unpacked\\apk_contents\\config.arm64_v8a-5821\\lib\\arm64-v8a')
keys=re.compile(r'(?i)(raknet|netclient|server[_ -]?ip|websocket|protobuf|socket|tcp|udp|packet|handshake|login|session|room|game.?id|join.?game|world|gateway|region|connect|disconnect|lobby|match|player|channel|http[s]?://|ws[s]?://|/api/|/user/|/game/|nativeInitGame|nativeGetRaknetPing)')
for fn in ['libBlockManv2.so','libBlockManv4.so','libgojni.so']:
 b=(root/fn).read_bytes()
 vals=[]
 for m in re.finditer(rb'[ -~]{5,}',b):
  s=m.group().decode('ascii','ignore')
  if keys.search(s):
   if s not in vals: vals.append(s)
 print('\\n###',fn,'size',len(b),'matching_strings',len(vals))
 for s in vals[:280]: print(s[:250])
src=Path(r'C:\\Projects\\bigprojects\\Enz1GO\\reverse\\jadx_dex_only\\sources')
needles=[b'exchangeSession',b'getMetaDataBaseUrl',b'RealtimePickaxeApi',b'/user/api/v1/realtime/session',b'nativeGetRaknetPing']
for n in needles:
 print('\\n## SOURCE SEARCH',n.decode())
 count=0
 for f in src.rglob('*.java'):
  try: data=f.read_bytes()
  except: continue
  if n in data:
   for i,line in enumerate(data.splitlines(),1):
    if n in line:
     print(str(f.relative_to(src))+':'+str(i)+': '+line[:500].decode('utf-8','replace'))
     count+=1
     if count>=80: break
  if count>=80: break
 print('matches shown',count)