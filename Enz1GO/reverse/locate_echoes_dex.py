
from pathlib import Path
root=Path(r'C:\Projects\bigprojects\Enz1GO\unpacked\apk_contents\com.sandboxol.blockymods-5821')
need=[b'EchoesRenderer',b'EchoesActivity',b'nativeConnectServer',b'nativeGetRaknetPing']
for n in need:
 print('\\n##',n.decode())
 for p in sorted(root.glob('*.dex')):
  b=p.read_bytes()
  if n in b: print(p.name,'size',p.stat().st_size)