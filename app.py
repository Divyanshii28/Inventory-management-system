import streamlit as st
import pandas as pd
import datetime

# Import Custom Modules
from data_manager import DataManager
from forecasting import DemandForecaster
from optimization import SupplyChainOptimizer
import ui_components as ui

# --- Configuration ---
st.set_page_config(page_title="NeuroSupply | Advanced SCM", layout="wide", page_icon="🧠")
ui.apply_custom_css()

# --- Initialize Modules ---
dm = DataManager()
forecaster = DemandForecaster()
optimizer = SupplyChainOptimizer()

# --- Sidebar ---
st.sidebar.title("NeuroSupply v2.0")
page = st.sidebar.radio("Navigation", 
    ["Executive Dashboard", "AI Forecasting", "Smart Inventory", "Expiry Risk (FEFO)", "Model Performance"])

st.sidebar.markdown("---")
st.sidebar.subheader("📂 Data Setup")
st.sidebar.info("Upload your CSVs here or place them in the project folder.")

# --- File Uploader in Sidebar ---
uploaded_files = {
    "sales": st.sidebar.file_uploader("Upload Sales Data", type="csv"),
    "inventory": st.sidebar.file_uploader("Upload Inventory Data", type="csv"),
    "manufacturing": st.sidebar.file_uploader("Upload Mfg Data", type="csv"),
    "suppliers": st.sidebar.file_uploader("Upload Suppliers Data", type="csv")
}

# --- Load Data ---
data = dm.load_data(uploaded_files)

if data:
    sales_df = data['sales']
    inventory_df = data['inventory']
    manufacturing_df = data['manufacturing']
    suppliers_df = data['suppliers']
    
    products_list = dm.get_product_list(inventory_df)
    aggregated_sales = dm.get_aggregated_sales(sales_df)

    # ==========================
    # DASHBOARD
    # ==========================
    if page == "Executive Dashboard":
        st.title("📊 Supply Chain Command Center")
        
        # Global KPIs
        total_rev = sales_df['Total Sale Value (INR)'].sum()
        stock_val = (inventory_df['Current Stock Level'] * 20).sum() 
        stockout_risk = inventory_df[inventory_df['Status'] == 'Reorder'].shape[0]
        
        c1, c2, c3, c4 = st.columns(4)
        with c1: ui.metric_card("Total Revenue", f"₹{total_rev:,.0f}", "All-time Sales")
        with c2: ui.metric_card("Inventory Value", f"₹{stock_val:,.0f}", "Est. Capital Tied Up", "#f39c12")
        with c3: ui.metric_card("Stockout Risks", f"{stockout_risk}", "Items needing attention", "#e74c3c")
        with c4: ui.metric_card("Active SKUs", f"{len(products_list)}", "Total Products", "#3498db")

        st.markdown("---")
        
        col_left, col_right = st.columns(2)
        with col_left:
            st.subheader("📈 Category Performance")
            if 'Category' in sales_df.columns:
                cat_sales = sales_df.groupby('Category')['Quantity Sold'].sum()
            else:
                cat_sales = sales_df.groupby('Product Name')['Quantity Sold'].sum().nlargest(5)
            st.bar_chart(cat_sales)
            
        with col_right:
            st.subheader("📉 Stock Level Distribution")
            stock_levels = inventory_df.set_index('Product Name')['Current Stock Level'].nlargest(10)
            st.bar_chart(stock_levels)

    # ==========================
    # FORECASTING
    # ==========================
    elif page == "AI Forecasting":
        st.title("🔮 Demand Forecasting Engine")
        st.info("Utilizes **Random Forest Regression** to detect non-linear seasonality patterns.")

        c1, c2 = st.columns([1, 3])
        with c1:
            selected_product_name = st.selectbox("Select Product", products_list['Product Name'])
            days_forecast = st.slider("Horizon (Days)", 7, 60, 30)
            
            selected_pid = products_list[products_list['Product Name'] == selected_product_name]['Product ID'].values[0]
            
            if st.button("Run AI Model"):
                with st.spinner(f"Training model for {selected_product_name}..."):
                    future_df, importances, metrics = forecaster.train_predict(aggregated_sales, selected_pid, days_forecast)
                    st.session_state['forecast_results'] = (future_df, importances, metrics)

        with c2:
            if 'forecast_results' in st.session_state:
                future_df, importances, metrics = st.session_state['forecast_results']
                
                if future_df is not None:
                    hist_data = aggregated_sales[aggregated_sales['Product ID'] == selected_pid]
                    fig = ui.plot_forecast_vs_history(hist_data, future_df, selected_product_name)
                    st.plotly_chart(fig, use_container_width=True)
                    
                    m1, m2, m3 = st.columns(3)
                    m1.metric("Predicted Demand", f"{int(future_df['predicted_demand'].sum())}")
                    m2.metric("MAE", f"{metrics['MAE']}")
                    m3.metric("RMSE", f"{metrics['RMSE']}")
                    
                    st.subheader("Explainable AI (XAI)")
                    fig_imp = ui.plot_feature_importance(importances, ['Day of Week', 'Is Weekend', 'Month', 'Day of Year', 'Lag 7', 'Rolling Mean 7'])
                    st.plotly_chart(fig_imp, use_container_width=True)
                else:
                    st.error("Not enough historical data to train the model for this product.")

    # ==========================
    # INVENTORY OPTIMIZATION
    # ==========================
    elif page == "Smart Inventory":
        st.title("📦 Smart Inventory Optimization")
        
        # --- 1. Strategic Analysis Section (NEW) ---
        st.markdown("### 🧠 Strategic Insights")
        st.caption("Advanced analytics for inventory classification and supplier selection.")
        
        tab1, tab2 = st.tabs(["📊 ABC Analysis (Pareto)", "🚚 Supplier Matrix"])
        
        with tab1:
            st.markdown("**ABC Analysis:** Identifies your most valuable inventory. 'A' items (top 20%) often drive 80% of value.")
            fig_abc = ui.plot_abc_analysis(inventory_df)
            st.plotly_chart(fig_abc, use_container_width=True)
            
        with tab2:
            st.markdown("**Supplier Matrix:** Balances Cost vs. Flexibility (Minimum Order Quantity). Look for suppliers in the bottom-left (Low Cost, Low MOQ).")
            fig_sup = ui.plot_supplier_matrix(suppliers_df)
            st.plotly_chart(fig_sup, use_container_width=True)

        st.markdown("---")

        # --- 2. Operational Table (Existing) ---
        st.markdown("### 📋 Daily Replenishment Plan")
        st.caption("Dynamic Safety Stock calculated using $Z \\times \\sigma \\times \\sqrt{L}$")

        opt_data = []
        for idx, row in inventory_df.iterrows():
            pid = row['Product ID']
            prod_daily_sales = aggregated_sales[aggregated_sales['Product ID'] == pid]['y']
            
            lead_time = row['Lead Time (Days)']
            dynamic_ss = optimizer.calculate_dynamic_safety_stock(prod_daily_sales, lead_time, service_level=0.95)
            
            avg_daily = prod_daily_sales.mean() if not prod_daily_sales.empty else 0
            annual_demand = avg_daily * 365
            eoq = optimizer.calculate_eoq(annual_demand, 45, 5) # Mock costs
            
            rop = (avg_daily * lead_time) + dynamic_ss
            
            status = "OK"
            if row['Current Stock Level'] <= rop:
                status = "REORDER"
            elif row['Current Stock Level'] > (rop * 3):
                status = "OVERSTOCK"

            opt_data.append({
                "Product": row['Product Name'],
                "Current Stock": row['Current Stock Level'],
                "Volatility (σ)": round(prod_daily_sales.std(), 2),
                "Safety Stock (Rec.)": dynamic_ss,
                "Reorder Point": int(rop),
                "EOQ": int(eoq),
                "Status": status
            })
            
        opt_df = pd.DataFrame(opt_data)
        
        def highlight_status(val):
            color = '#ff4b4b' if val == 'REORDER' else '#f39c12' if val == 'OVERSTOCK' else '#90ee90'
            return f'background-color: {color}'

        st.dataframe(opt_df.style.applymap(highlight_status, subset=['Status']), use_container_width=True)

    # ==========================
    # EXPIRY RISK
    # ==========================
    elif page == "Expiry Risk (FEFO)":
        st.title("🗓️ Batch Expiry Simulation (FEFO)")
        
        selected_prod = st.selectbox("Analyze Product", products_list['Product Name'])
        pid = products_list[products_list['Product Name'] == selected_prod]['Product ID'].values[0]
        
        if st.button("Simulate 30-Day Risk"):
            future_df, _, _ = forecaster.train_predict(aggregated_sales, pid, 30)
            
            if future_df is not None:
                prod_batches = manufacturing_df[manufacturing_df['Product ID'] == pid]
                total_waste, breakdown = optimizer.simulate_fefo_expiry(prod_batches, future_df)
                
                c1, c2 = st.columns(2)
                c1.metric("Predicted Demand", f"{int(future_df['predicted_demand'].sum())}")
                c2.metric("Projected Wastage", f"{total_waste}", delta_color="inverse")
                
                if total_waste > 0:
                    st.error(f"⚠️ Risk Detected: {total_waste} units will expire.")
                    st.bar_chart(pd.DataFrame(breakdown).set_index('Date')['Wastage'])
                    st.dataframe(pd.DataFrame(breakdown))
                else:
                    st.success("✅ No wastage predicted.")

    # ==========================
    # MODEL PERFORMANCE
    # ==========================
    elif page == "Model Performance":
        st.title("📑 AI Model Validation")
        
        if st.button("Run Validation (Top 5 Products)"):
            results = []
            progress = st.progress(0)
            top_5 = sales_df.groupby('Product ID')['Quantity Sold'].sum().nlargest(5).index.tolist()
            
            for i, pid in enumerate(top_5):
                pname = products_list[products_list['Product ID'] == pid]['Product Name'].values[0]
                _, _, metrics = forecaster.train_predict(aggregated_sales, pid, 30)
                if metrics:
                    results.append({
                        "Product": pname,
                        "MAE": metrics['MAE'],
                        "RMSE": metrics['RMSE'],
                        "Status": "Good" if metrics['MAE'] < 10 else "Review"
                    })
                progress.progress((i + 1) / 5)
                
            st.table(pd.DataFrame(results))
            st.success("Validation Complete.")

else:
    st.info("👋 Welcome! Please upload your CSV files in the Sidebar to begin.")