import numpy as np
import pandas as pd
from scipy.stats import norm

class SupplyChainOptimizer:
    
    def calculate_eoq(self, annual_demand, ordering_cost, holding_cost_per_unit):
        """
        Calculates Economic Order Quantity.
        Formula: sqrt(2 * D * S / H)
        """
        if holding_cost_per_unit == 0: return 0
        eoq = np.sqrt((2 * annual_demand * ordering_cost) / holding_cost_per_unit)
        return round(eoq)

    def calculate_dynamic_safety_stock(self, daily_sales_series, lead_time_days, service_level=0.95):
        """
        ADVANCED: Statistical Safety Stock Calculation.
        Formula: Z_score * StdDev_Demand * sqrt(LeadTime)
        
        service_level: 0.95 means we want to be 95% sure we won't stock out.
        """
        if len(daily_sales_series) < 2:
            return 0 # Not enough data
            
        # Z-score for the desired service level (e.g., 1.645 for 95%)
        z_score = norm.ppf(service_level)
        
        # Standard Deviation of daily demand
        std_dev_demand = daily_sales_series.std()
        
        # Formula
        safety_stock = z_score * std_dev_demand * np.sqrt(lead_time_days)
        return int(np.ceil(safety_stock))

    def simulate_fefo_expiry(self, batch_df, forecast_df):
        """
        ADVANCED: First-Expired-First-Out (FEFO) Simulation.
        Simulates daily consumption against specific batches to find exact wastage.
        """
        # 1. Sort batches by Expiry Date (FEFO)
        batches = batch_df.sort_values('Expiration Date').copy()
        batches['Remaining_Qty'] = batches['Quantity Produced']
        
        total_wastage = 0
        wastage_breakdown = []

        # 2. Iterate through each forecasted day
        for _, row in forecast_df.iterrows():
            demand = row['predicted_demand']
            current_date = row['ds']
            
            # Check for expired batches BEFORE consumption
            expired_mask = (batches['Expiration Date'] < current_date) & (batches['Remaining_Qty'] > 0)
            if expired_mask.any():
                expired_qty = batches.loc[expired_mask, 'Remaining_Qty'].sum()
                total_wastage += expired_qty
                wastage_breakdown.append({
                    "Date": current_date,
                    "Wastage": expired_qty,
                    "Reason": "Expired before sale"
                })
                # Set expired stock to 0 so we don't sell it
                batches.loc[expired_mask, 'Remaining_Qty'] = 0
            
            # Consume demand from valid batches
            for idx, batch in batches.iterrows():
                if demand <= 0: break
                
                if batch['Remaining_Qty'] > 0:
                    take_qty = min(demand, batch['Remaining_Qty'])
                    batches.at[idx, 'Remaining_Qty'] -= take_qty
                    demand -= take_qty
        
        return total_wastage, wastage_breakdown