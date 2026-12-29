
# Enz1GO LAN — Sky Block development server

Version 0.3.0-skyblock-interactive. This is a private LAN prototype for the extracted Sky Block (g1048) world, not yet a compatible Blockman GO server.

## Start / access
- Server entry point: start_server.bat
- HTTP binds to 0.0.0.0:8080.
- Phone test client: http://192.168.1.100:8080/client
- Admin panel on the PC only: http://127.0.0.1:8080/admin
- Initial admin password: data/admin_initial_password.txt (keep private).
- The admin panel is protected by loopback-only binding at the HTTP route layer; LAN requests to /admin and /api/v1/admin/* are denied.
- UDP 19133 is E1PING/E1PONG diagnostics only; it is not RakNet or the game port.

## Sky Block world
- Source: incoming/g1048.10161/g1048
- 6 Anvil .mca regions, 3,572 chunks; height Y=0..255.
- Spawn chunk: (64,31); spawn (1034,64,511).
- Original .mca files are read-only. Player block edits are written to data/world_overrides.json.
- Chunk payloads include block arrays and any saved overrides. The Android test client loads a 3x3 chunk square around spawn.

## HTTP endpoints
- GET /api/v1/status
- GET /api/v1/games and GET /api/v1/games/{game_id} — keeps the complete 85-game catalogue.
- POST /api/v1/client/hello
- GET /api/v1/world/info
- GET /api/v1/world/chunk?x=64&z=31
- GET /api/v1/world/block?x=...&y=...&z=...
- POST /api/v1/world/block — stores a block override without rewriting the source world.
- POST /api/v1/auth/register, POST /api/v1/auth/login, GET /api/v1/account/me
- GET /api/v1/announcements?after_id=...&game_id=g1048
- Admin endpoints are only callable from loopback and require an admin Bearer token.

## Server admin
- SQLite database: data/accounts.sqlite3.
- Account roles: player / admin.
- gcubes=-1 and dress_tokens=-1 represent unlimited balances in Enz1GO account data.
- VIP is a non-negative integer without a configured upper bound.
- Accounts can be created, updated, deleted (except the bootstrap admin), banned temporarily or permanently, and unbanned.
- Global announcements are stored with game ID *; Sky Block-specific announcements use g1048.
- The admin page stores/queues messages; showing [SYSTEM] in the actual game chat still needs the in-game chat protocol/client work.

## Original Blockman GO compatibility
The extracted base APK contains the native libBlockManv4.so engine and the complete 85-game catalogue. The actual game RakNet handshake and packet schema remain unknown. Sky Block's supplied package contains world data and supporting configuration/client UI assets, but not a working dedicated server script. Therefore, original Blockman GO multiplayer is not yet implemented; UDP 19133 must not be treated as game transport.