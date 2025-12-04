import streamlit as st
import plotly.graph_objects as go
import plotly.express as px
import pandas as pd  # Added missing import

def apply_custom_css():
    st.markdown("""
        <style>
        .metric-card {
            background-color: #f8f9fa;
            border: 1px solid #e9ecef;
            padding: 15px;
            border-radius: 8px;
            border-left: 5px solid #4CAF50;
            box-shadow: 0 2px 4px rgba(0,0,0,0.05);
        }
        .metric-title {
            color: #6c757d;
            font-size: 0.9rem;
            text-transform: uppercase;
            letter-spacing: 0.5px;
        }
        .metric-value {
            color: #212529;
            font-size: 1.8rem;
            font-weight: 700;
        }
        .metric-sub {
            color: #4CAF50;
            font-size: 0.8rem;
            font-weight: 500;
        }
        </style>
    """, unsafe_allow_html=True)

def metric_card(title, value, sub_text, color="#4CAF50"):
    st.markdown(f"""
        <div class="metric-card" style="border-left: 5px solid {color};">
            <div class="metric-title">{title}</div>
            <div class="metric-value">{value}</div>
            <div class="metric-sub" style="color: {color};">{sub_text}</div>
        </div>
    """, unsafe_allow_html=True)

def plot_forecast_vs_history(hist_df, future_df, product_name):
    fig = go.Figure()
    
    # Historical
    fig.add_trace(go.Scatter(
        x=hist_df['ds'], y=hist_df['y'],
        mode='lines', name='Historical Sales',
        line=dict(color='#3498db', width=2)
    ))
    
    # Forecast
    fig.add_trace(go.Scatter(
        x=future_df['ds'], y=future_df['predicted_demand'],
        mode='lines', name='AI Prediction',
        line=dict(color='#e74c3c', width=2, dash='dot')
    ))

    fig.update_layout(
        title=f"Demand Analysis: {product_name}",
        xaxis_title="Date",
        yaxis_title="Units Sold",
        template="plotly_white",
        height=400,
        hovermode="x unified"
    )
    return fig

def plot_feature_importance(importances, feature_names):
    # This line caused the error because 'pd' was missing
    df = pd.DataFrame({'Feature': feature_names, 'Importance': importances})
    df = df.sort_values('Importance', ascending=True)
    
    fig = px.bar(df, x='Importance', y='Feature', orientation='h',
                 title="What drives demand? (AI Explainer)",
                 color='Importance', color_continuous_scale='Viridis')
    fig.update_layout(template="plotly_white", height=300)
    return fig

# --- NEW: ABC Analysis Chart (Strategic) ---
def plot_abc_analysis(inventory_df):
    """
    Plots a Pareto Chart for ABC Analysis based on Stock Value.
    """
    # Calculate Value
    df = inventory_df.copy()
    # Assuming a standard cost if not available, or using Current Stock as proxy for value impact
    # ideally we multiply stock * cost, but here we visualize distribution of stock count
    df = df.sort_values('Current Stock Level', ascending=False)
    df['Cumulative Percentage'] = (df['Current Stock Level'].cumsum() / df['Current Stock Level'].sum()) * 100
    
    fig = go.Figure()
    
    # Bar Chart (Stock Level)
    fig.add_trace(go.Bar(
        x=df['Product Name'],
        y=df['Current Stock Level'],
        name='Stock Level',
        marker_color='#3498db'
    ))
    
    # Line Chart (Cumulative %)
    fig.add_trace(go.Scatter(
        x=df['Product Name'],
        y=df['Cumulative Percentage'],
        name='Cumulative %',
        yaxis='y2',
        mode='lines+markers',
        line=dict(color='#e74c3c', width=2)
    ))
    
    fig.update_layout(
        title="ABC Analysis (Pareto Distribution of Inventory)",
        xaxis_title="Products",
        yaxis=dict(title="Stock Units"),
        yaxis2=dict(title="Cumulative %", overlaying='y', side='right', range=[0, 110]),
        template="plotly_white",
        legend=dict(x=0.8, y=0.9),
        height=400
    )
    return fig

# --- NEW: Supplier Matrix (Strategic) ---
def plot_supplier_matrix(suppliers_df):
    """
    Scatter plot comparing Procurement Cost vs. Minimum Order Quantity (MOQ).
    Helps identify 'Flexible & Cheap' vs 'Rigid & Expensive' suppliers.
    """
    fig = px.scatter(
        suppliers_df,
        x="Procurement Cost (INR)",
        y="Minimum Order Quantity",
        color="Product Supplied",
        size="Procurement Cost (INR)",
        hover_data=["Supplier Name"],
        title="Supplier Matrix: Cost vs. Flexibility (MOQ)",
        template="plotly_white"
    )
    
    # Add quadrants
    avg_cost = suppliers_df["Procurement Cost (INR)"].mean()
    avg_moq = suppliers_df["Minimum Order Quantity"].mean()
    
    fig.add_hline(y=avg_moq, line_dash="dash", line_color="gray", annotation_text="Avg MOQ")
    fig.add_vline(x=avg_cost, line_dash="dash", line_color="gray", annotation_text="Avg Cost")
    
    return fig