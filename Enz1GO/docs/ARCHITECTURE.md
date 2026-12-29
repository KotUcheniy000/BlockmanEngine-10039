
# Enz1GO architecture

## Server

local_lan/server.py runs a Python ThreadingHTTPServer on 0.0.0.0:8080. It serves:

- status and the static 85-game catalogue;
- Sky Block world metadata and chunk payloads;
- block reads and writes to a JSON override overlay;
- account registration/login and account summary;
- announcement polling;
- a loopback-only administrator page and admin API.

local_lan/world_loader.py reads legacy Anvil region files and NBT records. Original .mca files are read-only. Edits are saved separately in local_lan/data/world_overrides.json.

local_lan/admin_control.py stores accounts and announcements in SQLite. Initial admin credentials are generated on first run and written to local_lan/data/admin_initial_password.txt. Runtime data is intentionally excluded from version control.

## Android client

mobile/ is a native Java Android application. MainActivity connects to the configured HTTP server. SkyWorldActivity requests a 3×3 chunk square around spawn, decodes legacy block arrays, builds exposed cube faces, and renders through OpenGL ES 2.0.

The client currently uses a simple palette rather than Blockman GO's original texture/material pipeline. Movement is local to the phone; player state is not synchronized to other clients.

## Original Blockman GO client / game protocol

The extracted base APK contains the native game engine and a game catalogue, but the original multiplayer handshake, RakNet packet schema and per-game server contract have not been implemented here. Do not treat the diagnostic UDP listener as the game transport.

## Data boundary

The repository contains code and analysis notes, not the extracted APK, native libraries, original game assets, Sky Block region files, account database, admin bootstrap password, or local runtime logs. Supply the world data locally as described in incoming/README.md.