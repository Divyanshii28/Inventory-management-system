import streamlit as st
import hashlib
import hmac

# ─── User Database ────────────────────────────────────────────────────────────
# In production: replace with a real DB (PostgreSQL/SQLite).
# Passwords below are SHA-256 hashed. Default credentials:
#   admin   / admin123
#   manager / manager123
#   viewer  / viewer123

def _hash(password: str) -> str:
    return hashlib.sha256(password.encode()).hexdigest()

USERS = {
    "admin": {
        "password_hash": _hash("admin123"),
        "role": "Admin",
        "name": "Admin User",
        "avatar": "A",
    },
    "manager": {
        "password_hash": _hash("manager123"),
        "role": "Manager",
        "name": "Store Manager",
        "avatar": "M",
    },
    "viewer": {
        "password_hash": _hash("viewer123"),
        "role": "Viewer",
        "name": "Staff Viewer",
        "avatar": "V",
    },
}

# Pages each role can access
ROLE_PERMISSIONS = {
    "Admin":   ["Executive Dashboard", "AI Forecasting", "Smart Inventory",
                "Expiry Risk (FEFO)", "Model Performance", "AI Assistant", "Export Reports"],
    "Manager": ["Executive Dashboard", "AI Forecasting", "Smart Inventory",
                "Expiry Risk (FEFO)", "AI Assistant", "Export Reports"],
    "Viewer":  ["Executive Dashboard", "AI Assistant"],
}

ROLE_COLORS = {
    "Admin":   "#e74c3c",
    "Manager": "#f39c12",
    "Viewer":  "#3498db",
}

# ─── Auth Logic ───────────────────────────────────────────────────────────────

def verify_login(username: str, password: str) -> bool:
    user = USERS.get(username.lower().strip())
    if not user:
        return False
    entered_hash = _hash(password)
    return hmac.compare_digest(entered_hash, user["password_hash"])

def login():
    """Renders the login page. Returns True when authenticated."""
    if st.session_state.get("authenticated"):
        return True

    # ── Page chrome ──
    st.markdown("""
        <style>
        #MainMenu, footer, header {visibility: hidden;}
        .login-wrap {
            max-width: 400px;
            margin: 60px auto 0;
            padding: 40px 36px;
            background: var(--background-color);
            border: 1px solid rgba(0,0,0,0.08);
            border-radius: 16px;
            box-shadow: 0 4px 24px rgba(0,0,0,0.07);
        }
        .login-logo {
            font-size: 2.4rem;
            text-align: center;
            margin-bottom: 6px;
        }
        .login-title {
            text-align: center;
            font-size: 1.4rem;
            font-weight: 700;
            margin-bottom: 4px;
        }
        .login-sub {
            text-align: center;
            color: #888;
            font-size: 0.85rem;
            margin-bottom: 28px;
        }
        .demo-creds {
            background: #f0f4ff;
            border-radius: 8px;
            padding: 12px 16px;
            font-size: 0.78rem;
            color: #555;
            margin-top: 18px;
            border-left: 3px solid #4a90e2;
        }
        </style>
    """, unsafe_allow_html=True)

    col1, col2, col3 = st.columns([1, 2, 1])
    with col2:
        st.markdown('<div class="login-logo">🥐</div>', unsafe_allow_html=True)
        st.markdown('<div class="login-title">BakeryIQ</div>', unsafe_allow_html=True)
        st.markdown('<div class="login-sub">Inventory & Supply Chain Intelligence</div>', unsafe_allow_html=True)

        username = st.text_input("Username", placeholder="Enter username", key="login_user")
        password = st.text_input("Password", type="password", placeholder="Enter password", key="login_pass")

        if st.button("Sign In", use_container_width=True, type="primary"):
            if verify_login(username, password):
                user = USERS[username.lower().strip()]
                st.session_state["authenticated"] = True
                st.session_state["username"]      = username.lower().strip()
                st.session_state["role"]          = user["role"]
                st.session_state["name"]          = user["name"]
                st.session_state["avatar"]        = user["avatar"]
                st.rerun()
            else:
                st.error("Invalid username or password.")

        st.markdown("""
            <div class="demo-creds">
                <strong>Demo credentials</strong><br>
                admin / admin123 &nbsp;·&nbsp; manager / manager123 &nbsp;·&nbsp; viewer / viewer123
            </div>
        """, unsafe_allow_html=True)

    return False

def logout():
    for key in ["authenticated", "username", "role", "name", "avatar"]:
        st.session_state.pop(key, None)
    st.rerun()

def require_auth():
    """Call at top of app. Returns True if user is logged in."""
    return st.session_state.get("authenticated", False)

def get_role() -> str:
    return st.session_state.get("role", "Viewer")

def can_access(page: str) -> bool:
    role = get_role()
    return page in ROLE_PERMISSIONS.get(role, [])

def render_user_badge():
    """Small user info block for the sidebar."""
    role  = st.session_state.get("role", "")
    name  = st.session_state.get("name", "")
    color = ROLE_COLORS.get(role, "#888")
    st.sidebar.markdown(f"""
        <div style="
            background: rgba(0,0,0,0.04);
            border-radius: 10px;
            padding: 12px 14px;
            margin-bottom: 12px;
            display: flex;
            align-items: center;
            gap: 12px;
        ">
            <div style="
                width: 36px; height: 36px;
                background: {color};
                border-radius: 50%;
                display: flex; align-items: center; justify-content: center;
                color: white; font-weight: 700; font-size: 1rem;
                flex-shrink: 0;
            ">{st.session_state.get("avatar","U")}</div>
            <div>
                <div style="font-weight: 600; font-size: 0.9rem;">{name}</div>
                <div style="
                    font-size: 0.72rem;
                    background: {color}22;
                    color: {color};
                    border-radius: 20px;
                    padding: 1px 8px;
                    display: inline-block;
                    font-weight: 600;
                    margin-top: 2px;
                ">{role}</div>
            </div>
        </div>
    """, unsafe_allow_html=True)