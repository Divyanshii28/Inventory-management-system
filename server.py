"""
BakeryIQ – Flask Backend
Replaces Streamlit; serves API + static UI.
"""
from flask import Flask, request, jsonify, send_from_directory, session, send_file
import pandas as pd
import numpy as np
import os, json, io, datetime, hashlib, hmac

# ── core modules (no Streamlit dependency) ─────────────────────────────────────
from data_manager import DataManager
from forecasting  import DemandForecaster
from optimization import SupplyChainOptimizer

app = Flask(__name__, static_folder="static")
app.secret_key = os.urandom(24)

# ── in-memory state (per-process; fine for local/single-user deployment) ───────
_data = None          # loaded DataFrames
_opt_df = None
_forecaster = DemandForecaster()
_optimizer  = SupplyChainOptimizer()
_dm         = DataManager()

# ══════════════════════════════════════════════════════════════════════════════
# AUTH
# ══════════════════════════════════════════════════════════════════════════════

def _hash(pw: str) -> str:
    return hashlib.sha256(pw.encode()).hexdigest()

USERS = {
    "admin":   {"password_hash": _hash("admin123"),   "role": "Admin",   "name": "Admin User",    "avatar": "A"},
    "manager": {"password_hash": _hash("manager123"), "role": "Manager", "name": "Store Manager", "avatar": "M"},
    "viewer":  {"password_hash": _hash("viewer123"),  "role": "Viewer",  "name": "Staff Viewer",  "avatar": "V"},
}
ROLE_PERMISSIONS = {
    "Admin":   ["Executive Dashboard", "AI Forecasting", "Smart Inventory",
                "Expiry Risk (FEFO)", "Model Performance", "AI Assistant", "Export Reports"],
    "Manager": ["Executive Dashboard", "AI Forecasting", "Smart Inventory",
                "Expiry Risk (FEFO)", "AI Assistant", "Export Reports"],
    "Viewer":  ["Executive Dashboard", "AI Assistant"],
}

def _authed():
    return session.get("authenticated", False)

def _can(page):
    return page in ROLE_PERMISSIONS.get(session.get("role", ""), [])

@app.route("/api/login", methods=["POST"])
def api_login():
    body = request.json or {}
    uname = body.get("username", "").lower().strip()
    pw    = body.get("password", "")
    user  = USERS.get(uname)
    if user and hmac.compare_digest(_hash(pw), user["password_hash"]):
        session["authenticated"] = True
        session["username"] = uname
        session["role"]     = user["role"]
        session["name"]     = user["name"]
        session["avatar"]   = user["avatar"]
        return jsonify({"ok": True, "role": user["role"], "name": user["name"],
                        "avatar": user["avatar"],
                        "pages": ROLE_PERMISSIONS[user["role"]]})
    return jsonify({"ok": False, "error": "Invalid credentials"}), 401

@app.route("/api/logout", methods=["POST"])
def api_logout():
    session.clear()
    return jsonify({"ok": True})

@app.route("/api/me")
def api_me():
    if not _authed():
        return jsonify({"authenticated": False}), 401
    return jsonify({
        "authenticated": True,
        "username": session["username"],
        "role":     session["role"],
        "name":     session["name"],
        "avatar":   session["avatar"],
        "pages":    ROLE_PERMISSIONS[session["role"]],
    })

# ══════════════════════════════════════════════════════════════════════════════
# DATA UPLOAD / LOAD
# ══════════════════════════════════════════════════════════════════════════════

@app.route("/api/data/upload", methods=["POST"])
def api_upload():
    if not _authed():
        return jsonify({"error": "Unauthorized"}), 401
    global _data, _opt_df
    files = {}
    for key in ("sales", "inventory", "manufacturing", "suppliers"):
        if key in request.files:
            files[key] = request.files[key]
    _data = _dm.load_data(files if files else None)
    _opt_df = None
    if _data:
        return jsonify({"ok": True})
    return jsonify({"ok": False, "error": "Failed to load data"}), 400

@app.route("/api/data/status")
def api_data_status():
    if not _authed():
        return jsonify({"error": "Unauthorized"}), 401
    return jsonify({"loaded": _data is not None})

# ══════════════════════════════════════════════════════════════════════════════
# EXECUTIVE DASHBOARD
# ══════════════════════════════════════════════════════════════════════════════

@app.route("/api/dashboard")
def api_dashboard():
    if not _authed() or not _can("Executive Dashboard"):
        return jsonify({"error": "Unauthorized"}), 401
    if not _data:
        return jsonify({"error": "No data loaded"}), 400

    sales_df     = _data["sales"]
    inventory_df = _data["inventory"]

    total_rev    = float(sales_df["Total Sale Value (INR)"].sum())
    total_orders = int(len(sales_df))
    avg_order    = total_rev / total_orders if total_orders else 0
    reorder_risk = int((inventory_df["Status"] == "Reorder").sum())
    stock_val    = float((inventory_df["Current Stock Level"] * 20).sum())

    # Revenue trend
    trend = (sales_df.groupby("Date of Sale")["Total Sale Value (INR)"]
                     .sum().reset_index())
    trend["Rolling 7d"] = trend["Total Sale Value (INR)"].rolling(7).mean()
    trend["Date of Sale"] = trend["Date of Sale"].astype(str)

    # Category donut
    if "Category" in inventory_df.columns:
        merged = sales_df.merge(inventory_df[["Product ID","Category"]], on="Product ID", how="left")
        cat_df = merged.groupby("Category")["Total Sale Value (INR)"].sum().reset_index()
    else:
        cat_df = sales_df.groupby("Product Name")["Total Sale Value (INR)"].sum().nlargest(6).reset_index()
        cat_df.columns = ["Category", "Total Sale Value (INR)"]

    # Location bars
    loc_df = (sales_df.groupby("Store Location")
                      .agg(Revenue=("Total Sale Value (INR)","sum"),
                           Qty=("Quantity Sold","sum"))
                      .reset_index())
    loc_df["Store Location"] = loc_df["Store Location"].str.replace("_"," ")

    # Top products
    top_df = (sales_df.groupby("Product Name")["Total Sale Value (INR)"]
                      .sum().nlargest(10).reset_index()
                      .sort_values("Total Sale Value (INR)"))

    # Stock health
    counts = inventory_df["Status"].value_counts()
    stock_health = {
        "Adequate":  int(counts.get("Adequate",  0)),
        "Reorder":   int(counts.get("Reorder",   0)),
        "Overstock": int(counts.get("Overstock", 0)),
    }

    reorder_items = inventory_df[inventory_df["Status"] == "Reorder"]["Product Name"].tolist()

    return jsonify({
        "kpis": {
            "total_revenue":  total_rev,
            "total_orders":   total_orders,
            "avg_order":      avg_order,
            "reorder_risk":   reorder_risk,
            "stock_value":    stock_val,
            "data_through":   str(sales_df["Date of Sale"].max().date()),
        },
        "revenue_trend": {
            "dates":   trend["Date of Sale"].tolist(),
            "daily":   trend["Total Sale Value (INR)"].tolist(),
            "rolling": trend["Rolling 7d"].fillna(0).tolist(),
        },
        "category_donut": {
            "labels": cat_df.iloc[:,0].tolist(),
            "values": cat_df.iloc[:,1].tolist(),
        },
        "location_bars": {
            "locations": loc_df["Store Location"].tolist(),
            "revenue":   loc_df["Revenue"].tolist(),
            "qty":       loc_df["Qty"].tolist(),
        },
        "top_products": {
            "names":   top_df["Product Name"].tolist(),
            "revenue": top_df["Total Sale Value (INR)"].tolist(),
        },
        "stock_health": stock_health,
        "reorder_alert": reorder_items[:5],
    })

# ══════════════════════════════════════════════════════════════════════════════
# AI FORECASTING
# ══════════════════════════════════════════════════════════════════════════════

@app.route("/api/products")
def api_products():
    if not _authed():
        return jsonify({"error": "Unauthorized"}), 401
    if not _data:
        return jsonify({"error": "No data"}), 400
    pl = _dm.get_product_list(_data["inventory"])
    return jsonify(pl.to_dict(orient="records"))

@app.route("/api/forecast", methods=["POST"])
def api_forecast():
    if not _authed() or not _can("AI Forecasting"):
        return jsonify({"error": "Unauthorized"}), 401
    if not _data:
        return jsonify({"error": "No data"}), 400

    body    = request.json or {}
    pid     = body.get("product_id")
    days    = int(body.get("days", 30))
    agg     = _dm.get_aggregated_sales(_data["sales"])
    fut, imp, met = _forecaster.train_predict(agg, pid, days)

    if fut is None:
        return jsonify({"error": "Not enough historical data (need ≥14 days)"}), 400

    hist = agg[agg["Product ID"] == pid]

    return jsonify({
        "metrics": met,
        "history": {
            "dates": hist["ds"].astype(str).tolist(),
            "qty":   hist["y"].tolist(),
        },
        "forecast": {
            "dates":   fut["ds"].astype(str).tolist(),
            "demand":  fut["predicted_demand"].tolist(),
        },
        "feature_importance": imp.tolist() if imp is not None else [],
        "total_predicted": int(fut["predicted_demand"].sum()),
    })

# ══════════════════════════════════════════════════════════════════════════════
# SMART INVENTORY
# ══════════════════════════════════════════════════════════════════════════════

@app.route("/api/inventory")
def api_inventory():
    if not _authed() or not _can("Smart Inventory"):
        return jsonify({"error": "Unauthorized"}), 401
    if not _data:
        return jsonify({"error": "No data"}), 400

    global _opt_df
    inventory_df = _data["inventory"]
    agg          = _dm.get_aggregated_sales(_data["sales"])
    suppliers_df = _data["suppliers"]

    opt_data = []
    for _, row in inventory_df.iterrows():
        pid        = row["Product ID"]
        daily_s    = agg[agg["Product ID"] == pid]["y"]
        lead_time  = row["Lead Time (Days)"]
        safety_ss  = _optimizer.calculate_dynamic_safety_stock(daily_s, lead_time, 0.95)
        avg_daily  = float(daily_s.mean()) if not daily_s.empty else 0
        eoq        = _optimizer.calculate_eoq(avg_daily * 365, 45, 5)
        rop        = (avg_daily * lead_time) + safety_ss
        status = ("REORDER" if row["Current Stock Level"] <= rop
                  else "OVERSTOCK" if row["Current Stock Level"] > rop * 3
                  else "OK")
        opt_data.append({
            "Product":         row["Product Name"],
            "Category":        row.get("Category", "-"),
            "Current Stock":   int(row["Current Stock Level"]),
            "Avg Daily Sales": round(avg_daily, 1),
            "Volatility (σ)":  round(float(daily_s.std()), 2) if not daily_s.empty else 0,
            "Safety Stock":    safety_ss,
            "Reorder Point":   int(rop),
            "EOQ":             int(eoq),
            "Status":          status,
        })

    _opt_df = pd.DataFrame(opt_data)

    # ABC analysis
    abc = inventory_df.sort_values("Current Stock Level", ascending=False).copy()
    abc["Cumulative %"] = (abc["Current Stock Level"].cumsum()
                           / abc["Current Stock Level"].sum() * 100)

    # Supplier matrix
    sup = suppliers_df[["Supplier Name","Product Supplied",
                         "Procurement Cost (INR)","Minimum Order Quantity"]].copy()

    counts = _opt_df["Status"].value_counts()
    return jsonify({
        "replenishment": opt_data,
        "summary": {
            "reorder":   int(counts.get("REORDER",   0)),
            "overstock": int(counts.get("OVERSTOCK", 0)),
            "ok":        int(counts.get("OK",        0)),
        },
        "abc": {
            "products":    abc["Product Name"].tolist(),
            "stock":       abc["Current Stock Level"].tolist(),
            "cumulative":  abc["Cumulative %"].tolist(),
        },
        "supplier_matrix": sup.to_dict(orient="records"),
    })

# ══════════════════════════════════════════════════════════════════════════════
# EXPIRY RISK (FEFO)
# ══════════════════════════════════════════════════════════════════════════════

@app.route("/api/fefo", methods=["POST"])
def api_fefo():
    if not _authed() or not _can("Expiry Risk (FEFO)"):
        return jsonify({"error": "Unauthorized"}), 401
    if not _data:
        return jsonify({"error": "No data"}), 400

    body    = request.json or {}
    pid     = body.get("product_id")
    days    = int(body.get("days", 30))
    agg     = _dm.get_aggregated_sales(_data["sales"])
    fut, _, _ = _forecaster.train_predict(agg, pid, days)

    if fut is None:
        return jsonify({"error": "Not enough historical data"}), 400

    prod_batches = _data["manufacturing"][_data["manufacturing"]["Product ID"] == pid]
    total_waste, breakdown = _optimizer.simulate_fefo_expiry(prod_batches, fut)

    bd = [{"Date": str(r["Date"])[:10], "Wastage": int(r["Wastage"])}
          for r in breakdown]

    return jsonify({
        "predicted_demand":  int(fut["predicted_demand"].sum()),
        "total_waste":       int(total_waste),
        "waste_pct":         round(total_waste / max(fut["predicted_demand"].sum(), 1) * 100, 1),
        "breakdown":         bd,
    })

# ══════════════════════════════════════════════════════════════════════════════
# MODEL PERFORMANCE
# ══════════════════════════════════════════════════════════════════════════════

@app.route("/api/model_performance", methods=["POST"])
def api_model_perf():
    if not _authed() or not _can("Model Performance"):
        return jsonify({"error": "Unauthorized"}), 401
    if not _data:
        return jsonify({"error": "No data"}), 400

    body     = request.json or {}
    n        = int(body.get("n", 5))
    sales_df = _data["sales"]
    pl       = _dm.get_product_list(_data["inventory"])
    agg      = _dm.get_aggregated_sales(sales_df)

    top_ids = (sales_df.groupby("Product ID")["Quantity Sold"]
                       .sum().nlargest(n).index.tolist())
    results = []
    for pid in top_ids:
        pname = pl[pl["Product ID"] == pid]["Product Name"].values[0]
        _, _, met = _forecaster.train_predict(agg, pid, 30)
        if met:
            mae = met["MAE"]
            grade = ("🟢 Good" if mae < 10 else "🟡 Review" if mae < 20 else "🔴 Poor")
            results.append({"Product": pname, "MAE": met["MAE"],
                            "RMSE": met["RMSE"], "Grade": grade})

    return jsonify({"results": results})

# ══════════════════════════════════════════════════════════════════════════════
# AI CHATBOT
# ══════════════════════════════════════════════════════════════════════════════

_chat_history = []
_chat_context_cache: str | None = None

def _build_context(data):
    import datetime as dt
    ctx = {}
    if data.get("sales") is not None:
        s     = data["sales"]
        top5  = s.groupby("Product Name")["Quantity Sold"].sum().nlargest(5).to_dict()
        byloc = s.groupby("Store Location")["Total Sale Value (INR)"].sum().to_dict()
        ctx["sales_summary"] = {
            "total_orders":        int(len(s)),
            "total_revenue_INR":   round(float(s["Total Sale Value (INR)"].sum()), 2),
            "date_range":          f"{s['Date of Sale'].min()} → {s['Date of Sale'].max()}",
            "top_5_products_qty":  top5,
            "revenue_by_location": {k: round(v,2) for k,v in byloc.items()},
        }
    if data.get("inventory") is not None:
        inv = data["inventory"]
        ctx["inventory_summary"] = {
            "total_products": int(len(inv)),
            "reorder_items":  inv[inv["Status"]=="Reorder"]["Product Name"].tolist(),
            "adequate_items": int((inv["Status"]=="Adequate").sum()),
            "stock_table":    inv[["Product Name","Current Stock Level",
                                   "Reorder Level","Status"]].to_dict(orient="records"),
        }
    if data.get("suppliers") is not None:
        sup = data["suppliers"]
        ctx["suppliers_summary"] = {
            "unique_suppliers": int(sup["Supplier Name"].nunique()),
            "avg_cost_INR":     round(float(sup["Procurement Cost (INR)"].mean()), 2),
            "supplier_table":   sup.to_dict(orient="records"),
        }
    if data.get("manufacturing") is not None:
        mfg   = data["manufacturing"].copy()
        today = dt.date.today()
        mfg["Expiration Date"] = pd.to_datetime(mfg["Expiration Date"], errors="coerce")
        exp   = mfg[(mfg["Expiration Date"].dt.date <= today + dt.timedelta(days=7)) &
                    (mfg["Expiration Date"].dt.date >= today)]
        ctx["manufacturing_summary"] = {
            "total_batches":               int(len(mfg)),
            "batches_expiring_in_7_days":  exp[["Product Name","Expiration Date",
                                                 "Quantity Produced"]].to_dict(orient="records"),
        }
    return json.dumps(ctx, indent=2, default=str)

SYSTEM_PROMPT = """You are BakeryIQ Assistant, an expert AI for an Indian bakery chain.
LIVE DATA:
{context}
Rules: quote exact numbers, flag critical issues, keep answers concise, use ₹/INR."""

@app.route("/api/chat", methods=["POST"])
def api_chat():
    if not _authed() or not _can("AI Assistant"):
        return jsonify({"error": "Unauthorized"}), 401
    if not _data:
        return jsonify({"error": "No data"}), 400

    global _chat_history, _chat_context_cache

    body    = request.json or {}
    message = body.get("message", "").strip()
    api_key = body.get("api_key", "").strip()

    if not message:
        return jsonify({"error": "Empty message"}), 400
    if not api_key:
        return jsonify({"error": "No API key provided"}), 400

    try:
        import anthropic
    except ImportError:
        return jsonify({"error": "Anthropic SDK not installed"}), 500

    if _chat_context_cache is None:
        _chat_context_cache = _build_context(_data)

    system = SYSTEM_PROMPT.format(context=_chat_context_cache)
    _chat_history.append({"role": "user", "content": message})

    try:
        client   = anthropic.Anthropic(api_key=api_key)
        history  = _chat_history[-10:]
        response = client.messages.create(
            model="claude-sonnet-4-20250514",
            max_tokens=1000,
            system=system,
            messages=history,
        )
        reply = response.content[0].text
        _chat_history.append({"role": "assistant", "content": reply})
        return jsonify({"reply": reply})
    except Exception as e:
        _chat_history.pop()  # rollback
        return jsonify({"error": str(e)}), 500

@app.route("/api/chat/clear", methods=["POST"])
def api_chat_clear():
    global _chat_history, _chat_context_cache
    _chat_history       = []
    _chat_context_cache = None
    return jsonify({"ok": True})

# ══════════════════════════════════════════════════════════════════════════════
# EXPORT
# ══════════════════════════════════════════════════════════════════════════════

@app.route("/api/export/pdf")
def api_export_pdf():
    if not _authed() or not _can("Export Reports"):
        return jsonify({"error": "Unauthorized"}), 401
    if not _data:
        return jsonify({"error": "No data"}), 400
    from export import generate_pdf_report
    pdf_bytes = generate_pdf_report(_data, _opt_df)
    fname = f"BakeryIQ_{datetime.datetime.now().strftime('%Y%m%d_%H%M')}.pdf"
    return send_file(io.BytesIO(pdf_bytes), mimetype="application/pdf",
                     as_attachment=True, download_name=fname)

@app.route("/api/export/excel")
def api_export_excel():
    if not _authed() or not _can("Export Reports"):
        return jsonify({"error": "Unauthorized"}), 401
    if not _data:
        return jsonify({"error": "No data"}), 400
    from export import generate_excel_report
    xlsx_bytes = generate_excel_report(_data, _opt_df)
    fname = f"BakeryIQ_{datetime.datetime.now().strftime('%Y%m%d_%H%M')}.xlsx"
    return send_file(io.BytesIO(xlsx_bytes),
                     mimetype="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                     as_attachment=True, download_name=fname)

# ══════════════════════════════════════════════════════════════════════════════
# STATIC FILES
# ══════════════════════════════════════════════════════════════════════════════

@app.route("/")
def index():
    return send_from_directory("static", "index.html")

@app.route("/<path:path>")
def static_files(path):
    return send_from_directory("static", path)

# ══════════════════════════════════════════════════════════════════════════════
if __name__ == "__main__":
    # Auto-load local CSVs on startup
    _data = _dm.load_data(None)
    if _data:
        print("[BakeryIQ] Local CSV data loaded successfully.")
    else:
        print("[BakeryIQ] No local CSV files found — upload via the sidebar.")
    app.run(debug=True, host="0.0.0.0", port=5000, use_reloader=False)
