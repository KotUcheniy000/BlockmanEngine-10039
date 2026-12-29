
# Enz1GO

**Enz1GO** is a private-LAN Blockman GO research and Sky Block (g1048) prototype. This snapshot contains the server, a native Android test client, the Anvil/NBT world reader, admin tooling, and reverse-engineering notes.

> Current state: a real Sky Block map can be loaded and viewed in a basic OpenGL ES 2.0 scene. Local movement, aiming, block breaking/placement, and server-side block overrides are implemented. The original Blockman GO RakNet/game handshake and multiplayer gameplay protocol are **not implemented**.

## Projects

- local_lan/ — Python HTTP server, Anvil/NBT parser, local-only admin panel and account store.
- mobile/ — Android Java client. Loads a 3×3 chunk area around spawn and renders it using OpenGL ES 2.0.
- reverse/ — APK/game-catalogue analysis utilities and network-protocol research notes.
- docs/ — architecture, known limitations and asset references.
- incoming/ — instructions for supplying local Sky Block world data. The original world files are not included in Git.

## Quick start (Windows)

1. Install Python 3.11+.
2. Place the extracted Sky Block world under incoming/g1048.10161/g1048/ and its config.yml at incoming/g1048.10161/config.yml.
3. From local_lan/, run start_server.bat (or python server.py).
4. Open http://127.0.0.1:8080/admin on the PC. The first-run admin password is generated in local_lan/data/admin_initial_password.txt.
5. On the phone, install the Android debug APK from the GitHub Actions artifact and point it to the PC's LAN IP, port 8080.

Only the static local_lan/data/games.json catalogue is committed. Never commit the generated admin password, accounts.sqlite3, announcement state, or world_overrides.json.

## Android build

A GitHub Actions workflow builds the debug APK on every push to the enz1go-dev branch. Open Actions → Android debug build and download the enz1go-debug-apk artifact.

Local requirements: JDK 17, Android SDK 36, Build Tools 36.0.0, Gradle 9.6.0.

## Current implementation boundaries

- Implemented: world metadata, legacy Anvil/NBT chunks, read-only source regions, persistent block overrides, local admin/accounts/ban management, announcement queue, basic 3D rendering and touch controls.
- Not implemented: native Blockman GO handshake, RakNet game transport, multiplayer synchronization, in-game chat integration, inventory, crafting, farming, mobs/NPCs, full game rules and original engine rendering/materials.
- UDP port 19133 is diagnostic E1PING/E1PONG only. It is **not** a game port.

See docs/PROJECT_STATE.md, docs/ARCHITECTURE.md, and docs/ASSET_PATHS.md.

## Repository layout / snapshot

This Enz1GO snapshot is maintained on the enz1go-dev branch. Large extracted APK contents, proprietary game assets, Android SDK/JDK, build caches, compiled APKs, and local world/account data are intentionally excluded.