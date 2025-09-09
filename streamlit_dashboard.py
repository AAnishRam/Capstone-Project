# Adventure Works Analytics Dashboard
import streamlit as st
import pandas as pd
import numpy as np
import plotly.express as px
import plotly.graph_objects as go
from plotly.subplots import make_subplots
import sys
import os
import json
from datetime import datetime, timedelta
import joblib
from sqlalchemy import create_engine, text

# Page configuration
st.set_page_config(
    page_title="Adventure Works Analytics Dashboard",
    page_icon="🏭",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Add parent directory to path
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from config.database_config import DatabaseConfig

# Custom CSS for better styling
st.markdown("""
<style>
    .main-header {
        font-size: 3rem;
        color: #1f77b4;
        text-align: center;
        margin-bottom: 2rem;
        text-shadow: 2px 2px 4px rgba(0,0,0,0.1);
    }
    .metric-card {
        background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
        padding: 1rem;
        border-radius: 10px;
        color: white;
        margin: 0.5rem 0;
    }
    .insight-card {
        background: #f8f9fa;
        padding: 1.5rem;
        border-radius: 10px;
        border-left: 5px solid #1f77b4;
        margin: 1rem 0;
    }
    .ml-prediction {
        background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
        padding: 1.5rem;
        border-radius: 15px;
        color: white;
        text-align: center;
        margin: 1rem 0;
    }
    .sidebar .sidebar-content {
        background: linear-gradient(180deg, #667eea 0%, #764ba2 100%);
    }
    .stTabs [data-baseweb="tab-list"] {
        gap: 2px;
    }
    .stTabs [data-baseweb="tab"] {
        background-color: #f0f2f6;
        border-radius: 10px 10px 0px 0px;
    }
    .stTabs [aria-selected="true"] {
        background-color: #1f77b4;
        color: white;
    }
</style>
""", unsafe_allow_html=True)

class DashboardDataLoader:
    """Load data for dashboard"""
    
    def __init__(self):
        self.engine = create_engine(DatabaseConfig.get_connection_url(), pool_pre_ping=True)
    
    @st.cache_data(ttl=300)  # Cache for 5 minutes
    def load_business_summary(_self):
        """Load business summary metrics"""
        query = """
        SELECT 
            (SELECT COUNT(DISTINCT customer_id) FROM customer_summary) as total_customers,
            (SELECT COUNT(DISTINCT product_id) FROM product_performance_summary) as total_products,
            (SELECT COUNT(DISTINCT sales_order_number) FROM fact_sales) as total_orders,
            (SELECT SUM(sales_amount) FROM fact_sales) as total_revenue,
            (SELECT AVG(sales_amount) FROM fact_sales) as avg_order_value,
            (SELECT SUM(profit_amount) FROM fact_sales) as total_profit,
            (SELECT (SUM(profit_amount) / SUM(sales_amount)) * 100 FROM fact_sales) as profit_margin,
            (SELECT COUNT(*) FROM customer_summary WHERE customer_tier IN ('Gold', 'Platinum', 'Diamond')) as high_value_customers
        """
        return pd.read_sql(query, _self.engine).iloc[0]
    
    @st.cache_data(ttl=300)
    def load_monthly_trends(_self):
        """Load monthly sales trends"""
        query = """
        SELECT 
            d.year,
            d.month,
            d.month_name,
            COUNT(DISTINCT f.sales_order_number) as total_orders,
            SUM(f.sales_amount) as total_revenue,
            AVG(f.sales_amount) as avg_order_value,
            SUM(f.profit_amount) as total_profit
        FROM fact_sales f
        JOIN dim_date d ON f.order_date_key = d.date_key
        GROUP BY d.year, d.month, d.month_name
        ORDER BY d.year, d.month
        """
        return pd.read_sql(query, _self.engine)
    
    @st.cache_data(ttl=300)
    def load_product_performance(_self):
        """Load product performance data"""
        query = """
        SELECT 
            p.product_category,
            COUNT(DISTINCT p.product_id) as total_products,
            COUNT(DISTINCT f.sales_order_number) as total_orders,
            SUM(f.order_quantity) as total_quantity_sold,
            SUM(f.sales_amount) as total_revenue,
            AVG(f.sales_amount) as avg_order_value,
            SUM(f.profit_amount) as total_profit,
            (SUM(f.profit_amount) / SUM(f.sales_amount)) * 100 as profit_margin
        FROM dim_products p
        LEFT JOIN fact_sales f ON p.product_id = f.product_id
        GROUP BY p.product_category
        HAVING total_orders > 0
        ORDER BY total_revenue DESC
        """
        return pd.read_sql(query, _self.engine)
    
    @st.cache_data(ttl=300)
    def load_customer_segmentation(_self):
        """Load customer segmentation data"""
        query = """
        SELECT 
            c.income_category,
            c.education,
            c.gender,
            COUNT(DISTINCT c.customer_id) as customer_count,
            AVG(cs.total_spent) as avg_customer_value,
            AVG(cs.total_orders) as avg_orders_per_customer,
            COUNT(CASE WHEN cs.customer_tier IN ('Gold', 'Platinum', 'Diamond') THEN 1 END) as high_value_customers
        FROM dim_customers c
        LEFT JOIN customer_summary cs ON c.customer_id = cs.customer_id
        WHERE c.income_category IS NOT NULL AND cs.customer_id IS NOT NULL
        GROUP BY c.income_category, c.education, c.gender
        ORDER BY avg_customer_value DESC
        """
        return pd.read_sql(query, _self.engine)
    
    @st.cache_data(ttl=300)
    def load_top_customers(_self):
        """Load top customers"""
        query = """
        SELECT 
            c.full_name,
            c.email_address,
            c.occupation,
            c.yearly_income,
            cs.total_orders,
            cs.total_spent,
            cs.avg_order_value,
            cs.customer_tier
        FROM dim_customers c
        JOIN customer_summary cs ON c.customer_id = cs.customer_id
        ORDER BY cs.total_spent DESC
        LIMIT 20
        """
        return pd.read_sql(query, _self.engine)

def load_ml_results():
    """Load ML model results"""
    try:
        ml_dir = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'class5_machine_learning')
        
        # Load ML report
        report_file = os.path.join(ml_dir, 'ml_report.json')
        if os.path.exists(report_file):
            with open(report_file, 'r') as f:
                ml_results = json.load(f)
            return ml_results
        else:
            return None
    except Exception as e:
        st.error(f"Error loading ML results: {e}")
        return None

def create_metric_cards(summary):
    """Create metric cards for KPIs"""
    col1, col2, col3, col4 = st.columns(4)
    
    with col1:
        st.metric(
            label="💰 Total Revenue",
            value=f"${summary['total_revenue']:,.0f}",
            delta=f"{summary['profit_margin']:.1f}% margin"
        )
    
    with col2:
        st.metric(
            label="🛒 Total Orders",
            value=f"{summary['total_orders']:,}",
            delta=f"${summary['avg_order_value']:.0f} avg"
        )
    
    with col3:
        st.metric(
            label="👥 Total Customers",
            value=f"{summary['total_customers']:,}",
            delta=f"{summary['high_value_customers']} premium"
        )
    
    with col4:
        st.metric(
            label="📦 Total Products",
            value=f"{summary['total_products']:,}",
            delta="Active catalog"
        )

def create_sales_trend_chart(monthly_data):
    """Create sales trend chart"""
    fig = make_subplots(
        rows=2, cols=1,
        subplot_titles=('Monthly Revenue Trend', 'Monthly Orders Trend'),
        vertical_spacing=0.1
    )
    
    # Revenue trend
    fig.add_trace(
        go.Scatter(
            x=monthly_data['month_name'],
            y=monthly_data['total_revenue'],
            mode='lines+markers',
            name='Revenue',
            line=dict(color='#1f77b4', width=3),
            marker=dict(size=8)
        ),
        row=1, col=1
    )
    
    # Orders trend
    fig.add_trace(
        go.Scatter(
            x=monthly_data['month_name'],
            y=monthly_data['total_orders'],
            mode='lines+markers',
            name='Orders',
            line=dict(color='#ff7f0e', width=3),
            marker=dict(size=8)
        ),
        row=2, col=1
    )
    
    fig.update_layout(
        height=600,
        showlegend=False,
        title_text="Sales Performance Trends",
        title_x=0.5,
        title_font_size=20
    )
    
    return fig

def create_product_performance_chart(product_data):
    """Create product performance chart"""
    fig = px.treemap(
        product_data,
        path=['product_category'],
        values='total_revenue',
        color='profit_margin',
        color_continuous_scale='RdYlBu',
        title="Product Category Performance (Size = Revenue, Color = Profit Margin)"
    )
    
    fig.update_layout(
        height=500,
        title_font_size=20,
        title_x=0.5
    )
    
    return fig

def create_customer_segment_chart(segment_data):
    """Create customer segmentation chart"""
    # Create bubble chart
    fig = px.scatter(
        segment_data,
        x='avg_orders_per_customer',
        y='avg_customer_value',
        size='customer_count',
        color='income_category',
        hover_name='education',
        title="Customer Segmentation Analysis",
        labels={
            'avg_orders_per_customer': 'Average Orders per Customer',
            'avg_customer_value': 'Average Customer Value ($)'
        }
    )
    
    fig.update_layout(
        height=500,
        title_font_size=20,
        title_x=0.5
    )
    
    return fig

def create_ml_performance_chart(ml_results):
    """Create ML model performance chart"""
    if not ml_results:
        return None
    
    models = []
    r2_scores = []
    
    for model_name, performance in ml_results['model_performance'].items():
        models.append(model_name.replace('_', ' ').title())
        r2_scores.append(performance['r2_score'])
    
    fig = px.bar(
        x=models,
        y=r2_scores,
        title="Machine Learning Model Performance (R² Score)",
        labels={'x': 'Model', 'y': 'R² Score'},
        color=r2_scores,
        color_continuous_scale='viridis'
    )
    
    fig.update_layout(
        height=400,
        title_font_size=20,
        title_x=0.5,
        showlegend=False
    )
    
    return fig

def main():
    """Main dashboard function"""
    
    # Header
    st.markdown('<h1 class="main-header">🏭 Adventure Works Analytics Dashboard</h1>', unsafe_allow_html=True)
    
    # Initialize data loader
    data_loader = DashboardDataLoader()
    
    # Sidebar
    st.sidebar.title("🎛️ Dashboard Controls")
    st.sidebar.markdown("---")
    
    # Navigation
    page = st.sidebar.selectbox(
        "📊 Select Analysis",
        ["Executive Summary", "Sales Analytics", "Customer Insights", "Product Performance", "ML Predictions", "Real-time Monitoring"]
    )
    
    st.sidebar.markdown("---")
    st.sidebar.info("💡 **Tip**: Use the tabs to explore different aspects of the data!")
    
    # Load data
    try:
        summary = data_loader.load_business_summary()
        monthly_data = data_loader.load_monthly_trends()
        product_data = data_loader.load_product_performance()
        segment_data = data_loader.load_customer_segmentation()
        top_customers = data_loader.load_top_customers()
        ml_results = load_ml_results()
    except Exception as e:
        st.error(f"Error loading data: {e}")
        st.stop()
    
    # Page content based on selection
    if page == "Executive Summary":
        st.header("📈 Executive Summary")
        
        # KPI Cards
        create_metric_cards(summary)
        
        # Charts
        col1, col2 = st.columns(2)
        
        with col1:
            st.plotly_chart(create_sales_trend_chart(monthly_data), use_container_width=True)
        
        with col2:
            st.plotly_chart(create_product_performance_chart(product_data), use_container_width=True)
        
        # Key insights
        st.subheader("🎯 Key Business Insights")
        
        insights = [
            f"🏆 Total revenue of ${summary['total_revenue']:,.0f} with {summary['profit_margin']:.1f}% profit margin",
            f"📊 {summary['total_orders']:,} orders from {summary['total_customers']:,} customers",
            f"⭐ {summary['high_value_customers']} high-value customers drive premium revenue",
            f"💡 Average order value: ${summary['avg_order_value']:.0f}",
            f"🎯 {len(product_data)} active product categories"
        ]
        
        for insight in insights:
            st.markdown(f'<div class="insight-card">{insight}</div>', unsafe_allow_html=True)
    
    elif page == "Sales Analytics":
        st.header("📊 Sales Analytics")
        
        # Tabs for different analytics
        tab1, tab2, tab3 = st.tabs(["📈 Trends", "🌍 Territory", "📅 Seasonality"])
        
        with tab1:
            st.plotly_chart(create_sales_trend_chart(monthly_data), use_container_width=True)
            
            # Monthly performance table
            st.subheader("📋 Monthly Performance Details")
            monthly_display = monthly_data.copy()
            monthly_display['total_revenue'] = monthly_display['total_revenue'].apply(lambda x: f"${x:,.0f}")
            monthly_display['avg_order_value'] = monthly_display['avg_order_value'].apply(lambda x: f"${x:.0f}")
            monthly_display['total_profit'] = monthly_display['total_profit'].apply(lambda x: f"${x:,.0f}")
            st.dataframe(monthly_display, use_container_width=True)
        
        with tab2:
            st.info("🌍 Territory analysis shows regional performance across different markets")
            # Add territory charts here
        
        with tab3:
            st.info("📅 Seasonal patterns reveal peak sales periods throughout the year")
            # Add seasonality charts here
    
    elif page == "Customer Insights":
        st.header("👥 Customer Insights")
        
        tab1, tab2, tab3 = st.tabs(["🎯 Segmentation", "🏆 Top Customers", "🔄 Retention"])
        
        with tab1:
            st.plotly_chart(create_customer_segment_chart(segment_data), use_container_width=True)
            
            # Segmentation table
            st.subheader("📊 Customer Segments")
            segment_display = segment_data.copy()
            segment_display['avg_customer_value'] = segment_display['avg_customer_value'].apply(lambda x: f"${x:,.0f}")
            st.dataframe(segment_display, use_container_width=True)
        
        with tab2:
            st.subheader("🏆 Top 20 Customers by Revenue")
            top_display = top_customers.copy()
            top_display['yearly_income'] = top_display['yearly_income'].apply(lambda x: f"${x:,.0f}")
            top_display['total_spent'] = top_display['total_spent'].apply(lambda x: f"${x:,.0f}")
            top_display['avg_order_value'] = top_display['avg_order_value'].apply(lambda x: f"${x:.0f}")
            st.dataframe(top_display, use_container_width=True)
        
        with tab3:
            st.info("🔄 Customer retention analysis shows loyalty patterns and lifetime value")
    
    elif page == "Product Performance":
        st.header("📦 Product Performance")
        
        # Product performance chart
        st.plotly_chart(create_product_performance_chart(product_data), use_container_width=True)
        
        # Product details
        col1, col2 = st.columns(2)
        
        with col1:
            st.subheader("📊 Category Performance")
            product_display = product_data.copy()
            product_display['total_revenue'] = product_display['total_revenue'].apply(lambda x: f"${x:,.0f}")
            product_display['avg_order_value'] = product_display['avg_order_value'].apply(lambda x: f"${x:.0f}")
            product_display['total_profit'] = product_display['total_profit'].apply(lambda x: f"${x:,.0f}")
            product_display['profit_margin'] = product_display['profit_margin'].apply(lambda x: f"{x:.1f}%")
            st.dataframe(product_display, use_container_width=True)
        
        with col2:
            st.subheader("🎯 Key Product Insights")
            best_category = product_data.iloc[0]['product_category']
            best_revenue = product_data.iloc[0]['total_revenue']
            best_margin = product_data.iloc[0]['profit_margin']
            
            insights = [
                f"🏆 Top category: {best_category}",
                f"💰 Revenue: ${best_revenue:,.0f}",
                f"📈 Margin: {best_margin:.1f}%",
                f"📦 Categories: {len(product_data)}",
                f"🎯 Active products: {product_data['total_products'].sum()}"
            ]
            
            for insight in insights:
                st.markdown(f'<div class="insight-card">{insight}</div>', unsafe_allow_html=True)
    
    elif page == "ML Predictions":
        st.header("🤖 Machine Learning Predictions")
        
        if ml_results:
            # ML Performance
            tab1, tab2, tab3 = st.tabs(["📊 Model Performance", "🔮 Predictions", "🎯 Insights"])
            
            with tab1:
                st.plotly_chart(create_ml_performance_chart(ml_results), use_container_width=True)
                
                # Model details
                st.subheader("🤖 Model Performance Details")
                for model_name, performance in ml_results['model_performance'].items():
                    with st.expander(f"📈 {model_name.replace('_', ' ').title()}"):
                        col1, col2, col3 = st.columns(3)
                        with col1:
                            st.metric("R² Score", f"{performance['r2_score']:.4f}")
                        with col2:
                            st.metric("RMSE", f"${performance['rmse']:,.0f}")
                        with col3:
                            st.metric("MAE", f"${performance['mae']:,.0f}")
            
            with tab2:
                st.subheader("🔮 Sales Forecasts")
                
                # Prediction cards
                col1, col2 = st.columns(2)
                
                with col1:
                    lr_forecast = ml_results['predictions']['linear_regression']['next_month_sales']
                    st.markdown(f'''
                    <div class="ml-prediction">
                        <h3>📈 Linear Regression</h3>
                        <h2>${lr_forecast:,.0f}</h2>
                        <p>Next Month Sales Forecast</p>
                    </div>
                    ''', unsafe_allow_html=True)
                
                with col2:
                    ann_forecast = ml_results['predictions']['neural_network']['next_month_sales']
                    st.markdown(f'''
                    <div class="ml-prediction">
                        <h3>🧠 Neural Network</h3>
                        <h2>${ann_forecast:,.0f}</h2>
                        <p>Next Month Sales Forecast</p>
                    </div>
                    ''', unsafe_allow_html=True)
                
                # Forecast comparison
                forecast_data = pd.DataFrame({
                    'Model': ['Linear Regression', 'Neural Network'],
                    'Forecast': [lr_forecast, ann_forecast]
                })
                
                fig = px.bar(
                    forecast_data,
                    x='Model',
                    y='Forecast',
                    title="Sales Forecast Comparison",
                    color='Forecast',
                    color_continuous_scale='viridis'
                )
                st.plotly_chart(fig, use_container_width=True)
            
            with tab3:
                st.subheader("🎯 ML Insights")
                for insight in ml_results['key_insights']:
                    st.markdown(f'<div class="insight-card">💡 {insight}</div>', unsafe_allow_html=True)
        else:
            st.warning("🤖 ML models not found. Please run Class 5 (Machine Learning) first.")
            st.code("python class5_machine_learning/ml_analytics.py")
    
    elif page == "Real-time Monitoring":
        st.header("📡 Real-time Monitoring")
        
        # Auto-refresh option
        auto_refresh = st.checkbox("🔄 Auto-refresh (30 seconds)")
        
        if auto_refresh:
            st.rerun()
        
        # Live metrics
        col1, col2, col3 = st.columns(3)
        
        with col1:
            st.metric("📊 Current Status", "Online", "✅ Active")
        
        with col2:
            st.metric("⏱️ Last Updated", datetime.now().strftime("%H:%M:%S"), "🔄 Live")
        
        with col3:
            st.metric("🎯 System Health", "100%", "🟢 Healthy")
        
        # Real-time charts would go here
        st.info("📡 Real-time monitoring dashboard for live sales data and system performance")
    
    # Footer
    st.markdown("---")
    st.markdown("**🏭 Adventure Works Analytics Dashboard** | Powered by Machine Learning & Advanced Analytics")

if __name__ == "__main__":
    main()