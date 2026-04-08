import streamlit as st
import os
import json

# Try importing Anthropic; guide user if missing
try:
    import anthropic
    ANTHROPIC_AVAILABLE = True
except ImportError:
    ANTHROPIC_AVAILABLE = False


def _build_context(data: dict) -> str:
    """
    Converts live DataFrames into a compact JSON context string
    that Claude uses to answer inventory questions accurately.
    """
    import pandas as pd

    ctx = {}

    # ── Sales summary ──────────────────────────────────────────────────────
    if data.get("sales") is not None:
        s = data["sales"]
        top5 = (s.groupby("Product Name")["Quantity Sold"].sum()
                  .nlargest(5).to_dict())
        by_loc = (s.groupby("Store Location")["Total Sale Value (INR)"].sum()
                   .to_dict())
        ctx["sales_summary"] = {
            "total_orders":       int(len(s)),
            "total_revenue_INR":  round(float(s["Total Sale Value (INR)"].sum()), 2),
            "date_range":         f"{s['Date of Sale'].min()} → {s['Date of Sale'].max()}",
            "top_5_products_qty": top5,
            "revenue_by_location": {k: round(v, 2) for k, v in by_loc.items()},
        }

    # ── Inventory summary ──────────────────────────────────────────────────
    if data.get("inventory") is not None:
        inv = data["inventory"]
        ctx["inventory_summary"] = {
            "total_products": int(len(inv)),
            "reorder_items":  inv[inv["Status"] == "Reorder"]["Product Name"].tolist(),
            "adequate_items": int((inv["Status"] == "Adequate").sum()),
            "categories":     inv["Category"].value_counts().to_dict(),
            "stock_table":    inv[["Product Name", "Current Stock Level",
                                   "Reorder Level", "Status"]].to_dict(orient="records"),
        }

    # ── Supplier summary ───────────────────────────────────────────────────
    if data.get("suppliers") is not None:
        sup = data["suppliers"]
        ctx["suppliers_summary"] = {
            "unique_suppliers": int(sup["Supplier Name"].nunique()),
            "avg_cost_INR":     round(float(sup["Procurement Cost (INR)"].mean()), 2),
            "min_cost_INR":     round(float(sup["Procurement Cost (INR)"].min()), 2),
            "max_cost_INR":     round(float(sup["Procurement Cost (INR)"].max()), 2),
            "supplier_table":   sup.to_dict(orient="records"),
        }

    # ── Manufacturing summary ──────────────────────────────────────────────
    if data.get("manufacturing") is not None:
        mfg = data["manufacturing"]
        import datetime
        today = datetime.date.today()
        mfg["Expiration Date"] = pd.to_datetime(mfg["Expiration Date"], errors="coerce")
        expiring_soon = mfg[
            (mfg["Expiration Date"].dt.date <= today + datetime.timedelta(days=7)) &
            (mfg["Expiration Date"].dt.date >= today)
        ]
        ctx["manufacturing_summary"] = {
            "total_batches":      int(len(mfg)),
            "batches_expiring_in_7_days": expiring_soon[["Product Name",
                "Expiration Date", "Quantity Produced"]].to_dict(orient="records"),
        }

    return json.dumps(ctx, indent=2, default=str)


SYSTEM_PROMPT_TEMPLATE = """You are BakeryIQ Assistant, an expert AI analyst for a multi-location Indian bakery chain.
You have real-time access to the bakery's live inventory, sales, supplier, and manufacturing data shown below.

LIVE DATA CONTEXT:
{context}

Your role:
- Answer questions about inventory levels, reorder urgency, sales trends, and supplier costs
- Be specific — quote exact numbers from the context (product names, stock levels, revenue figures in INR)
- Flag critical issues proactively (low stock, expiring batches, high-cost suppliers)
- Keep answers concise but actionable — bullet points for lists, plain sentences for explanations
- If asked something outside the data, say so clearly rather than guessing
- Always refer to currency as INR or ₹

You are speaking to bakery staff. Be helpful, clear, and professional.
"""


def render_chatbot(data: dict):
    """
    Renders the full chatbot UI within the Streamlit app.
    Call this inside your AI Assistant page.
    """
    st.markdown("### 🤖 BakeryIQ Assistant")
    st.caption("Ask anything about your inventory, sales, suppliers, or expiry risk.")

    # ── API Key handling ───────────────────────────────────────────────────
    if not ANTHROPIC_AVAILABLE:
        st.error("Anthropic SDK not installed. Run: `pip install anthropic`")
        return

    api_key = os.environ.get("ANTHROPIC_API_KEY", "")
    if not api_key:
        with st.expander("⚙️ Set your Anthropic API key", expanded=True):
            api_key = st.text_input(
                "Anthropic API Key",
                type="password",
                placeholder="sk-ant-...",
                help="Get your key at console.anthropic.com",
                key="chatbot_api_key_input"
            )
            if api_key:
                st.session_state["chatbot_api_key"] = api_key
                st.success("Key saved for this session.")
        api_key = st.session_state.get("chatbot_api_key", "")

    if not api_key:
        st.info("Enter your Anthropic API key above to activate the assistant.")
        return

    # ── Session history ────────────────────────────────────────────────────
    if "chat_history" not in st.session_state:
        st.session_state["chat_history"] = []

    # Quick-prompt chips
    st.markdown("**Quick questions:**")
    chips = [
        "Which products need reordering now?",
        "What are the top 5 products by revenue?",
        "Which batches are expiring soon?",
        "Who is the cheapest supplier?",
        "Compare revenue across store locations",
    ]
    cols = st.columns(len(chips))
    for i, chip in enumerate(chips):
        if cols[i].button(chip, key=f"chip_{i}", use_container_width=True):
            st.session_state["chat_history"].append({"role": "user", "content": chip})
            _get_response(api_key, chip, data)
            st.rerun()

    st.markdown("---")

    # Chat history display
    for msg in st.session_state["chat_history"]:
        with st.chat_message(msg["role"]):
            st.markdown(msg["content"])

    # User input
    user_input = st.chat_input("Ask about inventory, sales, suppliers...")
    if user_input:
        st.session_state["chat_history"].append({"role": "user", "content": user_input})
        with st.chat_message("user"):
            st.markdown(user_input)
        _get_response(api_key, user_input, data)
        st.rerun()

    # Clear button
    if st.session_state["chat_history"]:
        if st.button("🗑️ Clear chat", key="clear_chat"):
            st.session_state["chat_history"] = []
            st.rerun()


def _get_response(api_key: str, user_message: str, data: dict):
    """Calls Claude and appends the response to session history."""
    try:
        client = anthropic.Anthropic(api_key=api_key)

        # Build context only once per session (cache in session state)
        if "chat_context" not in st.session_state or st.session_state.get("chat_context_stale"):
            st.session_state["chat_context"] = _build_context(data)
            st.session_state["chat_context_stale"] = False

        system_prompt = SYSTEM_PROMPT_TEMPLATE.format(
            context=st.session_state["chat_context"]
        )

        # Build messages list (last 10 turns to stay within context)
        history = st.session_state["chat_history"][-10:]
        messages = [{"role": m["role"], "content": m["content"]} for m in history]

        with st.chat_message("assistant"):
            with st.spinner("Thinking..."):
                response = client.messages.create(
                    model="claude-sonnet-4-20250514",
                    max_tokens=1000,
                    system=system_prompt,
                    messages=messages,
                )
                reply = response.content[0].text
                st.markdown(reply)

        st.session_state["chat_history"].append({"role": "assistant", "content": reply})

    except anthropic.AuthenticationError:
        st.error("Invalid API key. Please check and re-enter your Anthropic API key.")
    except anthropic.RateLimitError:
        st.warning("Rate limit reached. Please wait a moment and try again.")
    except Exception as e:
        st.error(f"Error contacting AI: {e}")