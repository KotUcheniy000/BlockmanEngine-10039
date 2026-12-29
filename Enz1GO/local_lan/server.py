
from __future__ import annotations

import ipaddress
import json
import secrets
import socket
import socketserver
import threading
import time
from datetime import datetime, timezone
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlparse

from world_loader import AnvilWorld
from admin_control import AdminStore

ROOT = Path(__file__).resolve().parent
PROJECT = ROOT.parent
DATA = json.loads((ROOT / "data" / "games.json").read_text(encoding="utf-8"))
CFG = json.loads((ROOT / "config.json").read_text(encoding="utf-8"))
HTTP_PORT = int(CFG.get("http_port", 8080))
UDP_PORT = int(CFG.get("udp_diag_port", 19133))
VERSION = "0.3.0-skyblock-interactive"
STARTED = time.time()
ROOMS: dict[str, dict] = {}
PLAYERS: dict[str, dict] = {}
LOCK = threading.RLock()
ADMIN = AdminStore(ROOT / "data")

WORLD_DIR = PROJECT / "incoming" / "g1048.10161" / "g1048"
WORLD_CONFIG = PROJECT / "incoming" / "g1048.10161" / "config.yml"
WORLD = AnvilWorld(WORLD_DIR, WORLD_CONFIG)
OVERRIDES_PATH = ROOT / "data" / "world_overrides.json"


def _load_overrides() -> dict[str, dict]:
    try:
        raw = json.loads(OVERRIDES_PATH.read_text(encoding="utf-8"))
        return raw if isinstance(raw, dict) else {}
    except FileNotFoundError:
        return {}
    except (OSError, json.JSONDecodeError):
        return {}


WORLD_OVERRIDES = _load_overrides()


def _save_overrides() -> None:
    OVERRIDES_PATH.parent.mkdir(parents=True, exist_ok=True)
    temp = OVERRIDES_PATH.with_suffix(".tmp")
    temp.write_text(json.dumps(WORLD_OVERRIDES, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    temp.replace(OVERRIDES_PATH)


def _block_key(x: int, y: int, z: int) -> str:
    return f"{x},{y},{z}"


def lan_ip() -> str:
    sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        sock.connect((CFG.get("gateway_hint", "192.168.1.1"), 9))
        return sock.getsockname()[0]
    except OSError:
        return "127.0.0.1"
    finally:
        sock.close()


def local_peer(host: str) -> bool:
    try:
        ip = ipaddress.ip_address(host.split("%", 1)[0])
        return ip.is_private or ip.is_loopback or ip.is_link_local
    except ValueError:
        return False


def as_json(obj) -> bytes:
    return json.dumps(obj, ensure_ascii=False, separators=(",", ":")).encode("utf-8")


class HTTP(ThreadingHTTPServer):
    daemon_threads = True
    allow_reuse_address = True


class API(BaseHTTPRequestHandler):
    server_version = "Enz1GO-LAN/" + VERSION

    def log_message(self, fmt, *args):
        print("[HTTP]", self.client_address[0], fmt % args, flush=True)

    def send_data(self, code: int, obj, content_type: str = "application/json; charset=utf-8"):
        payload = obj if isinstance(obj, bytes) else as_json(obj)
        self.send_response(code)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(payload)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Methods", "GET, POST, OPTIONS")
        self.send_header("Access-Control-Allow-Headers", "Content-Type")
        self.end_headers()
        self.wfile.write(payload)

    def local_only(self) -> bool:
        if local_peer(self.client_address[0]):
            return True
        self.send_data(403, {"ok": False, "error": "LAN-only server"})
        return False

    def admin_local_only(self) -> bool:
        host = self.client_address[0].split("%", 1)[0]
        try:
            ip = ipaddress.ip_address(host)
            if isinstance(ip, ipaddress.IPv6Address) and ip.ipv4_mapped:
                ip = ip.ipv4_mapped
            if ip.is_loopback:
                return True
        except ValueError:
            pass
        self.send_data(403, {"ok": False, "error": "Admin panel is available on this PC only (127.0.0.1)"})
        return False

    def admin_account(self):
        header = self.headers.get("Authorization", "")
        token = header[7:].strip() if header.lower().startswith("bearer ") else ""
        account = ADMIN.account_for_token(token) if token else None
        if not account or account.get("role") != "admin":
            self.send_data(401, {"ok": False, "error": "Admin login required"})
            return None
        return account

    def read_body(self) -> dict:
        length = int(self.headers.get("Content-Length", "0"))
        if length < 0 or length > 65536:
            raise ValueError("Body too large")
        body = json.loads(self.rfile.read(length).decode("utf-8") if length else "{}")
        if not isinstance(body, dict):
            raise ValueError("JSON object required")
        return body

    def query_int(self, query: dict, key: str, required: bool = True, default: int = 0) -> int:
        values = query.get(key)
        if not values:
            if required:
                raise ValueError(f"Missing query parameter: {key}")
            return default
        return int(values[0])

    def do_OPTIONS(self):
        if not self.local_only():
            return
        self.send_response(204)
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Methods", "GET, POST, OPTIONS")
        self.send_header("Access-Control-Allow-Headers", "Content-Type")
        self.send_header("Content-Length", "0")
        self.end_headers()

    def do_GET(self):
        if not self.local_only():
            return
        parsed = urlparse(self.path)
        path = parsed.path.rstrip("/") or "/"
        query = parse_qs(parsed.query)

        if path == "/admin":
            if not self.admin_local_only():
                return
            self.send_data(200, (ROOT / "web" / "admin.html").read_bytes(), "text/html; charset=utf-8")
            return

        if path.startswith("/api/v1/admin/"):
            if not self.admin_local_only():
                return
            if not self.admin_account():
                return
            if path == "/api/v1/admin/accounts":
                self.send_data(200, {"ok": True, "accounts": ADMIN.list_accounts()})
                return
            if path == "/api/v1/admin/overview":
                accounts = ADMIN.list_accounts()
                announcements = ADMIN.get_announcements(0, "g1048", 200)
                self.send_data(200, {
                    "ok": True, "accounts": len(accounts),
                    "admins": sum(1 for a in accounts if a["role"] == "admin"),
                    "announcements": len(announcements),
                })
                return
            self.send_data(404, {"ok": False, "error": "Unknown admin endpoint"})
            return

        if path == "/api/v1/account/me":
            header = self.headers.get("Authorization", "")
            token = header[7:].strip() if header.lower().startswith("bearer ") else ""
            account = ADMIN.account_for_token(token) if token else None
            if not account:
                self.send_data(401, {"ok": False, "error": "Login required"})
            else:
                self.send_data(200, {"ok": True, "account": account})
            return

        if path == "/api/v1/announcements":
            try:
                after_id = int(query.get("after_id", ["0"])[0])
                game_id = str(query.get("game_id", ["g1048"])[0])
                messages = ADMIN.get_announcements(after_id, game_id)
                self.send_data(200, {"ok": True, "messages": messages, "next_after_id": messages[-1]["id"] if messages else after_id})
            except ValueError as exc:
                self.send_data(400, {"ok": False, "error": str(exc)})
            return

        if path == "/download/enz1go-skyblock-debug.apk":
            apk_path = PROJECT / "mobile" / "app" / "build" / "outputs" / "apk" / "debug" / "app-debug.apk"
            if not apk_path.is_file():
                self.send_data(404, {"ok": False, "error": "APK has not been built"})
                return
            try:
                size = apk_path.stat().st_size
                self.send_response(200)
                self.send_header("Content-Type", "application/vnd.android.package-archive")
                self.send_header("Content-Length", str(size))
                self.send_header("Content-Disposition", 'attachment; filename="Enz1GO-SkyBlock-0.3.1-debug.apk"')
                self.send_header("Cache-Control", "no-store")
                self.send_header("X-Content-Type-Options", "nosniff")
                self.end_headers()
                with apk_path.open("rb") as apk_file:
                    while True:
                        chunk = apk_file.read(64 * 1024)
                        if not chunk:
                            break
                        self.wfile.write(chunk)
            except (BrokenPipeError, ConnectionResetError):
                print("[APK] client disconnected during download", flush=True)
            return

        if path == "/downloads/Enz1GO-SkyBlock-0.1.0.apk":
            apk_path = ROOT / "downloads" / "Enz1GO-SkyBlock-0.1.0.apk"
            if not apk_path.is_file():
                self.send_data(404, {"ok": False, "error": "APK not built"})
                return
            payload = apk_path.read_bytes()
            self.send_response(200)
            self.send_header("Content-Type", "application/vnd.android.package-archive")
            self.send_header("Content-Length", str(len(payload)))
            self.send_header("Content-Disposition", 'attachment; filename="Enz1GO-SkyBlock-0.1.0.apk"')
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            self.wfile.write(payload)
            return

        if path in ("/", "/client"):
            self.send_data(200, (ROOT / "web" / "index.html").read_bytes(), "text/html; charset=utf-8")
            return

        if path == "/api/v1/status":
            self.send_data(200, {
                "ok": True,
                "server": "Enz1GO LAN",
                "version": VERSION,
                "mode": "Sky Block world-data API + local-only admin/account/chat services; original Blockman gameplay protocol is still under development",
                "lan_ip": lan_ip(),
                "uptime_seconds": round(time.time() - STARTED, 1),
                "listeners": {
                    "http": {"bind": "0.0.0.0", "port": HTTP_PORT},
                    "udp_diagnostic": {
                        "bind": "0.0.0.0", "port": UDP_PORT,
                        "protocol": "E1PING/E1PONG (test only; not RakNet)",
                    },
                },
                "world": {"game_id": "g1048", "status": "loaded", "format": "Anvil/NBT"},
                "gameplay_features": {
                    "world_block_editing": "implemented_over_http",
                    "block_override_storage": "local_lan/data/world_overrides.json",
                    "player_movement_sync": "not_implemented",
                    "original_blockman_transport": "not_implemented",
                },
                "game_transport": {
                    "status": "not_implemented",
                    "note": "The original Blockman GO RakNet/game handshake and packet schema are still being researched; HTTP world data is available.",
                },
            })
            return

        if path == "/api/v1/games":
            self.send_data(200, {
                "ok": True, "source": "APK assets/game_list.json",
                "is_live_catalogue": False, "count": len(DATA), "games": list(DATA.values()),
            })
            return

        if path.startswith("/api/v1/games/"):
            gid = path.rsplit("/", 1)[-1]
            game = DATA.get(gid)
            self.send_data(200, {"ok": True, "game": game}) if game else self.send_data(
                404, {"ok": False, "error": "Unknown game id"}
            )
            return

        if path == "/api/v1/world/info":
            try:
                self.send_data(200, {"ok": True, "game_id": "g1048", "game_name": "Sky Block", "world": WORLD.world_info()})
            except Exception as exc:
                self.send_data(500, {"ok": False, "error": f"World scan failed: {exc}"})
            return

        if path == "/api/v1/world/chunk":
            try:
                cx = self.query_int(query, "x")
                cz = self.query_int(query, "z")
                payload = WORLD.chunk_payload(cx, cz, include_light=True)
                overlays = []
                with LOCK:
                    overlay_snapshot = list(WORLD_OVERRIDES.items())
                for coord, value in overlay_snapshot:
                    try:
                        ox, oy, oz = (int(part) for part in coord.split(","))
                    except (TypeError, ValueError):
                        continue
                    if ox // 16 == cx and oz // 16 == cz and 0 <= oy <= 255:
                        overlays.append({
                            "x": ox, "y": oy, "z": oz,
                            "block_id": int(value.get("block_id", 0)),
                            "meta": int(value.get("meta", 0)),
                        })
                payload["overrides"] = overlays
                self.send_data(200, {"ok": True, **payload})
            except KeyError as exc:
                self.send_data(404, {"ok": False, "error": str(exc)})
            except (ValueError, WorldFormatError) as exc:
                self.send_data(400, {"ok": False, "error": str(exc)})
            except Exception as exc:
                self.send_data(500, {"ok": False, "error": f"Chunk read failed: {exc}"})
            return

        if path == "/api/v1/world/block":
            try:
                x = self.query_int(query, "x")
                y = self.query_int(query, "y")
                z = self.query_int(query, "z")
                block = WORLD.block_at(x, y, z)
                key = _block_key(x, y, z)
                with LOCK:
                    override = WORLD_OVERRIDES.get(key)
                if override:
                    block.update(override)
                    block["overridden"] = True
                self.send_data(200, {"ok": True, "block": block})
            except KeyError as exc:
                self.send_data(404, {"ok": False, "error": str(exc)})
            except (ValueError, WorldFormatError) as exc:
                self.send_data(400, {"ok": False, "error": str(exc)})
            except Exception as exc:
                self.send_data(500, {"ok": False, "error": f"Block read failed: {exc}"})
            return

        if path == "/api/v1/players":
            with LOCK:
                players = list(PLAYERS.values())
            self.send_data(200, {"ok": True, "count": len(players), "players": players})
            return

        if path == "/api/v1/rooms":
            with LOCK:
                rooms = list(ROOMS.values())
            self.send_data(200, {"ok": True, "count": len(rooms), "rooms": rooms})
            return

        self.send_data(404, {"ok": False, "error": "Not found"})

    def do_POST(self):
        if not self.local_only():
            return
        path = urlparse(self.path).path.rstrip("/")
        try:
            body = self.read_body()
        except Exception as exc:
            self.send_data(400, {"ok": False, "error": str(exc)})
            return

        if path == "/api/v1/admin/login":
            if not self.admin_local_only():
                return
            try:
                result = ADMIN.login("admin", str(body.get("password", "")))
                if result["account"]["role"] != "admin":
                    self.send_data(403, {"ok": False, "error": "Not an administrator"})
                    return
                self.send_data(200, {"ok": True, **result})
            except PermissionError as exc:
                self.send_data(401, {"ok": False, "error": str(exc)})
            return

        if path == "/api/v1/auth/register":
            try:
                account = ADMIN.register(body.get("username", ""), body.get("password", ""))
                result = ADMIN.login(account["username"], body.get("password", ""))
                self.send_data(201, {"ok": True, **result})
            except (ValueError, PermissionError) as exc:
                self.send_data(400, {"ok": False, "error": str(exc)})
            return

        if path == "/api/v1/auth/login":
            try:
                result = ADMIN.login(body.get("username", ""), body.get("password", ""))
                self.send_data(200, {"ok": True, **result})
            except PermissionError as exc:
                self.send_data(401, {"ok": False, "error": str(exc)})
            return

        if path.startswith("/api/v1/admin/"):
            if not self.admin_local_only():
                return
            if not self.admin_account():
                return
            try:
                if path == "/api/v1/admin/accounts":
                    account = ADMIN.create_account(
                        body.get("username", ""), body.get("password", ""), body.get("role", "player")
                    )
                    self.send_data(201, {"ok": True, "account": account})
                    return
                if path == "/api/v1/admin/announcements":
                    announcement = ADMIN.broadcast(body.get("game_id", "*"), body.get("message", ""))
                    self.send_data(201, {"ok": True, "announcement": announcement})
                    return
                parts = path.strip("/").split("/")
                if len(parts) == 6 and parts[4].isdigit():
                    account_id, action = int(parts[4]), parts[5]
                    if action == "update":
                        account = ADMIN.update_account(account_id, body)
                        self.send_data(200, {"ok": True, "account": account})
                        return
                    if action == "delete":
                        ADMIN.delete_account(account_id)
                        self.send_data(200, {"ok": True, "deleted": account_id})
                        return
                    if action == "ban":
                        account = ADMIN.ban_account(account_id, body.get("duration_seconds"), body.get("reason", ""))
                        self.send_data(200, {"ok": True, "account": account})
                        return
                    if action == "unban":
                        account = ADMIN.unban_account(account_id)
                        self.send_data(200, {"ok": True, "account": account})
                        return
                self.send_data(404, {"ok": False, "error": "Unknown admin endpoint"})
            except KeyError as exc:
                self.send_data(404, {"ok": False, "error": str(exc)})
            except (ValueError, PermissionError) as exc:
                self.send_data(400, {"ok": False, "error": str(exc)})
            except Exception as exc:
                self.send_data(500, {"ok": False, "error": f"Admin operation failed: {exc}"})
            return

        if path == "/api/v1/client/hello":
            player_name = str(body.get("client_name", "unknown"))[:64]
            self.send_data(200, {
                "ok": True, "message": "Phone reached Enz1GO LAN server",
                "client_name": player_name, "received_at": datetime.now(timezone.utc).isoformat(),
                "server_ip": lan_ip(),
            })
            return

        if path == "/api/v1/world/block":
            try:
                x, y, z = int(body["x"]), int(body["y"]), int(body["z"])
                block_id = int(body["block_id"])
                meta = int(body.get("meta", 0))
                if not 0 <= y <= 255:
                    raise ValueError("y must be in range 0..255")
                if not 0 <= block_id <= 4095 or not 0 <= meta <= 15:
                    raise ValueError("block_id must be 0..4095 and meta 0..15")
                # Validate that the source chunk exists before writing an overlay.
                WORLD.get_chunk(x // 16, z // 16)
                key = _block_key(x, y, z)
                with LOCK:
                    WORLD_OVERRIDES[key] = {"block_id": block_id, "meta": meta}
                    _save_overrides()
                self.send_data(200, {
                    "ok": True, "saved": True, "storage": "world_overrides.json",
                    "block": {"x": x, "y": y, "z": z, "block_id": block_id, "meta": meta, "overridden": True},
                })
            except KeyError as exc:
                self.send_data(404, {"ok": False, "error": f"Missing field or chunk: {exc}"})
            except ValueError as exc:
                self.send_data(400, {"ok": False, "error": str(exc)})
            except Exception as exc:
                self.send_data(500, {"ok": False, "error": f"Overlay write failed: {exc}"})
            return

        if path == "/api/v1/rooms":
            gid = str(body.get("game_id", ""))
            if gid not in DATA:
                self.send_data(400, {"ok": False, "error": "Unknown game_id"})
                return
            room = {
                "room_id": "lan-" + secrets.token_hex(4),
                "game_id": gid,
                "game_name": DATA[gid]["name"],
                "status": "created_not_playable_yet",
                "created_at": datetime.now(timezone.utc).isoformat(),
                "players": 0, "max_players": 16,
                "note": "Room metadata works; native game transport is not implemented.",
            }
            with LOCK:
                ROOMS[room["room_id"]] = room
            self.send_data(201, {"ok": True, "room": room})
            return

        if path.startswith("/api/v1/rooms/") and path.endswith("/join"):
            room_id = path.split("/")[-2]
            with LOCK:
                room = ROOMS.get(room_id)
            if not room:
                self.send_data(404, {"ok": False, "error": "Room not found"})
            else:
                self.send_data(501, {
                    "ok": False, "phase": "protocol_research",
                    "error": "RakNet/game handshake is not implemented yet.", "room": room,
                })
            return

        self.send_data(404, {"ok": False, "error": "Not found"})


class UDP(socketserver.BaseRequestHandler):
    def handle(self):
        data, sock = self.request
        if not local_peer(self.client_address[0]):
            return
        reply = b"E1PONG" if data == b"E1PING" else (
            b"E1ERR:UNKNOWN" if data.startswith(b"E1") else b"ENZ1GO-DIAG-ONLY"
        )
        sock.sendto(reply, self.client_address)
        print(f"[UDP-DIAG] {self.client_address[0]}:{self.client_address[1]} bytes={len(data)}", flush=True)


def main():
    info = WORLD.world_info()
    print("=" * 58)
    print(f"Enz1GO LAN {VERSION}")
    print(f"Mobile client: http://{lan_ip()}:{HTTP_PORT}/client")
    print(f"HTTP bind 0.0.0.0:{HTTP_PORT} | UDP diagnostic bind 0.0.0.0:{UDP_PORT}")
    print(f"Sky Block world loaded: {info['chunk_count']} chunks / {info['region_count']} regions")
    print(f"Spawn: {info['spawn']}")
    print("WARNING: UDP diagnostic port is NOT the game port; RakNet is not implemented.")
    http = HTTP(("0.0.0.0", HTTP_PORT), API)
    udp = socketserver.ThreadingUDPServer(("0.0.0.0", UDP_PORT), UDP)
    udp.daemon_threads = True
    threading.Thread(target=udp.serve_forever, daemon=True).start()
    try:
        http.serve_forever()
    except KeyboardInterrupt:
        print("Stopping...")
    finally:
        http.shutdown()
        udp.shutdown()
        http.server_close()
        udp.server_close()


if __name__ == "__main__":
    main()