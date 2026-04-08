import pandas as pd
import os

class DataManager:
    def __init__(self):
        self.default_files = {
            "sales":         "bakery_sales_INR.csv",
            "inventory":     "bakery_inventory_INR.csv",
            "manufacturing": "bakery_manufacturing_INR.csv",
            "suppliers":     "bakery_suppliers_INR.csv",
        }

    def load_data(self, uploaded_files=None):
        """
        Loads data from UploadedFile objects (Flask FileStorage) or
        falls back to local CSV files in the working directory.
        """
        data = {}
        try:
            for key, default in self.default_files.items():
                if uploaded_files and uploaded_files.get(key):
                    data[key] = pd.read_csv(uploaded_files[key])
                else:
                    data[key] = pd.read_csv(default)

            # Date parsing
            data["sales"]["Date of Sale"] = pd.to_datetime(
                data["sales"]["Date of Sale"], errors="coerce")
            data["manufacturing"]["Manufacturing Date"] = pd.to_datetime(
                data["manufacturing"]["Manufacturing Date"], errors="coerce")
            data["manufacturing"]["Expiration Date"] = pd.to_datetime(
                data["manufacturing"]["Expiration Date"], errors="coerce")

            return data

        except FileNotFoundError:
            return None
        except Exception as e:
            print(f"Error parsing data: {e}")
            return None

    def get_aggregated_sales(self, sales_df):
        if sales_df is None:
            return None
        daily = sales_df.groupby(["Date of Sale", "Product ID"])["Quantity Sold"].sum().reset_index()
        daily.rename(columns={"Date of Sale": "ds", "Quantity Sold": "y"}, inplace=True)
        return daily

    def get_product_list(self, inventory_df):
        if inventory_df is None:
            return pd.DataFrame()
        return inventory_df[["Product ID", "Product Name"]].drop_duplicates()