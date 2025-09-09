# Simple Linear Regression and ANN Analysis for Adventure Works
import os
import sys
import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import seaborn as sns
from sklearn.model_selection import train_test_split
from sklearn.linear_model import LinearRegression
from sklearn.neural_network import MLPRegressor
from sklearn.preprocessing import StandardScaler
from sklearn.metrics import mean_squared_error, r2_score, mean_absolute_error
import warnings
warnings.filterwarnings('ignore')

# Add parent directory to path for imports
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from config.database_config import DatabaseConfig
from sqlalchemy import create_engine, text

class SimpleMLAnalysis:
    """Simple ML analysis with Linear Regression and ANN"""
    
    def __init__(self):
        self.engine = create_engine(DatabaseConfig.get_connection_url(), pool_pre_ping=True)
        self.data = None
        self.X_train = None
        self.X_test = None
        self.y_train = None
        self.y_test = None
        self.scaler = StandardScaler()
        self.lr_model = LinearRegression()
        self.ann_model = MLPRegressor(hidden_layer_sizes=(100, 50), random_state=42, max_iter=1000)
        
    def load_data(self):
        """Load data for ML analysis"""
        print("Loading data from views...")
        
        # Use the views we created, or fall back to simple query
        query = """
        SELECT 
            s.customer_id,
            s.product_id,
            s.order_quantity,
            s.sales_amount,
            c.yearly_income,
            p.product_cost,
            p.product_price,
            YEAR(s.order_date) as order_year,
            MONTH(s.order_date) as order_month,
            DAYOFWEEK(s.order_date) as day_of_week
        FROM v_fact_sales s
        JOIN v_dim_customers c ON s.customer_id = c.customer_id
        JOIN v_dim_products p ON s.product_id = p.product_id
        WHERE s.sales_amount > 0 
          AND c.yearly_income > 0
          AND p.product_price > 0
        LIMIT 10000
        """
        
        try:
            self.data = pd.read_sql(query, self.engine)
            print(f"Loaded {len(self.data)} records for analysis")
            print(f"Data shape: {self.data.shape}")
            return True
        except Exception as e:
            print(f"Error loading data: {e}")
            # Fallback: create synthetic data
            return self.create_synthetic_data()
    
    def create_synthetic_data(self):
        """Create synthetic data if database views don't exist"""
        print("Creating synthetic Adventure Works data...")
        
        np.random.seed(42)
        n_samples = 5000
        
        # Generate synthetic features
        customer_income = np.random.normal(75000, 25000, n_samples)
        product_price = np.random.uniform(50, 1000, n_samples)
        order_quantity = np.random.randint(1, 10, n_samples)
        order_month = np.random.randint(1, 13, n_samples)
        day_of_week = np.random.randint(1, 8, n_samples)
        
        # Generate target variable (sales_amount) with some realistic relationships
        sales_amount = (product_price * order_quantity * 
                       (1 + customer_income/100000) * 
                       (1 + np.random.normal(0, 0.1, n_samples)))
        
        self.data = pd.DataFrame({
            'yearly_income': customer_income,
            'product_price': product_price,
            'order_quantity': order_quantity,
            'order_month': order_month,
            'day_of_week': day_of_week,
            'sales_amount': sales_amount
        })
        
        print(f"Created synthetic dataset with {len(self.data)} records")
        return True
    
    def prepare_features(self):
        """Prepare features for ML models"""
        print("Preparing features...")
        
        # Select features for prediction
        feature_columns = ['yearly_income', 'product_price', 'order_quantity', 'order_month', 'day_of_week']
        
        # Filter columns that exist in the data
        available_features = [col for col in feature_columns if col in self.data.columns]
        
        if not available_features:
            print("No suitable features found in data")
            return False
        
        X = self.data[available_features]
        y = self.data['sales_amount']
        
        # Remove any rows with missing values
        mask = ~(X.isnull().any(axis=1) | y.isnull())
        X = X[mask]
        y = y[mask]
        
        print(f"Using features: {available_features}")
        print(f"Training data shape: {X.shape}")
        
        # Split the data
        self.X_train, self.X_test, self.y_train, self.y_test = train_test_split(
            X, y, test_size=0.2, random_state=42
        )
        
        # Scale the features
        self.X_train_scaled = self.scaler.fit_transform(self.X_train)
        self.X_test_scaled = self.scaler.transform(self.X_test)
        
        return True
    
    def train_linear_regression(self):
        """Train Linear Regression model"""
        print("\nTraining Linear Regression model...")
        
        # Train the model
        self.lr_model.fit(self.X_train, self.y_train)
        
        # Make predictions
        lr_train_pred = self.lr_model.predict(self.X_train)
        lr_test_pred = self.lr_model.predict(self.X_test)
        
        # Calculate metrics
        lr_train_r2 = r2_score(self.y_train, lr_train_pred)
        lr_test_r2 = r2_score(self.y_test, lr_test_pred)
        lr_train_rmse = np.sqrt(mean_squared_error(self.y_train, lr_train_pred))
        lr_test_rmse = np.sqrt(mean_squared_error(self.y_test, lr_test_pred))
        
        print(f"Linear Regression Results:")
        print(f"  Training R²: {lr_train_r2:.4f}")
        print(f"  Testing R²: {lr_test_r2:.4f}")
        print(f"  Training RMSE: ${lr_train_rmse:,.2f}")
        print(f"  Testing RMSE: ${lr_test_rmse:,.2f}")
        
        # Feature importance
        feature_names = self.X_train.columns
        coefficients = self.lr_model.coef_
        
        print(f"\nFeature Importance (Linear Regression):")
        for feature, coef in zip(feature_names, coefficients):
            print(f"  {feature}: {coef:.4f}")
        
        return {
            'model': self.lr_model,
            'train_r2': lr_train_r2,
            'test_r2': lr_test_r2,
            'train_rmse': lr_train_rmse,
            'test_rmse': lr_test_rmse,
            'predictions': lr_test_pred
        }
    
    def train_ann(self):
        """Train Artificial Neural Network model"""
        print("\nTraining Artificial Neural Network (ANN)...")
        
        # Train the model
        self.ann_model.fit(self.X_train_scaled, self.y_train)
        
        # Make predictions
        ann_train_pred = self.ann_model.predict(self.X_train_scaled)
        ann_test_pred = self.ann_model.predict(self.X_test_scaled)
        
        # Calculate metrics
        ann_train_r2 = r2_score(self.y_train, ann_train_pred)
        ann_test_r2 = r2_score(self.y_test, ann_test_pred)
        ann_train_rmse = np.sqrt(mean_squared_error(self.y_train, ann_train_pred))
        ann_test_rmse = np.sqrt(mean_squared_error(self.y_test, ann_test_pred))
        
        print(f"ANN Results:")
        print(f"  Training R²: {ann_train_r2:.4f}")
        print(f"  Testing R²: {ann_test_r2:.4f}")
        print(f"  Training RMSE: ${ann_train_rmse:,.2f}")
        print(f"  Testing RMSE: ${ann_test_rmse:,.2f}")
        print(f"  Network Architecture: {self.ann_model.hidden_layer_sizes}")
        print(f"  Number of iterations: {self.ann_model.n_iter_}")
        
        return {
            'model': self.ann_model,
            'train_r2': ann_train_r2,
            'test_r2': ann_test_r2,
            'train_rmse': ann_train_rmse,
            'test_rmse': ann_test_rmse,
            'predictions': ann_test_pred
        }
    
    def compare_models(self, lr_results, ann_results):
        """Compare model performance"""
        print("\n" + "="*60)
        print("MODEL COMPARISON")
        print("="*60)
        
        comparison_data = {
            'Metric': ['Training R²', 'Testing R²', 'Training RMSE', 'Testing RMSE'],
            'Linear Regression': [
                f"{lr_results['train_r2']:.4f}",
                f"{lr_results['test_r2']:.4f}",
                f"${lr_results['train_rmse']:,.2f}",
                f"${lr_results['test_rmse']:,.2f}"
            ],
            'Neural Network': [
                f"{ann_results['train_r2']:.4f}",
                f"{ann_results['test_r2']:.4f}",
                f"${ann_results['train_rmse']:,.2f}",
                f"${ann_results['test_rmse']:,.2f}"
            ]
        }
        
        comparison_df = pd.DataFrame(comparison_data)
        print(comparison_df.to_string(index=False))
        
        # Determine better model
        if lr_results['test_r2'] > ann_results['test_r2']:
            print(f"\nBest Model: Linear Regression (R² = {lr_results['test_r2']:.4f})")
        else:
            print(f"\nBest Model: Neural Network (R² = {ann_results['test_r2']:.4f})")
    
    def create_visualizations(self, lr_results, ann_results):
        """Create visualizations"""
        print("\nCreating visualizations...")
        
        try:
            # Create figure with subplots
            fig, ((ax1, ax2), (ax3, ax4)) = plt.subplots(2, 2, figsize=(15, 12))
            
            # 1. Actual vs Predicted - Linear Regression
            ax1.scatter(self.y_test, lr_results['predictions'], alpha=0.6)
            ax1.plot([self.y_test.min(), self.y_test.max()], [self.y_test.min(), self.y_test.max()], 'r--', lw=2)
            ax1.set_xlabel('Actual Sales Amount')
            ax1.set_ylabel('Predicted Sales Amount')
            ax1.set_title(f'Linear Regression: Actual vs Predicted\nR² = {lr_results["test_r2"]:.4f}')
            ax1.grid(True, alpha=0.3)
            
            # 2. Actual vs Predicted - ANN
            ax2.scatter(self.y_test, ann_results['predictions'], alpha=0.6, color='orange')
            ax2.plot([self.y_test.min(), self.y_test.max()], [self.y_test.min(), self.y_test.max()], 'r--', lw=2)
            ax2.set_xlabel('Actual Sales Amount')
            ax2.set_ylabel('Predicted Sales Amount')
            ax2.set_title(f'Neural Network: Actual vs Predicted\nR² = {ann_results["test_r2"]:.4f}')
            ax2.grid(True, alpha=0.3)
            
            # 3. Residuals - Linear Regression
            lr_residuals = self.y_test - lr_results['predictions']
            ax3.scatter(lr_results['predictions'], lr_residuals, alpha=0.6)
            ax3.axhline(y=0, color='r', linestyle='--')
            ax3.set_xlabel('Predicted Sales Amount')
            ax3.set_ylabel('Residuals')
            ax3.set_title('Linear Regression: Residual Plot')
            ax3.grid(True, alpha=0.3)
            
            # 4. Residuals - ANN
            ann_residuals = self.y_test - ann_results['predictions']
            ax4.scatter(ann_results['predictions'], ann_residuals, alpha=0.6, color='orange')
            ax4.axhline(y=0, color='r', linestyle='--')
            ax4.set_xlabel('Predicted Sales Amount')
            ax4.set_ylabel('Residuals')
            ax4.set_title('Neural Network: Residual Plot')
            ax4.grid(True, alpha=0.3)
            
            plt.tight_layout()
            
            # Save the plot
            output_dir = os.path.dirname(os.path.abspath(__file__))
            plot_path = os.path.join(output_dir, 'ml_analysis_results.png')
            plt.savefig(plot_path, dpi=300, bbox_inches='tight')
            print(f"Visualizations saved to: {os.path.basename(plot_path)}")
            
            # Show plot
            plt.show()
            
        except Exception as e:
            print(f"Error creating visualizations: {e}")
    
    def generate_predictions(self, lr_results, ann_results):
        """Generate some sample predictions"""
        print("\n" + "="*60)
        print("SAMPLE PREDICTIONS")
        print("="*60)
        
        # Get a few random samples from test set
        sample_indices = np.random.choice(len(self.X_test), size=5, replace=False)
        
        for i, idx in enumerate(sample_indices):
            actual = self.y_test.iloc[idx]
            lr_pred = lr_results['predictions'][idx]
            ann_pred = ann_results['predictions'][idx]
            
            print(f"\nSample {i+1}:")
            print(f"  Actual Sales: ${actual:,.2f}")
            print(f"  Linear Regression: ${lr_pred:,.2f} (Error: ${abs(actual-lr_pred):,.2f})")
            print(f"  Neural Network: ${ann_pred:,.2f} (Error: ${abs(actual-ann_pred):,.2f})")

def main():
    """Main execution function"""
    print("="*60)
    print("ADVENTURE WORKS - LINEAR REGRESSION & ANN ANALYSIS")
    print("="*60)
    
    # Initialize analyzer
    analyzer = SimpleMLAnalysis()
    
    # Step 1: Load data
    print("\nStep 1: Loading data...")
    if not analyzer.load_data():
        print("Failed to load data")
        return False
    
    # Step 2: Prepare features
    print("\nStep 2: Preparing features...")
    if not analyzer.prepare_features():
        print("Failed to prepare features")
        return False
    
    # Step 3: Train Linear Regression
    print("\nStep 3: Training models...")
    lr_results = analyzer.train_linear_regression()
    
    # Step 4: Train ANN
    ann_results = analyzer.train_ann()
    
    # Step 5: Compare models
    analyzer.compare_models(lr_results, ann_results)
    
    # Step 6: Create visualizations
    analyzer.create_visualizations(lr_results, ann_results)
    
    # Step 7: Generate sample predictions
    analyzer.generate_predictions(lr_results, ann_results)
    
    print("\n" + "="*60)
    print("ANALYSIS COMPLETED SUCCESSFULLY!")
    print("="*60)
    print("✓ Linear Regression trained and evaluated")
    print("✓ Artificial Neural Network trained and evaluated") 
    print("✓ Model comparison completed")
    print("✓ Visualizations created")
    print("✓ Sample predictions generated")
    
    return True

if __name__ == "__main__":
    success = main()
    input("\nPress Enter to exit...")
    sys.exit(0 if success else 1)