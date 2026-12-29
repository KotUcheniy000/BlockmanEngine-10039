
# Network / realtime reverse-engineering notes

Target: Blockman GO base APK `com.sandboxol.blockymods-5821.apk`.

## Confirmed findings

### Realtime session bootstrap
Source: `reverse\jadx_dex_only\sources\com\sandboxol\realtime\RealtimePickaxeApi.java`
- HTTP method: POST
- Relative endpoint: `/user/api/v1/realtime/session`
- Header: `X-Realtime-Session-Platform: android`
- Header: `X-Realtime-Session-Reason: <reason>`
- Returns `NetworkResponse<HttpResponse<RealtimeSession>, ErrorResponse>`.
- Retrofit base URL comes from `BaseApplication.getApp().getMetaDataBaseUrl()` with backup URL `getMetaDataBackupBaseUrl()`.

### RealtimeSession response model
Source: `RealtimeSession.java`
Fields: `token`, `sessionToken`, `subscriptions: Map<String,String>`, `websocketUrl`, `regionId`, `unit`, `environment`, `expiresIn`.
Interpretation: HTTP bootstrap provides temporary credentials/subscription metadata and the WebSocket endpoint. Treat these values as runtime credentials; do not hardcode or reuse tokens.

### WebSocket transport
Source: `client.proto` in the base APK root.
This is Centrifugo Protocol v2 (`centrifugal.centrifuge.protocol`), not a Blockman-specific world-state schema.
It defines Command/Reply and connect, subscribe, unsubscribe, publish, presence, presence_stats, history, ping, send, RPC, refresh and sub-refresh operations; server pushes include publication, join, leave, message, subscribe, connect, disconnect and refresh.
Publication payload is opaque `bytes data`; app-specific payload formats remain unidentified.

### Realtime event envelope
Source: `RealtimeEvent.java`.
JSON model fields: `schemaVersion`, `eventId`, `eventType`, `environment`, `sourceUnit`, `uid`, `deliveryClass`, `occurredAt`, `expiresAt`, `traceId`, `payload`.
This appears to be a generic application event envelope; not yet proven to be gameplay packets.

### Native engine
The ABI split APKs contain `libBlockMan.so`, `libBlockManv2.so`, `libBlockManv4.so`, and `libgojni.so`, plus audio, crash, security and RTC libraries.
The native BlockMan engine is a likely next target for world networking because the Java/Kotlin layer currently exposes the realtime session bootstrap but not a clear world-state packet schema.

## Corrections
`assets\blockman_online_protocol.txt` is a terms/privacy document, not a network protocol specification.
`messaging_event.proto` and `messaging_event_extension.proto` are Firebase Cloud Messaging analytics schemas, not gameplay messages.

## Unknowns
- Which realtime channels carry world state.
- How application payload bytes are encoded.
- Whether actual gameplay transport is separate from the Centrifugo realtime service.
- Native engine world-network implementation and proprietary packet definitions.

## Next steps
1. Trace the call site for `exchangeSession` and realtime client setup.
2. Trace how `websocketUrl`, `token`, `sessionToken` and `subscriptions` are consumed.
3. Identify channel naming and event types without collecting live credentials.
4. Inspect exported symbols/strings in `libBlockManv4.so` and `libgojni.so`; if stripped, map JNI registration and disassemble relevant routines.
5. Map lobby REST APIs (login, game list, room details/join) separately from the world protocol.