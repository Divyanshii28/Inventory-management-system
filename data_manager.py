import pandas as pd
import streamlit as st

class DataManager:
    def _init_(self):
        # Default local filenames (Fallback)
        self.default_files = {
            "sales": "bakery_sales_INR.csv",
            "inventory": "bakery_inventory_INR.csv",
            "manufacturing": "bakery_manufacturing_INR.csv",
            "suppliers": "bakery_suppliers_INR.csv"
        }

    def load_data(self, uploaded_files=None):
        """
        Loads data from UploadedFiles (UI) or Local Paths (Fallback).
        """
        data = {}
        try:
            # 1. Load Sales Data
            if uploaded_files and uploaded_files.get("sales"):
                data['sales'] = pd.read_csv(uploaded_files["sales"])
            else:
                data['sales'] = pd.read_csv(self.default_files['sales'])

            # 2. Load Inventory Data
            if uploaded_files and uploaded_files.get("inventory"):
                data['inventory'] = pd.read_csv(uploaded_files["inventory"])
            else:
                data['inventory'] = pd.read_csv(self.default_files['inventory'])

            # 3. Load Manufacturing Data
            if uploaded_files and uploaded_files.get("manufacturing"):
                data['manufacturing'] = pd.read_csv(uploaded_files["manufacturing"])
            else:
                data['manufacturing'] = pd.read_csv(self.default_files['manufacturing'])

            # 4. Load Suppliers Data
            if uploaded_files and uploaded_files.get("suppliers"):
                data['suppliers'] = pd.read_csv(uploaded_files["suppliers"])
            else:
                data['suppliers'] = pd.read_csv(self.default_files['suppliers'])
            
            # --- Preprocessing Dates (Robust) ---
            data['sales']['Date of Sale'] = pd.to_datetime(data['sales']['Date of Sale'], errors='coerce')
            data['manufacturing']['Manufacturing Date'] = pd.to_datetime(data['manufacturing']['Manufacturing Date'], errors='coerce')
            data['manufacturing']['Expiration Date'] = pd.to_datetime(data['manufacturing']['Expiration Date'], errors='coerce')
            
            return data

        except FileNotFoundError:
            # Only show this error if NO files are uploaded and local files are missing
            if not uploaded_files:
                st.warning("⚠ Local CSV files not found. Please upload data in the sidebar.")
            return None
        except Exception as e:
            st.error(f"❌ Error parsing data: {e}")
            return None

    def get_aggregated_sales(self, sales_df):
        """Aggregates sales by Date and Product ID."""
        if sales_df is None: return None
        daily_sales = sales_df.groupby(['Date of Sale', 'Product ID'])['Quantity Sold'].sum().reset_index()
        daily_sales.rename(columns={'Date of Sale': 'ds', 'Quantity Sold': 'y'}, inplace=True)
        return daily_sales

    def get_product_list(self, inventory_df):
        """Returns unique product IDs and Names."""
        if inventory_df is None: return pd.DataFrame()
        return inventory_df[['Product ID', 'Product Name']].drop_duplicates()