
# Enz1GO Sky Block Android Client

Version 0.3.1-debug. Native Android client for the Enz1GO LAN world-data and block-overlay API.

## Implemented
- Connects to the PC over LAN using HTTP.
- Checks /api/v1/status and sends /api/v1/client/hello.
- Loads Sky Block (g1048) world metadata and a 3x3 chunk area around spawn.
- Renders legacy Anvil/NBT blocks in OpenGL ES 2.0.
- Local walk/look/jump controls.
- Aims at blocks, breaks them, and places stone with server-persisted block overrides.
- Reloaded chunks apply server overrides; original .mca map files stay unchanged.
- Remembers the server URL.

## Not implemented
- Original Blockman GO native game handshake / RakNet transport.
- Multiplayer player synchronization and avatars.
- Inventory, item drops, mining progression, crafting, farming, mobs, NPCs and full Sky Block rules.
- Original engine texture/material pipeline. This first 3D viewer uses a basic color palette and a simple sky background.
- Original Blockman GO client compatibility. This APK is a separate test client.

Default server: http://192.168.1.100:8080

Build with Android Gradle Plugin 9.5.0, Gradle 9.6.0, JDK 17, Android SDK 36.