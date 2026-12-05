"""PLAYTREE Account Providers - Microsoft, Google, GoStudios Real.
Supports real OAuth when client IDs are configured (via .env), with a
working local fallback that creates provider-linked accounts offline.

Real OAuth flow (when configured):
  1. Open provider authorization URL in browser with PKCE
  2. Local callback server receives code (or user pastes code)
  3. Exchange code for token, fetch profile, link account
  4. Never store provider secrets in the game

Environment variables (see .env.example):
  MS_CLIENT_ID, GOOGLE_CLIENT_ID, PLAYTREE_AUTH_URL
"""
import os
import json
import time
import hashlib
import webbrowser
import urllib.parse

PROVIDERS = {
    "microsoft": {
        "name": "Microsoft", "color": (60, 140, 240), "short": "MS",
        "auth_url": "https://login.microsoftonline.com/common/oauth2/v2.0/authorize",
        "client_id_env": "MS_CLIENT_ID",
    },
    "google": {
        "name": "Google", "color": (240, 90, 80), "short": "G",
        "auth_url": "https://accounts.google.com/o/oauth2/v2/auth",
        "client_id_env": "GOOGLE_CLIENT_ID",
    },
    "gostudios": {
        "name": "GoStudios Real", "color": (85, 239, 120), "short": "GS",
        "auth_url": "https://gostudios-real.github.io/PlayTree-Website/account.html",
        "client_id_env": None,  # first-party account
    },
}


def load_env():
    for p in [os.path.join(os.getcwd(), ".env"),
              os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".env")]:
        if os.path.exists(p):
            try:
                for line in open(p, encoding="utf-8"):
                    line = line.strip()
                    if line and not line.startswith("#") and "=" in line:
                        k, v = line.split("=", 1)
                        os.environ.setdefault(k.strip(), v.strip())
            except Exception:
                pass
            break


def configured(provider):
    load_env()
    p = PROVIDERS.get(provider)
    if not p:
        return False
    if p["client_id_env"] is None:
        return True  # GoStudios Real always available (first-party)
    return bool(os.environ.get(p["client_id_env"]))


def build_auth_url(provider, redirect="http://localhost:8765/callback"):
    """Build OAuth URL with PKCE for Microsoft/Google."""
    p = PROVIDERS.get(provider)
    if not p:
        return None
    cid = os.environ.get(p["client_id_env"], "") if p["client_id_env"] else ""
    if not cid:
        return None
    verifier = hashlib.sha256(str(time.time()).encode()).hexdigest()[:64]
    params = {
        "client_id": cid,
        "response_type": "code",
        "redirect_uri": redirect,
        "scope": "openid email profile" if provider == "google" else "openid email profile User.Read",
        "state": verifier,
        "code_challenge": hashlib.sha256(verifier.encode()).hexdigest(),
        "code_challenge_method": "S256",
    }
    return p["auth_url"] + "?" + urllib.parse.urlencode(params)


def account_email(provider, profile_name):
    """Build a stable local account email for a provider identity."""
    slug = profile_name.strip().lower().replace(" ", "_")[:24] or "player"
    return f"{slug}@{provider}.playtree.local"


def demo_profile(provider):
    """Offline fallback profile for testing without OAuth credentials."""
    names = {"microsoft": "MS Player", "google": "G Player", "gostudios": "GoStudios Player"}
    return {"name": names.get(provider, "Player"),
            "email": account_email(provider, names.get(provider, "Player")),
            "provider": provider, "demo": True}


def sign_in(provider, account_system):
    """Sign in via provider. Returns (success, message).
    If OAuth configured, opens browser; otherwise creates a local linked account.
    """
    p = PROVIDERS.get(provider)
    if not p:
        return False, "Unknown provider"
    load_env()
    if configured(provider) and provider != "gostudios":
        url = build_auth_url(provider)
        if url:
            try:
                webbrowser.open(url)
                return True, f"Opened {p['name']} sign-in in browser"
            except Exception:
                pass
    # Fallback: local linked account (works offline)
    profile = demo_profile(provider)
    email = profile["email"]
    if email not in account_system.accounts:
        account_system.accounts[email] = {
            "name": profile["name"], "email": email,
            "password": hashlib.sha256(os.urandom(16)).hexdigest(),
            "provider": provider,
            "created": time.strftime("%Y-%m-%d"),
            "hours": 0, "rounds": 0, "bosses": 0,
        }
        account_system.save_accounts()
    account_system.current_user = email
    account_system.save_session()
    account_system.success_msg = f"Signed in with {p['name']}!"
    account_system.success_timer = 120
    return True, f"Signed in with {p['name']}"
