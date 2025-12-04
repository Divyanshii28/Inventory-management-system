import pandas as pd
import numpy as np
from sklearn.ensemble import RandomForestRegressor
from sklearn.metrics import mean_absolute_error, mean_squared_error
import datetime

class DemandForecaster:
    def __init__(self):
        """
        Initializes the Random Forest Regressor.
        This runs automatically when you create the class.
        """
        self.model = RandomForestRegressor(n_estimators=100, random_state=42)
        
    def create_features(self, df):
        """
        Feature Engineering: Converts dates into numerical signals.
        """
        df = df.copy()
        df['day_of_week'] = df['ds'].dt.dayofweek
        df['is_weekend'] = df['ds'].dt.dayofweek.isin([5, 6]).astype(int)
        df['quarter'] = df['ds'].dt.quarter
        df['month'] = df['ds'].dt.month
        df['day_of_year'] = df['ds'].dt.dayofyear
        return df

    def train_predict(self, sales_data, product_id, forecast_days=30):
        """
        Trains the model and predicts future demand.
        """
        # --- Safety Check: Ensure model exists ---
        if not hasattr(self, 'model'):
            self.model = RandomForestRegressor(n_estimators=100, random_state=42)

        # Filter for specific product
        prod_data = sales_data[sales_data['Product ID'] == product_id].copy()
        
        # Need enough data to train (at least 2 weeks)
        if len(prod_data) < 14:
            return None, None, None

        # 1. Prepare Training Data & Fill Gaps
        prod_data = prod_data.sort_values('ds')
        # Fill missing dates with 0 sales
        idx = pd.date_range(prod_data['ds'].min(), prod_data['ds'].max())
        prod_data = prod_data.set_index('ds').reindex(idx, fill_value=0).reset_index()
        prod_data.rename(columns={'index': 'ds'}, inplace=True)

        # Feature Engineering
        df_ml = self.create_features(prod_data)
        
        # Lag features (Past 7 days performance)
        df_ml['lag_7'] = df_ml['y'].shift(7)
        df_ml['rolling_mean_7'] = df_ml['y'].rolling(window=7).mean()
        df_ml = df_ml.dropna()

        # Check if we have enough data after dropping NaNs
        if len(df_ml) < 7:
             return None, None, None

        X = df_ml[['day_of_week', 'is_weekend', 'month', 'day_of_year', 'lag_7', 'rolling_mean_7']]
        y = df_ml['y']

        # 2. Train/Test Split for Evaluation (Last 20% data for testing)
        split_idx = int(len(X) * 0.8)
        X_train, X_test = X.iloc[:split_idx], X.iloc[split_idx:]
        y_train, y_test = y.iloc[:split_idx], y.iloc[split_idx:]

        # Train on training set
        self.model.fit(X_train, y_train)
        
        # Evaluate
        if len(X_test) > 0:
            preds = self.model.predict(X_test)
            mae = mean_absolute_error(y_test, preds)
            rmse = np.sqrt(mean_squared_error(y_test, preds))
            metrics = {"MAE": round(mae, 2), "RMSE": round(rmse, 2)}
        else:
            metrics = {"MAE": 0, "RMSE": 0}

        # Retrain on FULL data for future prediction
        self.model.fit(X, y)

        # 3. Generate Future Dates
        last_date = df_ml['ds'].max()
        future_dates = [last_date + datetime.timedelta(days=x) for x in range(1, forecast_days + 1)]
        future_df = pd.DataFrame({'ds': future_dates})
        future_df = self.create_features(future_df)
        
        # Iterative Prediction (using recent mean for stability)
        recent_mean = y.tail(7).mean()
        future_df['lag_7'] = recent_mean 
        future_df['rolling_mean_7'] = recent_mean

        X_future = future_df[['day_of_week', 'is_weekend', 'month', 'day_of_year', 'lag_7', 'rolling_mean_7']]
        
        future_df['predicted_demand'] = self.model.predict(X_future)
        # Ensure no negative sales
        future_df['predicted_demand'] = future_df['predicted_demand'].apply(lambda x: max(0, round(x)))

        return future_df, self.model.feature_importances_, metrics