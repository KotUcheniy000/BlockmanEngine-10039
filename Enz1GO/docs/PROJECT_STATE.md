
# Project state — Enz1GO 0.3.1

Snapshot date: 2026-12-29.

## Working

- HTTP server on TCP 8080, bound to the LAN interface.
- Static catalogue API returns all 85 entries from the extracted client catalogue.
- World reader: 6 Anvil regions and 3,572 chunks; world height Y=0..255.
- Sky Block spawn: X=1034, Y=64, Z=511 (chunk 64,31).
- Chunk API includes legacy block arrays and saved overlay edits.
- POST block API writes changes to local_lan/data/world_overrides.json, leaving original region files untouched.
- Android client renders the 3×3 chunk area around spawn with OpenGL ES 2.0.
- Android touch movement, look, jump, block targeting, break and place controls.
- Account service with player/admin roles, GCubes and dress-token balances, VIP level, ban/unban, and announcement queue.
- Admin panel runs on the PC only; loopback endpoint returns 200 and LAN access returns 403.
- GitHub Actions debug APK workflow is included in this repository snapshot.

## Not yet working

- Original Blockman GO RakNet/game handshake and packet protocol.
- Real multiplayer rooms and player-state synchronization.
- The admin announcement queue is not yet rendered in an actual game chat.
- Inventory, item drops, tools, mining progression, crafting, farming, mobs, NPCs and full Sky Block mechanics.
- Original Blockman GO engine textures, shaders, skybox and animation pipeline.

## Important implementation notes

- The UDP listener on port 19133 is only E1PING/E1PONG diagnostics. It is not a RakNet server.
- The 85-entry game catalogue is a build-time catalogue, not a live service list. Only Sky Block (g1048) has world data wired into the current prototype.
- The Android debug APK is build output and is not committed; use the Actions artifact.
- World files and account/runtime data are not committed.