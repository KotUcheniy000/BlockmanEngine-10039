
# JADX decompilation results

Project: `C:\Projects\bigprojects\Enz1GO`
Base APK: `unpacked\apks\com.sandboxol.blockymods-5821.apk`
JADX: 1.5.7 (portable CLI) with bundled Java 25.

## Main combined run

- Decompiled input: the 29 `classes*.dex` files extracted from the base APK.
- Output source tree: `reverse\jadx_dex_only\sources`
- Decompiled Java files present: 43,803
- Total Java source size: approximately 250,000,000 bytes
- Log: `reverse\jadx-dex-only.log`
- Result: partial. JADX exited with code 3 and reported 191 decompilation errors. The last progress line was 28,363 of 36,894 (about 76%). Do not treat this pass as a clean full decompilation.

## Individual DEX test

- Input: `classes5.dex`
- Output: `reverse\per_dex\classes5\sources`
- Java files present: 4,918
- Total Java source size: approximately 42,091,000 bytes
- Log: `reverse\per_dex\classes5.log`
- Result: progress reached 2,832 of 2,835 (about 99%); JADX exited with code 3 and reported 92 decompilation errors. Most classes in this DEX were emitted, but this was not error-free.

## Useful project files

- `..\decompile_dex_only.bat` — combined DEX-only run (5 GB JVM heap, one worker thread).
- `..\decompile_dex.bat` — initial base-APK run; it ran out of heap at 2 GB.
- `..\dex_stats.py` — reads DEX headers and reports class-definition counts.
- `..\tools\cli\bin\jadx.bat` — JADX command-line launcher.
- `..\tools\jadx-gui-1.5.7.exe` — GUI launcher (portable bundle).

## Notes

The `sources` directories contain best-effort Java reconstruction. JADX may fail on obfuscated or unusual bytecode; some emitted methods can be incomplete or incorrect. The raw DEX files remain unchanged under `unpacked\apk_contents\com.sandboxol.blockymods-5821`. APK resources/assets remain available in the same folder and were not decoded as part of the DEX-only pass.