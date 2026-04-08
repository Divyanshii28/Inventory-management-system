import streamlit as st
import pandas as pd
import datetime

# ── Custom modules ─────────────────────────────────────────────────────────────
from auth        import login, logout, require_auth, get_role, can_access, render_user_badge
from data_manager import DataManager
from forecasting  import DemandForecaster
from optimization import SupplyChainOptimizer
import ui_components as ui
from chatbot import render_chatbot
from export  import render_export_page

# ══════════════════════════════════════════════════════════════════════════════
# CONFIG
# ══════════════════════════════════════════════════════════════════════════════
st.set_page_config(
    page_title="BakeryIQ",
    page_icon="🥐",
    layout="wide",
    initial_sidebar_state="expanded"
)
ui.apply_custom_css()

# ══════════════════════════════════════════════════════════════════════════════
# AUTHENTICATION GATE
# ══════════════════════════════════════════════════════════════════════════════
if not require_auth():
    login()
    st.stop()

# ══════════════════════════════════════════════════════════════════════════════
# SIDEBAR
# ══════════════════════════════════════════════════════════════════════════════
with st.sidebar:
    st.markdown("## 🥐 BakeryIQ")
    st.markdown("---")
    render_user_badge()

    # Build navigation based on role
    all_pages = [
        ("📊 Executive Dashboard",   "Executive Dashboard"),
        ("🤖 AI Forecasting",        "AI Forecasting"),
        ("📦 Smart Inventory",       "Smart Inventory"),
        ("🗓️ Expiry Risk (FEFO)",    "Expiry Risk (FEFO)"),
        ("📑 Model Performance",     "Model Performance"),
        ("💬 AI Assistant",          "AI Assistant"),
        ("📤 Export Reports",        "Export Reports"),
    ]
    accessible = [(label, key) for label, key in all_pages if can_access(key)]

    selected_label = st.radio(
        "Navigation",
        [label for label, _ in accessible],
        label_visibility="collapsed"
    )
    page = dict(accessible)[selected_label]

    st.markdown("---")
    st.subheader("📂 Data")
    st.info("Upload CSVs or place them in the project folder.")

    uploaded_files = {
        "sales":         st.file_uploader("Sales data",     type="csv", key="up_sales"),
        "inventory":     st.file_uploader("Inventory data", type="csv", key="up_inv"),
        "manufacturing": st.file_uploader("Manufacturing",  type="csv", key="up_mfg"),
        "suppliers":     st.file_uploader("Suppliers",      type="csv", key="up_sup"),
    }

    st.markdown("---")
    if st.button("🚪 Sign Out", use_container_width=True):
        logout()

# ══════════════════════════════════════════════════════════════════════════════
# DATA LOAD
# ══════════════════════════════════════════════════════════════════════════════
dm         = DataManager()
forecaster = DemandForecaster()
optimizer  = SupplyChainOptimizer()

data = dm.load_data(uploaded_files)

if not data:
    st.info("👋 Welcome! Please upload your CSV files in the sidebar to begin.")
    st.stop()

sales_df         = data["sales"]
inventory_df     = data["inventory"]
manufacturing_df = data["manufacturing"]
suppliers_df     = data["suppliers"]
products_list    = dm.get_product_list(inventory_df)
aggregated_sales = dm.get_aggregated_sales(sales_df)

# Cache the replenishment plan in session state so Export can use it
if "opt_df" not in st.session_state:
    st.session_state["opt_df"] = None


# ══════════════════════════════════════════════════════════════════════════════
# PAGE: EXECUTIVE DASHBOARD
# ══════════════════════════════════════════════════════════════════════════════
if page == "Executive Dashboard":
    st.title("📊 Executive Dashboard")
    st.caption(f"Live snapshot  ·  Data through {sales_df['Date of Sale'].max().date()}")

    # ── KPI Row ────────────────────────────────────────────────────────────
    total_rev    = sales_df["Total Sale Value (INR)"].sum()
    total_orders = len(sales_df)
    avg_order    = total_rev / total_orders
    reorder_risk = int((inventory_df["Status"] == "Reorder").sum())
    stock_val    = (inventory_df["Current Stock Level"] * 20).sum()

    c1, c2, c3, c4, c5 = st.columns(5)
    with c1: ui.metric_card("Total Revenue",    f"₹{total_rev/1e6:.2f}M", "All-time sales",       "#4CAF50", "💰")
    with c2: ui.metric_card("Total Orders",     f"{total_orders:,}",       "Transactions",          "#3498db", "🧾")
    with c3: ui.metric_card("Avg Order Value",  f"₹{avg_order:.0f}",       "Per transaction",       "#9b59b6", "📈")
    with c4: ui.metric_card("Stockout Risks",   str(reorder_risk),          "Items needing reorder", "#e74c3c", "⚠️")
    with c5: ui.metric_card("Inventory Value",  f"₹{stock_val:,.0f}",      "Est. capital tied up",  "#f39c12", "📦")

    st.markdown("")

    # ── Revenue trend ──────────────────────────────────────────────────────
    st.plotly_chart(ui.plot_revenue_trend(sales_df), use_container_width=True)

    # ── Row 2: Donut + Location ────────────────────────────────────────────
    col_l, col_r = st.columns(2)
    with col_l:
        fig_cat = ui.plot_category_donut(sales_df, inventory_df)
        st.plotly_chart(fig_cat, use_container_width=True)
    with col_r:
        fig_loc = ui.plot_location_bars(sales_df)
        st.plotly_chart(fig_loc, use_container_width=True)

    # ── Row 3: Top products + Stock health ────────────────────────────────
    col_l, col_r = st.columns([2, 1])
    with col_l:
        st.plotly_chart(ui.plot_top_products(sales_df), use_container_width=True)
    with col_r:
        st.plotly_chart(ui.plot_stock_gauge(inventory_df), use_container_width=True)

    # ── Reorder alert ──────────────────────────────────────────────────────
    reorder_items = inventory_df[inventory_df["Status"] == "Reorder"]["Product Name"].tolist()
    if reorder_items:
        st.error(f"⚠️ **{len(reorder_items)} products need reordering:** " +
                 ", ".join(reorder_items[:5]) + ("..." if len(reorder_items) > 5 else ""))


# ══════════════════════════════════════════════════════════════════════════════
# PAGE: AI FORECASTING
# ══════════════════════════════════════════════════════════════════════════════
elif page == "AI Forecasting":
    st.title("🤖 AI Demand Forecasting")
    st.info("Random Forest Regression trained per-product on daily historical sales.")

    col_ctrl, col_chart = st.columns([1, 3])

    with col_ctrl:
        selected_name = st.selectbox("Product", products_list["Product Name"])
        days_forecast = st.slider("Forecast horizon (days)", 7, 60, 30)
        selected_pid  = products_list[
            products_list["Product Name"] == selected_name]["Product ID"].values[0]

        st.markdown("---")
        run = st.button("▶ Run Forecast", type="primary", use_container_width=True)

        if "forecast_results" in st.session_state:
            fut, imp, met = st.session_state["forecast_results"]
            if fut is not None and met:
                st.markdown("#### Model metrics")
                st.metric("MAE",  met["MAE"],  help="Mean Absolute Error (lower = better)")
                st.metric("RMSE", met["RMSE"], help="Root Mean Squared Error")
                total_pred = int(fut["predicted_demand"].sum())
                st.metric("Predicted total", f"{total_pred} units",
                          help=f"Over next {days_forecast} days")

    with col_chart:
        if run:
            with st.spinner(f"Training model for {selected_name}..."):
                fut, imp, met = forecaster.train_predict(
                    aggregated_sales, selected_pid, days_forecast)
                st.session_state["forecast_results"] = (fut, imp, met)

        if "forecast_results" in st.session_state:
            fut, imp, met = st.session_state["forecast_results"]
            if fut is not None:
                hist = aggregated_sales[aggregated_sales["Product ID"] == selected_pid]
                st.plotly_chart(
                    ui.plot_forecast_vs_history(hist, fut, selected_name),
                    use_container_width=True
                )
                st.plotly_chart(
                    ui.plot_feature_importance(
                        imp, ["Day of week", "Is weekend", "Month",
                              "Day of year", "Lag 7d", "Rolling mean 7d"]
                    ),
                    use_container_width=True
                )
            else:
                st.error("Not enough historical data to train the model for this product. "
                         "Need at least 14 days of sales history.")
        else:
            st.info("Select a product and click **Run Forecast** to generate predictions.")


# ══════════════════════════════════════════════════════════════════════════════
# PAGE: SMART INVENTORY
# ══════════════════════════════════════════════════════════════════════════════
elif page == "Smart Inventory":
    st.title("📦 Smart Inventory Optimisation")

    tab1, tab2, tab3 = st.tabs(["📋 Replenishment Plan", "📊 ABC Analysis", "🚚 Supplier Matrix"])

    # ── Tab 1: Replenishment Plan ──────────────────────────────────────────
    with tab1:
        st.caption("Safety Stock formula: $Z \\times \\sigma \\times \\sqrt{L}$ at 95% service level")

        opt_data = []
        for _, row in inventory_df.iterrows():
            pid = row["Product ID"]
            daily_sales = aggregated_sales[aggregated_sales["Product ID"] == pid]["y"]

            lead_time  = row["Lead Time (Days)"]
            safety_ss  = optimizer.calculate_dynamic_safety_stock(daily_sales, lead_time, 0.95)
            avg_daily  = daily_sales.mean() if not daily_sales.empty else 0
            eoq        = optimizer.calculate_eoq(avg_daily * 365, 45, 5)
            rop        = (avg_daily * lead_time) + safety_ss

            if row["Current Stock Level"] <= rop:
                status = "REORDER"
            elif row["Current Stock Level"] > rop * 3:
                status = "OVERSTOCK"
            else:
                status = "OK"

            opt_data.append({
                "Product":           row["Product Name"],
                "Category":          row.get("Category", "-"),
                "Current Stock":     row["Current Stock Level"],
                "Avg Daily Sales":   round(avg_daily, 1),
                "Volatility (σ)":    round(daily_sales.std(), 2) if not daily_sales.empty else 0,
                "Safety Stock":      safety_ss,
                "Reorder Point":     int(rop),
                "EOQ":               int(eoq),
                "Status":            status,
            })

        opt_df = pd.DataFrame(opt_data)
        # Store for Export page
        st.session_state["opt_df"] = opt_df

        def _color_status(val):
            if val == "REORDER":   return "background-color:#ffe0e0; color:#c0392b; font-weight:600"
            if val == "OVERSTOCK": return "background-color:#fff3cd; color:#e67e22; font-weight:600"
            return "background-color:#e8f5e9; color:#27ae60; font-weight:600"

        st.dataframe(
            opt_df.style.applymap(_color_status, subset=["Status"]),
            use_container_width=True, height=520
        )

        # Summary metrics
        c1, c2, c3 = st.columns(3)
        c1.metric("Items to Reorder",   int((opt_df["Status"] == "REORDER").sum()))
        c2.metric("Overstocked Items",  int((opt_df["Status"] == "OVERSTOCK").sum()))
        c3.metric("Healthy Items",      int((opt_df["Status"] == "OK").sum()))

    # ── Tab 2: ABC Analysis ────────────────────────────────────────────────
    with tab2:
        st.markdown("**ABC Analysis:** Top 20% of products typically drive 80% of value.")
        st.plotly_chart(ui.plot_abc_analysis(inventory_df), use_container_width=True)

    # ── Tab 3: Supplier Matrix ─────────────────────────────────────────────
    with tab3:
        st.markdown("**Supplier Matrix:** Bottom-left = low cost + flexible. Ideal sourcing zone.")
        st.plotly_chart(ui.plot_supplier_matrix(suppliers_df), use_container_width=True)


# ══════════════════════════════════════════════════════════════════════════════
# PAGE: EXPIRY RISK (FEFO)
# ══════════════════════════════════════════════════════════════════════════════
elif page == "Expiry Risk (FEFO)":
    st.title("🗓️ Batch Expiry Simulation (FEFO)")
    st.info("First-Expired-First-Out simulation: predicts which batches will expire before being sold.")

    col_l, col_r = st.columns([1, 2])

    with col_l:
        selected_prod = st.selectbox("Analyse product", products_list["Product Name"])
        pid = products_list[products_list["Product Name"] == selected_prod]["Product ID"].values[0]
        sim_days = st.slider("Simulation window (days)", 7, 60, 30)
        run_sim  = st.button("▶ Simulate", type="primary", use_container_width=True)

    with col_r:
        if run_sim:
            with st.spinner("Running FEFO simulation..."):
                fut, _, _ = forecaster.train_predict(aggregated_sales, pid, sim_days)

            if fut is not None:
                prod_batches = manufacturing_df[manufacturing_df["Product ID"] == pid]
                total_waste, breakdown = optimizer.simulate_fefo_expiry(prod_batches, fut)

                c1, c2, c3 = st.columns(3)
                c1.metric("Predicted Demand", f"{int(fut['predicted_demand'].sum())} units")
                c2.metric("Projected Wastage", f"{total_waste} units",
                          delta=f"-{total_waste}" if total_waste else None,
                          delta_color="inverse")
                waste_pct = (total_waste / max(fut["predicted_demand"].sum(), 1)) * 100
                c3.metric("Waste Rate", f"{waste_pct:.1f}%")

                if total_waste > 0:
                    st.error(f"⚠️ {total_waste} units are projected to expire before sale.")
                    bd_df = pd.DataFrame(breakdown)
                    st.bar_chart(bd_df.set_index("Date")["Wastage"])
                    st.dataframe(bd_df, use_container_width=True)
                else:
                    st.success("✅ No wastage predicted — all batches will be consumed in time.")
            else:
                st.error("Not enough historical data for this product to run the simulation.")
        else:
            st.info("Select a product and click **Simulate** to run the FEFO analysis.")


# ══════════════════════════════════════════════════════════════════════════════
# PAGE: MODEL PERFORMANCE
# ══════════════════════════════════════════════════════════════════════════════
elif page == "Model Performance":
    st.title("📑 AI Model Validation")
    st.markdown("Validates the Random Forest model against held-out test data for the top products.")

    n_products = st.slider("Validate top N products", 3, 10, 5)

    if st.button("▶ Run Validation", type="primary"):
        results   = []
        progress  = st.progress(0)
        top_n_ids = (sales_df.groupby("Product ID")["Quantity Sold"]
                             .sum().nlargest(n_products).index.tolist())

        for i, pid in enumerate(top_n_ids):
            pname = products_list[products_list["Product ID"] == pid]["Product Name"].values[0]
            _, _, metrics = forecaster.train_predict(aggregated_sales, pid, 30)
            if metrics:
                grade = "🟢 Good" if metrics["MAE"] < 10 else ("🟡 Review" if metrics["MAE"] < 20 else "🔴 Poor")
                results.append({
                    "Product": pname,
                    "MAE":     metrics["MAE"],
                    "RMSE":    metrics["RMSE"],
                    "Grade":   grade,
                })
            progress.progress((i + 1) / n_products)

        res_df = pd.DataFrame(results)
        st.dataframe(res_df, use_container_width=True)

        avg_mae = res_df["MAE"].mean()
        st.metric("Average MAE across products", round(avg_mae, 2),
                  help="Mean Absolute Error — lower is better")
        st.success("Validation complete.")

        import plotly.express as px
        fig = px.bar(res_df, x="Product", y=["MAE", "RMSE"],
                     barmode="group", title="MAE vs RMSE by Product",
                     color_discrete_sequence=["#4CAF50", "#e74c3c"])
        fig.update_layout(template="plotly_white", height=350)
        st.plotly_chart(fig, use_container_width=True)


# ══════════════════════════════════════════════════════════════════════════════
# PAGE: AI ASSISTANT (CHATBOT)
# ══════════════════════════════════════════════════════════════════════════════
elif page == "AI Assistant":
    render_chatbot(data)


# ══════════════════════════════════════════════════════════════════════════════
# PAGE: EXPORT REPORTS
# ══════════════════════════════════════════════════════════════════════════════
elif page == "Export Reports":
    opt_df = st.session_state.get("opt_df", None)
    render_export_page(data, opt_df)