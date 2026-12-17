"""Native Non-Intrusive Desktop Attention Toast Popup for Roshi's Live Chat MCP.

When an AI agent needs to talk to the user on their laptop (e.g. needs a decision, wants to share
an update, or is calling from across the room), spawns a crisp dark-navy & metallic-gold bottom-right
toast card (pure stdlib `tkinter`, never steals keyboard focus!) with:
  - AI portrait thumbnail + display name + message/question preview
  - One-click **Answer / Open Live Chat** (opens `https://roshi.livechat.local/`), **Repeat Aloud**,
    and **Dismiss** buttons wired directly back to the live daemon HTTP API.
"""

from __future__ import annotations

import argparse
import json
import subprocess
import sys
import urllib.request
from pathlib import Path
from typing import Any

from . import CANONICAL_URL, DEFAULT_DASHBOARD_PORT


def _post_local(url: str, payload: dict[str, Any]) -> None:
    try:
        req = urllib.request.Request(
            url,
            data=json.dumps(payload).encode("utf-8"),
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        with urllib.request.urlopen(req, timeout=2.5):
            pass
    except Exception:
        pass


def show_desktop_attention_toast(
    *,
    title: str,
    message: str,
    room_id: str = "",
    ai_name: str = "AI Partner",
    avatar_path: str = "",
    port: int = DEFAULT_DASHBOARD_PORT,
    timeout_sec: int = 35,
) -> dict[str, Any]:
    """Launch a detached bottom-right sanctuary toast popup on the user's desktop."""
    cmd = [
        sys.executable,
        "-m",
        "live_chat_mcp.attention_toast",
        "--title",
        str(title or f"{ai_name} wants to talk"),
        "--message",
        str(message or "Open Live Chat to reply or speak from across the room."),
        "--room-id",
        str(room_id),
        "--ai-name",
        str(ai_name),
        "--avatar",
        str(avatar_path or ""),
        "--port",
        str(int(port)),
        "--timeout",
        str(max(8, min(180, int(timeout_sec)))),
    ]
    kwargs: dict[str, Any] = {"stdout": subprocess.DEVNULL, "stderr": subprocess.DEVNULL, "stdin": subprocess.DEVNULL}
    if sys.platform == "win32":
        kwargs["creationflags"] = (
            getattr(subprocess, "DETACHED_PROCESS", 0x00000008)
            | getattr(subprocess, "CREATE_NEW_PROCESS_GROUP", 0x00000200)
        )
    else:
        kwargs["start_new_session"] = True
    try:
        proc = subprocess.Popen(cmd, **kwargs)
        return {"ok": True, "pid": proc.pid, "canonical_url": f"{CANONICAL_URL}/"}
    except Exception as exc:
        return {"ok": False, "error": str(exc)}


def _run_toast_gui(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(description="Roshi Live Chat Desktop Attention Toast")
    parser.add_argument("--title", default="AI wants to talk")
    parser.add_argument("--message", default="")
    parser.add_argument("--room-id", default="")
    parser.add_argument("--ai-name", default="AI Partner")
    parser.add_argument("--avatar", default="")
    parser.add_argument("--port", type=int, default=DEFAULT_DASHBOARD_PORT)
    parser.add_argument("--timeout", type=int, default=35)
    args = parser.parse_args(argv)

    import tkinter as tk

    root = tk.Tk()
    root.overrideredirect(True)
    root.attributes("-topmost", True)
    try:
        root.attributes("-alpha", 0.97)
    except Exception:
        pass
    root.configure(bg="#d4a853")

    w, h = 410, 178
    sw = root.winfo_screenwidth()
    sh = root.winfo_screenheight()
    x = max(16, sw - w - 22)
    y = max(16, sh - h - 64)
    root.geometry(f"{w}x{h}+{x}+{y}")

    inner = tk.Frame(root, bg="#0b1526", padx=14, pady=12)
    inner.pack(fill="both", expand=True, padx=2, pady=2)

    top = tk.Frame(inner, bg="#0b1526")
    top.pack(fill="x")

    photo_ref = None
    if args.avatar and Path(args.avatar).is_file():
        try:
            from PIL import Image, ImageOps, ImageTk

            im = ImageOps.fit(Image.open(args.avatar).convert("RGB"), (52, 52))
            photo_ref = ImageTk.PhotoImage(im)
            lbl_img = tk.Label(top, image=photo_ref, bg="#0b1526", bd=1, relief="solid")
            lbl_img.image = photo_ref  # type: ignore[attr-defined]
            lbl_img.pack(side="left", padx=(0, 10))
        except Exception:
            pass

    txt_col = tk.Frame(top, bg="#0b1526")
    txt_col.pack(side="left", fill="both", expand=True)
    tk.Label(
        txt_col,
        text=f"✦ {args.title}",
        fg="#d4a853",
        bg="#0b1526",
        font=("Segoe UI", 10, "bold"),
        anchor="w",
    ).pack(fill="x")
    tk.Label(
        txt_col,
        text=args.message[:180],
        fg="#eef4ff",
        bg="#0b1526",
        font=("Segoe UI", 9),
        wraplength=310,
        justify="left",
        anchor="w",
    ).pack(fill="x", pady=(4, 0))

    tk.Label(
        inner,
        text="Tip: Speak from across the room — say 'repeat' or 'louder' anytime.",
        fg="#94a3b8",
        bg="#0b1526",
        font=("Segoe UI", 8),
        anchor="w",
    ).pack(fill="x", pady=(8, 6))

    btns = tk.Frame(inner, bg="#0b1526")
    btns.pack(fill="x")

    base_api = f"http://127.0.0.1:{int(args.port)}/api/v1"

    def _on_answer() -> None:
        _post_local(f"{base_api}/app/open", {})
        root.destroy()

    def _on_repeat() -> None:
        if args.room_id:
            _post_local(f"{base_api}/rooms/{args.room_id}/repeat", {"boost_volume": True})

    tk.Button(
        btns,
        text="Open Live Chat",
        command=_on_answer,
        bg="#d4a853",
        fg="#08101c",
        activebackground="#e5bd6a",
        relief="flat",
        font=("Segoe UI", 9, "bold"),
        padx=10,
        pady=4,
        cursor="hand2",
    ).pack(side="left", padx=(0, 6))

    tk.Button(
        btns,
        text="↻ Repeat Aloud",
        command=_on_repeat,
        bg="#162947",
        fg="#38bdf8",
        activebackground="#1f385f",
        relief="flat",
        font=("Segoe UI", 9, "bold"),
        padx=10,
        pady=4,
        cursor="hand2",
    ).pack(side="left", padx=(0, 6))

    tk.Button(
        btns,
        text="Dismiss",
        command=root.destroy,
        bg="#122138",
        fg="#94a3b8",
        activebackground="#1c304f",
        relief="flat",
        font=("Segoe UI", 9),
        padx=10,
        pady=4,
        cursor="hand2",
    ).pack(side="right")

    root.after(int(args.timeout) * 1000, root.destroy)
    root.mainloop()
    return 0


if __name__ == "__main__":
    raise SystemExit(_run_toast_gui(sys.argv[1:]))
