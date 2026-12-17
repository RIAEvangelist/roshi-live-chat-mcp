"""Unified Local-Only / Intranet (LAN) Hosting configuration for Roshi's Live Chat MCP.

Security contract:
  - Defaults strictly to ``local_only`` (``127.0.0.1``).
  - Opt-in ``intranet`` (LAN) mode enables private-network access and auto-generates a
    ``rsh_...`` Bearer token persisted at ``<state_dir>/hosting.json`` (atomic write, ``0600`` on POSIX).
  - Authenticated LAN guests can join live rooms as participants (`/join`, audio upload, live text/SSE),
    while host-only admin actions (`hosting`, `identities`, `delete`, `shutdown`) remain strictly loopback-only.
  - Routine status calls NEVER return raw ``bearer_token`` — only masked preview.
"""

from __future__ import annotations

import datetime as dt
import hmac
import ipaddress
import json
import os
import secrets
import socket
import threading
from pathlib import Path
from typing import Any

from . import CANONICAL_HOSTNAME, DEFAULT_DASHBOARD_PORT, SERVICE_ID, SERVICE_NAME
from .config import ensure_private_dir, get_default_config_dir, tighten_file_permissions
from .roshi_ecosystem import register_with_server_manager

LOCAL_HOSTNAME = CANONICAL_HOSTNAME
CANONICAL_URL = f"https://{LOCAL_HOSTNAME}/"
DEFAULT_PORT = DEFAULT_DASHBOARD_PORT
TOKEN_ENV_VAR = "ROSHI_LIVE_CHAT_DAEMON_TOKEN"

_RFC1918_NETWORKS = (
    ipaddress.IPv4Network("10.0.0.0/8"),
    ipaddress.IPv4Network("172.16.0.0/12"),
    ipaddress.IPv4Network("192.168.0.0/16"),
)
_LOCK = threading.Lock()


def default_state_dir() -> Path:
    return get_default_config_dir()


def hosting_config_path(state_dir: Path | None = None) -> Path:
    base = (state_dir or default_state_dir()).expanduser().resolve()
    return base / "hosting.json"


def generate_bearer_token() -> str:
    return f"rsh_{secrets.token_urlsafe(24)}"


def mask_token(token: str) -> str:
    clean = (token or "").strip()
    if not clean:
        return ""
    if len(clean) <= 8:
        return f"{clean[:4]}...****"
    return f"{clean[:4]}...{clean[-4:]}"


def is_rfc1918_ipv4(ip_str: str) -> bool:
    try:
        addr = ipaddress.IPv4Address((ip_str or "").strip())
    except ValueError:
        return False
    if addr.is_loopback or addr.is_link_local or addr.is_multicast or addr.is_unspecified:
        return False
    return any(addr in net for net in _RFC1918_NETWORKS)


def detect_lan_ipv4_addresses() -> list[str]:
    found: list[str] = []

    def _add(cand: str) -> None:
        ip = (cand or "").strip()
        if ip and is_rfc1918_ipv4(ip) and ip not in found:
            found.append(ip)

    for target in (("192.0.2.1", 80), ("8.8.8.8", 80)):
        sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        try:
            sock.settimeout(0.2)
            sock.connect(target)
            _add(sock.getsockname()[0])
        except OSError:
            pass
        finally:
            try:
                sock.close()
            except OSError:
                pass
    try:
        for info in socket.getaddrinfo(socket.gethostname(), None, socket.AF_INET):
            _add(str(info[4][0]))
    except OSError:
        pass
    return found


def is_loopback_address(ip: str | None) -> bool:
    raw = (ip or "").strip()
    if not raw:
        return False
    if raw.lower() == "localhost":
        return True
    if raw.startswith("::ffff:"):
        raw = raw[len("::ffff:") :]
    if "%" in raw:
        raw = raw.split("%", 1)[0]
    try:
        return ipaddress.ip_address(raw).is_loopback
    except ValueError:
        return False


def is_loopback_request(client_ip: str | None, headers: Any = None) -> bool:
    if not is_loopback_address(client_ip):
        return False
    if headers is not None:
        try:
            xff = str(headers.get("X-Forwarded-For") or "").strip()
            xri = str(headers.get("X-Real-IP") or "").strip()
        except Exception:
            xff, xri = "", ""
        if xff and not is_loopback_address(xff.split(",", 1)[0].strip()):
            return False
        if xri and not is_loopback_address(xri):
            return False
    return True


def _default_config() -> dict[str, Any]:
    return {
        "mode": "local_only",
        "require_auth": True,
        "bearer_token": "",
        "server_manager_synced": False,
        "updated_at": "",
    }


def _atomic_write_hosting(path: Path, data: dict[str, Any]) -> None:
    ensure_private_dir(path.parent)
    tmp = path.with_suffix(f".json.{os.getpid()}.{threading.get_ident()}.tmp")
    tmp.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")
    tighten_file_permissions(tmp)
    os.replace(tmp, path)
    tighten_file_permissions(path)


def load_hosting_config(state_dir: Path | None = None) -> dict[str, Any]:
    path = hosting_config_path(state_dir)
    with _LOCK:
        if not path.is_file():
            return _default_config()
        try:
            raw = json.loads(path.read_text(encoding="utf-8"))
            if isinstance(raw, dict):
                cfg = _default_config()
                cfg.update(raw)
                return cfg
        except Exception:
            pass
        return _default_config()


def save_hosting_config(cfg: dict[str, Any], state_dir: Path | None = None) -> dict[str, Any]:
    path = hosting_config_path(state_dir)
    merged = _default_config()
    merged.update(cfg)
    merged["mode"] = "intranet" if merged.get("mode") == "intranet" else "local_only"
    merged["require_auth"] = bool(merged.get("require_auth", True))
    merged["updated_at"] = dt.datetime.now(dt.timezone.utc).isoformat()
    with _LOCK:
        _atomic_write_hosting(path, merged)
    return merged


def get_effective_bearer_token(state_dir: Path | None = None) -> str:
    env_tok = os.environ.get(TOKEN_ENV_VAR, "").strip()
    if env_tok:
        return env_tok
    return str(load_hosting_config(state_dir).get("bearer_token") or "").strip()


def verify_bearer_token(candidate: str, state_dir: Path | None = None) -> bool:
    expected = get_effective_bearer_token(state_dir)
    if not expected or not candidate:
        return False
    return hmac.compare_digest(candidate.strip(), expected)


def build_hosting_status(
    *,
    port: int = DEFAULT_PORT,
    state_dir: Path | None = None,
    running: bool = False,
) -> dict[str, Any]:
    cfg = load_hosting_config(state_dir)
    mode = cfg.get("mode", "local_only")
    token = get_effective_bearer_token(state_dir)
    lan_ips = detect_lan_ipv4_addresses()
    return {
        "service_id": SERVICE_ID,
        "service_name": SERVICE_NAME,
        "mode": mode,
        "bind_host": "0.0.0.0" if mode == "intranet" else "127.0.0.1",
        "port": int(port),
        "running": bool(running),
        "canonical_url": CANONICAL_URL,
        "local_hostname": LOCAL_HOSTNAME,
        "require_auth": bool(cfg.get("require_auth", True)),
        "token_configured": bool(token),
        "token_preview": mask_token(token) if token else "",
        "lan_ips": lan_ips,
        "lan_join_urls": [f"http://{ip}:{int(port)}/join" for ip in lan_ips] if mode == "intranet" else [],
        "updated_at": cfg.get("updated_at", ""),
    }


def configure_hosting_mode(
    mode: str,
    *,
    require_auth: bool = True,
    rotate_token: bool = False,
    port: int = DEFAULT_PORT,
    state_dir: Path | None = None,
    sync_server_manager: bool = True,
) -> dict[str, Any]:
    normalized = "intranet" if str(mode or "").strip().lower() == "intranet" else "local_only"
    cfg = load_hosting_config(state_dir)
    cfg["mode"] = normalized
    cfg["require_auth"] = bool(require_auth)
    if normalized == "intranet":
        if rotate_token or not str(cfg.get("bearer_token") or "").strip():
            cfg["bearer_token"] = generate_bearer_token()
    elif rotate_token:
        cfg["bearer_token"] = generate_bearer_token()

    synced = False
    if sync_server_manager:
        reg = register_with_server_manager(port=port, expected_exposure=normalized, local_hostname=LOCAL_HOSTNAME)
        synced = bool(reg.get("registered"))
    cfg["server_manager_synced"] = synced
    save_hosting_config(cfg, state_dir)
    return build_hosting_status(port=port, state_dir=state_dir)
