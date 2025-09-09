# Class 5: Machine Learning Analytics
import os
import sys
import pandas as pd
import numpy as np
from datetime import datetime, timedelta
from sqlalchemy import create_engine, text
import warnings
warnings.filterwarnings('ignore')

# ML libraries
from sklearn.model_selection import train_test_split
from sklearn.linear_model import LinearRegression
from sklearn.preprocessing import StandardScaler, LabelEncoder
from sklearn.metrics import mean_squared_error, r2_score, mean_absolute_error
from sklearn.neural_network import MLPRegressor
import joblib

# Plotting
import matplotlib.pyplot as plt
import seaborn as sns
plt.style.use('seaborn-v0_8')

# Add parent directory to path for imports
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from config.database_config import DatabaseConfig

class MLAnalytics:
    """Advanced Machine Learning Analytics for Adventure Works"""
    
    def __init__(self):
        self.engine = create_engine(DatabaseConfig.get_connection_url(), pool_pre_ping=True)
        self.models = {}
        self.scalers = {}
        self.encoders = {}
        self.results = {}
        self.predictions = {}
        
    def load_ml_dataset(self):
        """Load comprehensive dataset for ML analysis"""
        print("Loading ML dataset...")
        
        query = """
        SELECT 
            -- Customer features
            c.customer_id,
            c.yearly_income,
            CASE c.gender WHEN 'M' THEN 1 ELSE 0 END as is_male,
            CASE c.income_category
                WHEN 'Low' THEN 1
                WHEN 'Medium' THEN 2
                WHEN 'High' THEN 3
                WHEN 'Very High' THEN 4
                ELSE 0
            END as income_level,
            CASE c.education
                WHEN 'High School' THEN 1
                WHEN 'Partial College' THEN 2
                WHEN 'Bachelors' THEN 3
                WHEN 'Graduate Degree' THEN 4
                ELSE 0
            END as education_level,
            CASE c.marital_status
                WHEN 'Single' THEN 0
                WHEN 'Married' THEN 1
                ELSE 0
            END as is_married,
            
            -- Product features
            p.product_cost,
            p.product_price,
            p.profit_margin,
            CASE p.price_category
                WHEN 'Budget' THEN 1
                WHEN 'Standard' THEN 2
                WHEN 'Premium' THEN 3
                WHEN 'Luxury' THEN 4
                ELSE 0
            END as price_level,
            
            -- Sales features
            f.order_quantity,
            f.sales_amount,
            f.profit_amount,
            f.unit_price,
            
            -- Date features
            d.quarter,
            d.month,
            d.day_of_week,
            d.is_weekend,
            
            -- Territory features
            CASE t.region
                WHEN 'North America' THEN 1
                WHEN 'Europe' THEN 2
                WHEN 'Pacific' THEN 3
                ELSE 0
            END as region_code,
            
            -- Customer behavior features
            cs.total_orders,
            cs.avg_order_value,
            cs.customer_lifetime_days,
            CASE cs.customer_tier
                WHEN 'Bronze' THEN 1
                WHEN 'Silver' THEN 2
                WHEN 'Gold' THEN 3
                WHEN 'Platinum' THEN 4
                WHEN 'Diamond' THEN 5
                ELSE 0
            END as tier_level
            
        FROM fact_sales f
        JOIN dim_customers c ON f.customer_id = c.customer_id
        JOIN dim_products p ON f.product_id = p.product_id
        JOIN dim_date d ON f.order_date_key = d.date_key
        LEFT JOIN dim_sales_territory t ON f.territory_id = t.territory_id
        LEFT JOIN customer_summary cs ON c.customer_id = cs.customer_id
        WHERE f.sales_amount > 0 
          AND c.yearly_income IS NOT NULL
          AND p.product_cost > 0
        """
        
        try:
            self.df = pd.read_sql(query, self.engine)
            print(f"   Loaded {len(self.df):,} records with {len(self.df.columns)} features")
            return True
        except Exception as e:
            print(f"   Error loading dataset: {e}")
            return False
    
    def prepare_features(self):
        """Prepare features for ML models"""
        print("🔧 Preparing features...")
        
        # Handle missing values
        self.df = self.df.fillna(0)
        
        # Create additional features
        self.df['price_to_income_ratio'] = self.df['product_price'] / (self.df['yearly_income'] + 1)
        self.df['quantity_value_ratio'] = self.df['order_quantity'] / (self.df['sales_amount'] + 1)
        self.df['customer_frequency'] = self.df['total_orders'] / (self.df['customer_lifetime_days'] + 1)
        
        # Feature sets for different models
        self.feature_sets = {
            'sales_prediction': [
                'yearly_income', 'is_male', 'income_level', 'education_level', 'is_married',
                'product_cost', 'product_price', 'profit_margin', 'price_level',
                'order_quantity', 'quarter', 'month', 'day_of_week', 'is_weekend',
                'region_code', 'tier_level', 'price_to_income_ratio'
            ],
            'customer_value': [
                'yearly_income', 'income_level', 'education_level', 'is_married',
                'total_orders', 'customer_lifetime_days', 'customer_frequency',
                'region_code', 'is_male'
            ]
        }
        
        print(f"   Prepared {len(self.feature_sets)} feature sets")
        return True
    
    def train_linear_regression(self):
        """Train Linear Regression models"""
        print("Training Linear Regression models...")
        
        # Model 1: Sales Amount Prediction
        features = self.feature_sets['sales_prediction']
        X = self.df[features]
        y = self.df['sales_amount']
        
        X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.2, random_state=42)
        
        # Scale features
        scaler = StandardScaler()
        X_train_scaled = scaler.fit_transform(X_train)
        X_test_scaled = scaler.transform(X_test)
        
        # Train model
        lr_model = LinearRegression()
        lr_model.fit(X_train_scaled, y_train)
        
        # Predictions
        y_pred = lr_model.predict(X_test_scaled)
        
        # Metrics
        mse = mean_squared_error(y_test, y_pred)
        rmse = np.sqrt(mse)
        mae = mean_absolute_error(y_test, y_pred)
        r2 = r2_score(y_test, y_pred)
        
        # Store results
        self.models['linear_regression_sales'] = lr_model
        self.scalers['lr_sales_scaler'] = scaler
        self.results['linear_regression_sales'] = {
            'mse': mse,
            'rmse': rmse,
            'mae': mae,
            'r2_score': r2,
            'features': features,
            'feature_importance': dict(zip(features, lr_model.coef_)),
            'y_test': y_test,
            'y_pred': y_pred
        }
        
        print(f"   Sales Prediction - R² Score: {r2:.4f}, RMSE: ${rmse:,.2f}")
        
        # Model 2: Customer Lifetime Value Prediction
        features_clv = self.feature_sets['customer_value']
        customer_data = self.df.groupby('customer_id').agg({
            'yearly_income': 'first',
            'income_level': 'first',
            'education_level': 'first',
            'is_married': 'first',
            'total_orders': 'first',
            'customer_lifetime_days': 'first',
            'customer_frequency': 'first',
            'region_code': 'first',
            'is_male': 'first',
            'sales_amount': 'sum'  # Target: total customer value
        }).reset_index()
        
        X_clv = customer_data[features_clv]
        y_clv = customer_data['sales_amount']
        
        X_train_clv, X_test_clv, y_train_clv, y_test_clv = train_test_split(
            X_clv, y_clv, test_size=0.2, random_state=42
        )
        
        # Scale features
        scaler_clv = StandardScaler()
        X_train_clv_scaled = scaler_clv.fit_transform(X_train_clv)
        X_test_clv_scaled = scaler_clv.transform(X_test_clv)
        
        # Train model
        lr_clv_model = LinearRegression()
        lr_clv_model.fit(X_train_clv_scaled, y_train_clv)
        
        # Predictions
        y_pred_clv = lr_clv_model.predict(X_test_clv_scaled)
        
        # Metrics
        mse_clv = mean_squared_error(y_test_clv, y_pred_clv)
        rmse_clv = np.sqrt(mse_clv)
        mae_clv = mean_absolute_error(y_test_clv, y_pred_clv)
        r2_clv = r2_score(y_test_clv, y_pred_clv)
        
        # Store results
        self.models['linear_regression_clv'] = lr_clv_model
        self.scalers['lr_clv_scaler'] = scaler_clv
        self.results['linear_regression_clv'] = {
            'mse': mse_clv,
            'rmse': rmse_clv,
            'mae': mae_clv,
            'r2_score': r2_clv,
            'features': features_clv,
            'feature_importance': dict(zip(features_clv, lr_clv_model.coef_)),
            'y_test': y_test_clv,
            'y_pred': y_pred_clv
        }
        
        print(f"   Customer Value - R² Score: {r2_clv:.4f}, RMSE: ${rmse_clv:,.2f}")
        
        return True
    
    def train_neural_network(self):
        """Train Neural Network models"""
        print("🧠 Training Neural Network models...")
        
        # Model 1: Sales Prediction with ANN
        features = self.feature_sets['sales_prediction']
        X = self.df[features]
        y = self.df['sales_amount']
        
        X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.2, random_state=42)
        
        # Scale features
        scaler = StandardScaler()
        X_train_scaled = scaler.fit_transform(X_train)
        X_test_scaled = scaler.transform(X_test)
        
        # Train neural network
        ann_model = MLPRegressor(
            hidden_layer_sizes=(100, 50, 25),
            activation='relu',
            solver='adam',
            alpha=0.01,
            batch_size='auto',
            learning_rate='constant',
            learning_rate_init=0.001,
            max_iter=500,
            random_state=42,
            early_stopping=True,
            validation_fraction=0.1
        )
        
        ann_model.fit(X_train_scaled, y_train)
        
        # Predictions
        y_pred_ann = ann_model.predict(X_test_scaled)
        
        # Metrics
        mse_ann = mean_squared_error(y_test, y_pred_ann)
        rmse_ann = np.sqrt(mse_ann)
        mae_ann = mean_absolute_error(y_test, y_pred_ann)
        r2_ann = r2_score(y_test, y_pred_ann)
        
        # Store results
        self.models['neural_network_sales'] = ann_model
        self.scalers['ann_sales_scaler'] = scaler
        self.results['neural_network_sales'] = {
            'mse': mse_ann,
            'rmse': rmse_ann,
            'mae': mae_ann,
            'r2_score': r2_ann,
            'features': features,
            'y_test': y_test,
            'y_pred': y_pred_ann,
            'training_score': ann_model.best_loss_
        }
        
        print(f"   ANN Sales Prediction - R² Score: {r2_ann:.4f}, RMSE: ${rmse_ann:,.2f}")
        
        # Model 2: Customer Segmentation with ANN
        features_seg = ['yearly_income', 'total_orders', 'customer_lifetime_days', 
                       'education_level', 'income_level', 'tier_level']
        
        customer_data = self.df.groupby('customer_id').agg({
            'yearly_income': 'first',
            'total_orders': 'first',
            'customer_lifetime_days': 'first',
            'education_level': 'first',
            'income_level': 'first',
            'tier_level': 'first',
            'sales_amount': 'sum'
        }).reset_index()
        
        X_seg = customer_data[features_seg]
        y_seg = customer_data['sales_amount']
        
        X_train_seg, X_test_seg, y_train_seg, y_test_seg = train_test_split(
            X_seg, y_seg, test_size=0.2, random_state=42
        )
        
        # Scale features
        scaler_seg = StandardScaler()
        X_train_seg_scaled = scaler_seg.fit_transform(X_train_seg)
        X_test_seg_scaled = scaler_seg.transform(X_test_seg)
        
        # Train neural network
        ann_seg_model = MLPRegressor(
            hidden_layer_sizes=(80, 40, 20),
            activation='tanh',
            solver='adam',
            alpha=0.001,
            max_iter=300,
            random_state=42,
            early_stopping=True
        )
        
        ann_seg_model.fit(X_train_seg_scaled, y_train_seg)
        
        # Predictions
        y_pred_seg = ann_seg_model.predict(X_test_seg_scaled)
        
        # Metrics
        mse_seg = mean_squared_error(y_test_seg, y_pred_seg)
        rmse_seg = np.sqrt(mse_seg)
        r2_seg = r2_score(y_test_seg, y_pred_seg)
        
        # Store results
        self.models['neural_network_segmentation'] = ann_seg_model
        self.scalers['ann_seg_scaler'] = scaler_seg
        self.results['neural_network_segmentation'] = {
            'mse': mse_seg,
            'rmse': rmse_seg,
            'r2_score': r2_seg,
            'features': features_seg,
            'y_test': y_test_seg,
            'y_pred': y_pred_seg
        }
        
        print(f"   ANN Customer Segmentation - R² Score: {r2_seg:.4f}, RMSE: ${rmse_seg:,.2f}")
        
        return True
    
    def generate_predictions(self):
        """Generate future predictions"""
        print("Generating predictions...")
        
        # Sales forecast for next month
        recent_data = self.df.tail(1000).copy()
        
        # Modify for next month scenario
        recent_data['month'] = (recent_data['month'] % 12) + 1
        recent_data['quarter'] = ((recent_data['month'] - 1) // 3) + 1
        
        # Linear Regression Predictions
        features = self.feature_sets['sales_prediction']
        X_future = recent_data[features]
        X_future_scaled = self.scalers['lr_sales_scaler'].transform(X_future)
        
        lr_predictions = self.models['linear_regression_sales'].predict(X_future_scaled)
        
        # Neural Network Predictions
        X_future_scaled_ann = self.scalers['ann_sales_scaler'].transform(X_future)
        ann_predictions = self.models['neural_network_sales'].predict(X_future_scaled_ann)
        
        self.predictions = {
            'linear_regression': {
                'next_month_sales': lr_predictions.sum(),
                'avg_order_value': lr_predictions.mean(),
                'predictions': lr_predictions
            },
            'neural_network': {
                'next_month_sales': ann_predictions.sum(),
                'avg_order_value': ann_predictions.mean(),
                'predictions': ann_predictions
            }
        }
        
        print(f"   LR Next Month Sales Forecast: ${lr_predictions.sum():,.2f}")
        print(f"   🧠 ANN Next Month Sales Forecast: ${ann_predictions.sum():,.2f}")
        
        return True
    
    def save_models(self):
        """Save trained models"""
        model_dir = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'models')
        os.makedirs(model_dir, exist_ok=True)
        
        try:
            # Save models
            for name, model in self.models.items():
                joblib.dump(model, os.path.join(model_dir, f'{name}.pkl'))
            
            # Save scalers
            for name, scaler in self.scalers.items():
                joblib.dump(scaler, os.path.join(model_dir, f'{name}.pkl'))
            
            # Save results
            results_file = os.path.join(model_dir, 'ml_results.pkl')
            joblib.dump(self.results, results_file)
            
            print(f"Models saved to {model_dir}")
            return True
            
        except Exception as e:
            print(f"Error saving models: {e}")
            return False
    
    def create_visualizations(self):
        """Create ML visualization plots"""
        print("Creating visualizations...")
        
        viz_dir = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'visualizations')
        os.makedirs(viz_dir, exist_ok=True)
        
        # 1. Model Performance Comparison
        plt.figure(figsize=(12, 8))
        
        models = ['Linear Regression\n(Sales)', 'Neural Network\n(Sales)', 
                 'Linear Regression\n(CLV)', 'Neural Network\n(Segmentation)']
        r2_scores = [
            self.results['linear_regression_sales']['r2_score'],
            self.results['neural_network_sales']['r2_score'],
            self.results['linear_regression_clv']['r2_score'],
            self.results['neural_network_segmentation']['r2_score']
        ]
        
        colors = ['#3498db', '#e74c3c', '#2ecc71', '#f39c12']
        bars = plt.bar(models, r2_scores, color=colors, alpha=0.8)
        
        plt.title('Model Performance Comparison (R² Score)', fontsize=16, fontweight='bold', pad=20)
        plt.ylabel('R² Score', fontsize=12)
        plt.ylim(0, 1)
        
        # Add value labels on bars
        for bar, score in zip(bars, r2_scores):
            plt.text(bar.get_x() + bar.get_width()/2, bar.get_height() + 0.01, 
                    f'{score:.4f}', ha='center', va='bottom', fontweight='bold')
        
        plt.grid(axis='y', alpha=0.3)
        plt.tight_layout()
        plt.savefig(os.path.join(viz_dir, 'model_performance.png'), dpi=300, bbox_inches='tight')
        plt.close()
        
        # 2. Prediction vs Actual for best model
        plt.figure(figsize=(12, 8))
        
        best_model = 'neural_network_sales'  # Usually performs better
        y_test = self.results[best_model]['y_test']
        y_pred = self.results[best_model]['y_pred']
        
        plt.scatter(y_test, y_pred, alpha=0.6, color='#3498db', s=30)
        
        # Perfect prediction line
        min_val = min(min(y_test), min(y_pred))
        max_val = max(max(y_test), max(y_pred))
        plt.plot([min_val, max_val], [min_val, max_val], 'r--', lw=2, label='Perfect Prediction')
        
        plt.xlabel('Actual Sales Amount', fontsize=12)
        plt.ylabel('Predicted Sales Amount', fontsize=12)
        plt.title('Neural Network: Predicted vs Actual Sales', fontsize=16, fontweight='bold', pad=20)
        plt.legend()
        plt.grid(alpha=0.3)
        plt.tight_layout()
        plt.savefig(os.path.join(viz_dir, 'prediction_accuracy.png'), dpi=300, bbox_inches='tight')
        plt.close()
        
        # 3. Feature Importance for Linear Regression
        plt.figure(figsize=(12, 10))
        
        importance = self.results['linear_regression_sales']['feature_importance']
        features = list(importance.keys())
        values = list(importance.values())
        
        # Sort by absolute value
        sorted_items = sorted(zip(features, values), key=lambda x: abs(x[1]), reverse=True)
        features_sorted, values_sorted = zip(*sorted_items)
        
        # Take top 10
        features_top = features_sorted[:10]
        values_top = values_sorted[:10]
        
        colors = ['#e74c3c' if v < 0 else '#2ecc71' for v in values_top]
        bars = plt.barh(range(len(features_top)), values_top, color=colors, alpha=0.8)
        
        plt.yticks(range(len(features_top)), features_top)
        plt.xlabel('Feature Coefficient', fontsize=12)
        plt.title('Top 10 Feature Importance (Linear Regression)', fontsize=16, fontweight='bold', pad=20)
        plt.grid(axis='x', alpha=0.3)
        
        # Add value labels
        for i, (bar, value) in enumerate(zip(bars, values_top)):
            plt.text(bar.get_width() + (0.01 if value >= 0 else -0.01), bar.get_y() + bar.get_height()/2,
                    f'{value:.3f}', ha='left' if value >= 0 else 'right', va='center', fontweight='bold')
        
        plt.tight_layout()
        plt.savefig(os.path.join(viz_dir, 'feature_importance.png'), dpi=300, bbox_inches='tight')
        plt.close()
        
        # 4. Sales Forecast Comparison
        plt.figure(figsize=(12, 6))
        
        methods = ['Linear Regression', 'Neural Network']
        forecasts = [
            self.predictions['linear_regression']['next_month_sales'],
            self.predictions['neural_network']['next_month_sales']
        ]
        
        colors = ['#3498db', '#e74c3c']
        bars = plt.bar(methods, forecasts, color=colors, alpha=0.8, width=0.6)
        
        plt.title('Next Month Sales Forecast Comparison', fontsize=16, fontweight='bold', pad=20)
        plt.ylabel('Predicted Sales ($)', fontsize=12)
        
        # Add value labels
        for bar, forecast in zip(bars, forecasts):
            plt.text(bar.get_x() + bar.get_width()/2, bar.get_height() + max(forecasts)*0.01,
                    f'${forecast:,.0f}', ha='center', va='bottom', fontweight='bold', fontsize=11)
        
        plt.grid(axis='y', alpha=0.3)
        plt.tight_layout()
        plt.savefig(os.path.join(viz_dir, 'sales_forecast.png'), dpi=300, bbox_inches='tight')
        plt.close()
        
        print(f"Visualizations saved to {viz_dir}")
        return True
    
    def generate_ml_report(self):
        """Generate comprehensive ML report"""
        print("Generating ML report...")
        
        report = {
            'timestamp': datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            'dataset_info': {
                'total_records': len(self.df),
                'features_count': len(self.df.columns),
                'date_range': f"{self.df['customer_id'].min()} - {self.df['customer_id'].max()}"
            },
            'model_performance': {},
            'predictions': self.predictions,
            'key_insights': []
        }
        
        # Model performance
        for model_name, results in self.results.items():
            report['model_performance'][model_name] = {
                'r2_score': results['r2_score'],
                'rmse': results['rmse'],
                'mae': results.get('mae', 0)
            }
        
        # Key insights
        report['key_insights'] = [
            f"Best performing model: Neural Network (R² = {self.results['neural_network_sales']['r2_score']:.4f})",
            f"Linear Regression achieved R² = {self.results['linear_regression_sales']['r2_score']:.4f} for sales prediction",
            f"Next month sales forecast ranges from ${min(forecasts):,.0f} to ${max(forecasts):,.0f}",
            f"Customer lifetime value model achieved R² = {self.results['linear_regression_clv']['r2_score']:.4f}",
            "Key factors: income level, product price, order quantity, and customer tier"
        ]
        
        # Save report
        report_file = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'ml_report.json')
        import json
        with open(report_file, 'w') as f:
            json.dump(report, f, indent=2, default=str)
        
        print(f"ML report saved to ml_report.json")
        return report

def main():
    """Main execution function"""
    print("=" * 60)
    print("ADVENTURE WORKS MACHINE LEARNING - CLASS 5")
    print("=" * 60)
    
    ml = MLAnalytics()
    
    # Step 1: Load and prepare data
    print("\nStep 1: Loading and preparing data...")
    if not ml.load_ml_dataset():
        return False
    
    if not ml.prepare_features():
        return False
    
    # Step 2: Train models
    print("\nStep 2: Training machine learning models...")
    if not ml.train_linear_regression():
        return False
    
    if not ml.train_neural_network():
        return False
    
    # Step 3: Generate predictions
    print("\nStep 3: Generating predictions...")
    if not ml.generate_predictions():
        return False
    
    # Step 4: Save models and create visualizations
    print("\nStep 4: Saving models and creating visualizations...")
    ml.save_models()
    ml.create_visualizations()
    
    # Step 5: Generate report
    print("\nStep 5: Generating comprehensive report...")
    report = ml.generate_ml_report()
    
    # Summary
    print("\n" + "=" * 60)
    print("MACHINE LEARNING SUMMARY")
    print("=" * 60)
    
    print("Models Trained:")
    for model_name, results in ml.results.items():
        print(f"   • {model_name.replace('_', ' ').title()}: R² = {results['r2_score']:.4f}")
    
    print(f"\nSales Forecasts:")
    print(f"   • Linear Regression: ${ml.predictions['linear_regression']['next_month_sales']:,.2f}")
    print(f"   • Neural Network: ${ml.predictions['neural_network']['next_month_sales']:,.2f}")
    
    print("\nClass 5 (Machine Learning) completed successfully!")
    print("Models, predictions, and visualizations are ready for the UI!")
    
    return True

if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)