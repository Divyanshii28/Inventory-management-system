import streamlit as st
import plotly.graph_objects as go
import plotly.express as px
import pandas as pd

# ══════════════════════════════════════════════════════════════════════════════
# GLOBAL CSS
# ══════════════════════════════════════════════════════════════════════════════

def apply_custom_css():
    st.markdown("""
        <style>
        /* ── Hide default Streamlit chrome ── */
        #MainMenu {visibility: hidden;}
        footer    {visibility: hidden;}

        /* ── App-wide font & background ── */
        html, body, [class*="css"] {
            font-family: 'Inter', 'Segoe UI', sans-serif;
        }

        /* ── Sidebar refinements ── */
        [data-testid="stSidebar"] {
            border-right: 1px solid rgba(0,0,0,0.06);
        }

        /* ── Metric cards ── */
        .metric-card {
            background: white;
            border: 1px solid #eef0f2;
            border-radius: 12px;
            padding: 20px 22px;
            border-left: 4px solid var(--card-color, #4CAF50);
            box-shadow: 0 2px 8px rgba(0,0,0,0.04);
            height: 100%;
            transition: transform 0.15s ease, box-shadow 0.15s ease;
        }
        .metric-card:hover {
            transform: translateY(-2px);
            box-shadow: 0 4px 16px rgba(0,0,0,0.08);
        }
        .metric-icon {
            font-size: 1.5rem;
            margin-bottom: 8px;
        }
        .metric-title {
            color: #888;
            font-size: 0.78rem;
            text-transform: uppercase;
            letter-spacing: 0.8px;
            font-weight: 600;
        }
        .metric-value {
            color: #1a1a2e;
            font-size: 2rem;
            font-weight: 700;
            line-height: 1.2;
            margin: 4px 0;
        }
        .metric-sub {
            font-size: 0.8rem;
            font-weight: 500;
            margin-top: 4px;
        }

        /* ── Section headers ── */
        .section-header {
            font-size: 1.05rem;
            font-weight: 700;
            color: #1a1a2e;
            margin: 8px 0 16px;
            padding-bottom: 8px;
            border-bottom: 2px solid #f0f0f0;
        }

        /* ── Alert badges ── */
        .badge-reorder {
            display: inline-block;
            background: #fff0f0;
            color: #c0392b;
            border: 1px solid #fcc;
            border-radius: 6px;
            padding: 3px 10px;
            font-size: 0.75rem;
            font-weight: 600;
        }
        .badge-ok {
            display: inline-block;
            background: #f0fff4;
            color: #27ae60;
            border: 1px solid #c3e6cb;
            border-radius: 6px;
            padding: 3px 10px;
            font-size: 0.75rem;
            font-weight: 600;
        }
        .badge-overstock {
            display: inline-block;
            background: #fff8e1;
            color: #e67e22;
            border: 1px solid #ffe0b2;
            border-radius: 6px;
            padding: 3px 10px;
            font-size: 0.75rem;
            font-weight: 600;
        }

        /* ── Chat bubble ── */
        .stChatMessage { border-radius: 12px !important; }

        /* ── Tabs ── */
        .stTabs [data-baseweb="tab-list"] {
            gap: 8px;
        }
        .stTabs [data-baseweb="tab"] {
            border-radius: 8px !important;
            padding: 6px 18px !important;
        }

        /* ── Download button ── */
        div[data-testid="stDownloadButton"] button {
            background: #4CAF50 !important;
            color: white !important;
            border-radius: 8px !important;
            font-weight: 600 !important;
        }
        </style>
    """, unsafe_allow_html=True)


# ══════════════════════════════════════════════════════════════════════════════
# METRIC CARDS
# ══════════════════════════════════════════════════════════════════════════════

def metric_card(title: str, value: str, sub_text: str,
                color: str = "#4CAF50", icon: str = ""):
    st.markdown(f"""
        <div class="metric-card" style="--card-color:{color};">
            {'<div class="metric-icon">'+icon+'</div>' if icon else ''}
            <div class="metric-title">{title}</div>
            <div class="metric-value">{value}</div>
            <div class="metric-sub" style="color:{color};">{sub_text}</div>
        </div>
    """, unsafe_allow_html=True)


def section_header(text: str):
    st.markdown(f'<div class="section-header">{text}</div>', unsafe_allow_html=True)


# ══════════════════════════════════════════════════════════════════════════════
# CHART THEME
# ══════════════════════════════════════════════════════════════════════════════

_CHART_COLORS = ["#4CAF50", "#3498db", "#e74c3c", "#f39c12",
                 "#9b59b6", "#1abc9c", "#e67e22", "#34495e"]

_LAYOUT_BASE = dict(
    template="plotly_white",
    font=dict(family="Inter, Segoe UI, sans-serif", size=12),
    margin=dict(l=40, r=20, t=50, b=40),
    paper_bgcolor="rgba(0,0,0,0)",
    plot_bgcolor="rgba(0,0,0,0)",
    hoverlabel=dict(bgcolor="white", font_size=12),
    hovermode="x unified",
)


# ══════════════════════════════════════════════════════════════════════════════
# DASHBOARD CHARTS
# ══════════════════════════════════════════════════════════════════════════════

def plot_revenue_trend(sales_df: pd.DataFrame) -> go.Figure:
    """Daily revenue over time with 7-day rolling average."""
    df = (sales_df.groupby("Date of Sale")["Total Sale Value (INR)"]
                  .sum().reset_index())
    df["Rolling 7d"] = df["Total Sale Value (INR)"].rolling(7).mean()

    fig = go.Figure()
    fig.add_trace(go.Bar(
        x=df["Date of Sale"], y=df["Total Sale Value (INR)"],
        name="Daily Revenue", marker_color="#b8dfb8", opacity=0.7
    ))
    fig.add_trace(go.Scatter(
        x=df["Date of Sale"], y=df["Rolling 7d"],
        name="7-day avg", line=dict(color="#4CAF50", width=2.5)
    ))
    fig.update_layout(
        **_LAYOUT_BASE,
        title="Daily Revenue with 7-day Trend",
        yaxis_title="Revenue (INR)",
        height=340, legend=dict(orientation="h", y=1.1)
    )
    return fig


def plot_category_donut(sales_df: pd.DataFrame, inventory_df: pd.DataFrame) -> go.Figure:
    """Revenue share by category (uses a product → category lookup)."""
    if "Category" in sales_df.columns:
        cat_df = sales_df.groupby("Category")["Total Sale Value (INR)"].sum().reset_index()
    elif inventory_df is not None and "Category" in inventory_df.columns:
        merged = sales_df.merge(
            inventory_df[["Product ID", "Category"]], on="Product ID", how="left")
        cat_df = merged.groupby("Category")["Total Sale Value (INR)"].sum().reset_index()
    else:
        cat_df = sales_df.groupby("Product Name")["Total Sale Value (INR)"].sum().nlargest(6).reset_index()
        cat_df.columns = ["Category", "Total Sale Value (INR)"]

    fig = go.Figure(go.Pie(
        labels=cat_df["Category"],
        values=cat_df["Total Sale Value (INR)"],
        hole=0.55,
        marker_colors=_CHART_COLORS,
        textinfo="label+percent",
        hovertemplate="%{label}<br>₹%{value:,.0f}<extra></extra>"
    ))
    fig.update_layout(
        **_LAYOUT_BASE,
        title="Revenue by Category",
        height=320, showlegend=False,
        annotations=[dict(text="Revenue", x=0.5, y=0.5, font_size=13,
                          showarrow=False, font_color="#666")]
    )
    return fig


def plot_location_bars(sales_df: pd.DataFrame) -> go.Figure:
    """Revenue and quantity by store location."""
    df = (sales_df.groupby("Store Location")
                  .agg(Revenue=("Total Sale Value (INR)", "sum"),
                       Qty=("Quantity Sold", "sum"))
                  .reset_index())
    df["Store Location"] = df["Store Location"].str.replace("_", " ")

    fig = go.Figure()
    fig.add_trace(go.Bar(
        x=df["Store Location"], y=df["Revenue"],
        name="Revenue (INR)", marker_color="#4CAF50",
        yaxis="y", hovertemplate="₹%{y:,.0f}<extra>Revenue</extra>"
    ))
    fig.add_trace(go.Scatter(
        x=df["Store Location"], y=df["Qty"],
        name="Units Sold", mode="lines+markers",
        marker=dict(size=8, color="#3498db"),
        line=dict(color="#3498db", width=2),
        yaxis="y2"
    ))
    fig.update_layout(
        **_LAYOUT_BASE,
        title="Performance by Store Location",
        yaxis=dict(title="Revenue (INR)"),
        yaxis2=dict(title="Units Sold", overlaying="y", side="right"),
        height=320, legend=dict(orientation="h", y=1.1)
    )
    return fig


def plot_top_products(sales_df: pd.DataFrame, n: int = 10) -> go.Figure:
    """Horizontal bar — top N products by revenue."""
    df = (sales_df.groupby("Product Name")["Total Sale Value (INR)"]
                  .sum().nlargest(n).reset_index()
                  .sort_values("Total Sale Value (INR)"))
    fig = go.Figure(go.Bar(
        x=df["Total Sale Value (INR)"], y=df["Product Name"],
        orientation="h",
        marker=dict(
            color=df["Total Sale Value (INR)"],
            colorscale=[[0, "#c8e6c9"], [1, "#1b5e20"]]
        ),
        hovertemplate="%{y}<br>₹%{x:,.0f}<extra></extra>"
    ))
    fig.update_layout(
        **_LAYOUT_BASE,
        title=f"Top {n} Products by Revenue",
        xaxis_title="Revenue (INR)",
        height=380
    )
    return fig


def plot_stock_gauge(inventory_df: pd.DataFrame) -> go.Figure:
    """
    Stock health gauge: % of products in Adequate / Reorder / Overstock.
    """
    counts = inventory_df["Status"].value_counts()
    total  = len(inventory_df)
    adequate  = int(counts.get("Adequate", 0))
    reorder   = int(counts.get("Reorder", 0))
    overstock = int(counts.get("Overstock", 0))

    fig = go.Figure(go.Bar(
        x=["Adequate", "Reorder", "Overstock"],
        y=[adequate, reorder, overstock],
        marker_color=["#4CAF50", "#e74c3c", "#f39c12"],
        text=[adequate, reorder, overstock],
        textposition="outside",
        hovertemplate="%{x}: %{y} products<extra></extra>"
    ))
    fig.update_layout(
        **_LAYOUT_BASE,
        title="Stock Health Overview",
        yaxis_title="Products",
        height=300
    )
    return fig


# ══════════════════════════════════════════════════════════════════════════════
# FORECASTING CHARTS (kept + improved)
# ══════════════════════════════════════════════════════════════════════════════

def plot_forecast_vs_history(hist_df: pd.DataFrame, future_df: pd.DataFrame,
                              product_name: str) -> go.Figure:
    fig = go.Figure()
    fig.add_trace(go.Scatter(
        x=hist_df["ds"], y=hist_df["y"],
        mode="lines", name="Historical Sales",
        line=dict(color="#3498db", width=2),
        fill="tozeroy", fillcolor="rgba(52,152,219,0.08)"
    ))
    fig.add_trace(go.Scatter(
        x=future_df["ds"], y=future_df["predicted_demand"],
        mode="lines", name="AI Forecast",
        line=dict(color="#e74c3c", width=2.5, dash="dot")
    ))
    # Add forecast confidence band (±15% as a proxy)
    upper = future_df["predicted_demand"] * 1.15
    lower = (future_df["predicted_demand"] * 0.85).clip(lower=0)
    fig.add_trace(go.Scatter(
        x=pd.concat([future_df["ds"], future_df["ds"][::-1]]),
        y=pd.concat([upper, lower[::-1]]),
        fill="toself", fillcolor="rgba(231,76,60,0.08)",
        line=dict(color="rgba(0,0,0,0)"),
        showlegend=True, name="Confidence band"
    ))
    fig.update_layout(
        **_LAYOUT_BASE,
        title=f"Demand Forecast — {product_name}",
        xaxis_title="Date", yaxis_title="Units Sold",
        height=400, legend=dict(orientation="h", y=1.1)
    )
    return fig


def plot_feature_importance(importances, feature_names) -> go.Figure:
    df = pd.DataFrame({"Feature": feature_names, "Importance": importances})
    df = df.sort_values("Importance", ascending=True)
    fig = px.bar(
        df, x="Importance", y="Feature", orientation="h",
        title="What drives demand? (AI explainability)",
        color="Importance", color_continuous_scale="Greens"
    )
    fig.update_layout(**_LAYOUT_BASE, height=300, coloraxis_showscale=False)
    return fig


# ══════════════════════════════════════════════════════════════════════════════
# INVENTORY CHARTS (kept + improved)
# ══════════════════════════════════════════════════════════════════════════════

def plot_abc_analysis(inventory_df: pd.DataFrame) -> go.Figure:
    df = inventory_df.copy().sort_values("Current Stock Level", ascending=False)
    df["Cumulative %"] = (
        df["Current Stock Level"].cumsum() / df["Current Stock Level"].sum() * 100)

    fig = go.Figure()
    fig.add_trace(go.Bar(
        x=df["Product Name"], y=df["Current Stock Level"],
        name="Stock Level", marker_color="#4CAF50", opacity=0.8
    ))
    fig.add_trace(go.Scatter(
        x=df["Product Name"], y=df["Cumulative %"],
        name="Cumulative %", yaxis="y2",
        mode="lines+markers", line=dict(color="#e74c3c", width=2),
        marker=dict(size=5)
    ))
    # 80% line
    fig.add_hline(y=80, yref="y2", line_dash="dash",
                  line_color="#f39c12", annotation_text="80% threshold")
    fig.update_layout(
        **_LAYOUT_BASE,
        title="ABC Inventory Analysis (Pareto)",
        xaxis_title="Products",
        yaxis=dict(title="Stock Units"),
        yaxis2=dict(title="Cumulative %", overlaying="y", side="right", range=[0, 110]),
        height=420, legend=dict(orientation="h", y=1.1)
    )
    return fig


def plot_supplier_matrix(suppliers_df: pd.DataFrame) -> go.Figure:
    fig = px.scatter(
        suppliers_df,
        x="Procurement Cost (INR)", y="Minimum Order Quantity",
        color="Product Supplied",
        size="Procurement Cost (INR)",
        hover_data=["Supplier Name"],
        title="Supplier Matrix: Cost vs. Minimum Order Quantity",
        color_discrete_sequence=_CHART_COLORS,
    )
    avg_cost = suppliers_df["Procurement Cost (INR)"].mean()
    avg_moq  = suppliers_df["Minimum Order Quantity"].mean()
    fig.add_hline(y=avg_moq, line_dash="dash", line_color="#aaa",
                  annotation_text="Avg MOQ")
    fig.add_vline(x=avg_cost, line_dash="dash", line_color="#aaa",
                  annotation_text="Avg Cost")
    fig.update_layout(**_LAYOUT_BASE, height=420)
    return fig