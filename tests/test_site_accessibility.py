"""Accessibility, WAI-ARIA, responsive layout & 10-locale auto-init tests for Roshi's Live Chat MCP."""

from __future__ import annotations

import urllib.request
from pathlib import Path

from live_chat_mcp.dashboard_ui import LAN_JOIN_HTML, STUDIO_HTML
from live_chat_mcp.lan_share import LAN_SHARE_WIDGET_SCRIPT, render_lan_signin_gate_html

REPO_ROOT = Path(__file__).resolve().parent.parent
SITE_DIR = REPO_ROOT / "site"
SUPPORTED_LOCALES = ("en", "es", "zh", "hi", "ar", "pt", "fr", "ja", "de", "ko")


def test_static_site_wai_aria_and_landmarks() -> None:
    pages = ("index.html", "modes.html", "setup.html", "tools.html", "video-brain.html")
    for page in pages:
        html = (SITE_DIR / page).read_text(encoding="utf-8")
        assert 'class="skip-link"' in html
        assert 'href="#main-content"' in html
        assert '<header class="site-header" role="banner">' in html
        assert '<nav class="nav"' in html
        assert '<main class="wrap" id="main-content" tabindex="-1">' in html
        assert '<footer class="footer" role="contentinfo">' in html
        assert 'id="siteLocaleSelect"' in html
        assert 'id="navToggleBtn"' in html
        assert 'id="siteLiveStatus"' in html
        assert f'href="{page}"' in html and 'aria-current="page"' in html
        assert 'src="app.js"' in html
        assert 'alt=""' in html
        if "<table" in html:
            assert 'class="table-wrap"' in html
            assert '<th scope="col">' in html


def test_static_site_styles_and_locale_script() -> None:
    css = (SITE_DIR / "style.css").read_text(encoding="utf-8")
    assert ":focus-visible" in css
    assert ".skip-link" in css
    assert ".table-wrap" in css
    assert "@media (max-width: 720px)" in css
    assert "@media (prefers-reduced-motion: reduce)" in css

    app_js = (SITE_DIR / "app.js").read_text(encoding="utf-8")
    for loc in SUPPORTED_LOCALES:
        assert f"'{loc}'" in app_js or f"{loc}:" in app_js
    assert "navigator.languages" in app_js
    assert "Intl.Locale" in app_js
    assert "dir = loc === 'ar' ? 'rtl' : 'ltr'" in app_js


def test_studio_and_lan_join_wai_aria_responsive_and_locales() -> None:
    assert '<html lang="en" dir="ltr">' in STUDIO_HTML
    assert 'class="skip-link" href="#main-stage"' in STUDIO_HTML
    assert 'id="studioLiveStatus"' in STUDIO_HTML
    assert '<header class="topbar" role="banner">' in STUDIO_HTML
    assert 'id="main-stage" tabindex="-1"' in STUDIO_HTML
    assert 'id="settingsDrawer" role="dialog" aria-modal="true"' in STUDIO_HTML
    assert 'id="installModal" role="dialog" aria-modal="true"' in STUDIO_HTML
    assert 'id="studioLocaleSelect"' in STUDIO_HTML
    assert ":focus-visible" in STUDIO_HTML
    assert "@media (max-width: 900px)" in STUDIO_HTML
    assert "@media (prefers-reduced-motion: reduce)" in STUDIO_HTML
    assert "LC_SUPPORTED_LOCALES" in STUDIO_HTML
    assert "navigator.languages" in STUDIO_HTML
    assert "Intl.Locale" in STUDIO_HTML

    assert '<html lang="en" dir="ltr">' in LAN_JOIN_HTML
    assert "maximum-scale=1.0" not in LAN_JOIN_HTML
    assert 'class="skip-link" href="#main-join"' in LAN_JOIN_HTML
    assert '<main class="wrap" id="main-join" tabindex="-1">' in LAN_JOIN_HTML
    assert 'for="nameIn"' in LAN_JOIN_HTML
    assert 'for="roleIn"' in LAN_JOIN_HTML
    assert 'id="joinLocaleSelect"' in LAN_JOIN_HTML
    assert 'role="log" aria-live="polite"' in LAN_JOIN_HTML
    assert "border-inline-start:" in LAN_JOIN_HTML


def test_lan_share_gate_and_widget_accessibility() -> None:
    gate = render_lan_signin_gate_html("Roshi's Live Chat MCP", canonical_hostname="roshi.livechat.local").decode("utf-8")
    assert 'class="skip-link" href="#main-content"' in gate
    assert '<main class="card" id="main-content" tabindex="-1">' in gate
    assert 'for="tok-input"' in gate
    assert 'id="lanLocaleSelect"' in gate
    assert 'aria-live="polite"' in gate
    assert ":focus-visible" in gate
    assert "Intl.Locale" in gate
    assert "calc(100vw - 32px)" in LAN_SHARE_WIDGET_SCRIPT
    assert 'aria-pressed="' in LAN_SHARE_WIDGET_SCRIPT


def test_live_http_serves_accessible_studio_and_join(monkeypatch, tmp_path: Path) -> None:
    from live_chat_mcp import dashboard

    monkeypatch.setenv("ROSHI_LIVE_CHAT_HOME", str(tmp_path / "live-chat-home"))
    monkeypatch.setattr(dashboard, "register_with_server_manager", lambda **kw: {"registered": False})
    dashboard._GLOBAL_MANAGER = None
    res = dashboard.start_dashboard_server(port=0, background=True)
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
    try:
        assert res["ok"] is True
        port = res["port"]
        with opener.open(f"http://127.0.0.1:{port}/", timeout=5) as r:
            studio_body = r.read().decode("utf-8")
        assert 'id="studioLocaleSelect"' in studio_body
        assert 'href="#main-stage"' in studio_body
        with opener.open(f"http://127.0.0.1:{port}/join", timeout=5) as r:
            join_body = r.read().decode("utf-8")
        assert 'id="joinLocaleSelect"' in join_body
        assert 'href="#main-join"' in join_body
    finally:
        dashboard.stop_dashboard_server()
        dashboard._GLOBAL_MANAGER = None
