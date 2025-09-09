# Class 4: Generate Business Insights
import os
import sys
import pandas as pd
from datetime import datetime
from sqlalchemy import create_engine, text

# Add parent directory to path for imports
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from config.database_config import DatabaseConfig

class InsightsGenerator:
    """Generate business insights from Adventure Works data"""
    
    def __init__(self):
        self.engine = create_engine(DatabaseConfig.get_connection_url(), pool_pre_ping=True)
        self.insights = {}
    
    def execute_insight_query(self, insight_name, query):
        """Execute insight query and return results"""
        try:
            df = pd.read_sql(query, self.engine)
            self.insights[insight_name] = df
            return df
        except Exception as e:
            print(f"Error executing {insight_name}: {e}")
            return None
    
    def generate_top_customers_insight(self):
        """Insight 1: Top 10 Customers by Revenue"""
        print("Generating Insight 1: Top Customers by Revenue...")
        
        query = """
        SELECT 
            ROW_NUMBER() OVER (ORDER BY cs.total_spent DESC) as rank_position,
            c.full_name,
            c.email_address,
            c.occupation,
            CONCAT('$', FORMAT(c.yearly_income, 0)) as yearly_income,
            cs.total_orders,
            CONCAT('$', FORMAT(cs.total_spent, 2)) as total_spent,
            CONCAT('$', FORMAT(cs.avg_order_value, 2)) as avg_order_value,
            cs.customer_tier,
            COALESCE(cs.customer_lifetime_days, 0) as customer_lifetime_days
        FROM dim_customers c
        JOIN customer_summary cs ON c.customer_id = cs.customer_id
        ORDER BY cs.total_spent DESC
        LIMIT 10
        """
        
        df = self.execute_insight_query("Top Customers", query)
        if df is not None:
            print(f"   Top customer spent: {df.iloc[0]['total_spent']}")
            print(f"   Average of top 10: ${df['total_spent'].str.replace('$', '').str.replace(',', '').astype(float).mean():,.2f}")
        
        return df
    
    def generate_monthly_trends_insight(self):
        """Insight 2: Monthly Sales Trends"""
        print("Generating Insight 2: Monthly Sales Trends...")
        
        query = """
        SELECT 
            d.year,
            d.month,
            d.month_name,
            COUNT(DISTINCT f.sales_order_number) as total_orders,
            CONCAT('$', FORMAT(SUM(f.sales_amount), 2)) as total_revenue,
            CONCAT('$', FORMAT(AVG(f.sales_amount), 2)) as avg_order_value,
            CONCAT('$', FORMAT(SUM(f.profit_amount), 2)) as total_profit,
            CONCAT(ROUND((SUM(f.profit_amount) / SUM(f.sales_amount)) * 100, 2), '%') as profit_margin
        FROM fact_sales f
        JOIN dim_date d ON f.order_date_key = d.date_key
        GROUP BY d.year, d.month, d.month_name
        ORDER BY d.year, d.month
        """
        
        df = self.execute_insight_query("Monthly Trends", query)
        if df is not None:
            print(f"   Total months analyzed: {len(df)}")
            if len(df) > 0:
                revenue_values = df['total_revenue'].str.replace('$', '').str.replace(',', '').astype(float)
                print(f"   Best month revenue: ${revenue_values.max():,.2f}")
                print(f"   Average monthly revenue: ${revenue_values.mean():,.2f}")
        
        return df
    
    def generate_product_category_insight(self):
        """Insight 3: Product Category Performance"""
        print("Generating Insight 3: Product Category Performance...")
        
        query = """
        SELECT 
            p.product_category,
            COUNT(DISTINCT p.product_id) as total_products,
            COUNT(DISTINCT f.sales_order_number) as total_orders,
            SUM(f.order_quantity) as total_quantity_sold,
            CONCAT('$', FORMAT(SUM(f.sales_amount), 2)) as total_revenue,
            CONCAT('$', FORMAT(AVG(f.sales_amount), 2)) as avg_order_value,
            CONCAT('$', FORMAT(SUM(f.profit_amount), 2)) as total_profit,
            CONCAT(ROUND((SUM(f.profit_amount) / SUM(f.sales_amount)) * 100, 2), '%') as profit_margin,
            RANK() OVER (ORDER BY SUM(f.sales_amount) DESC) as revenue_rank
        FROM dim_products p
        LEFT JOIN fact_sales f ON p.product_id = f.product_id
        GROUP BY p.product_category
        HAVING total_orders > 0
        ORDER BY SUM(f.sales_amount) DESC
        """
        
        df = self.execute_insight_query("Product Categories", query)
        if df is not None:
            print(f"   Categories analyzed: {len(df)}")
            if len(df) > 0:
                print(f"   Top category: {df.iloc[0]['product_category']}")
                print(f"   Top category revenue: {df.iloc[0]['total_revenue']}")
        
        return df
    
    def generate_customer_segmentation_insight(self):
        """Insight 4: Customer Segmentation"""
        print("Generating Insight 4: Customer Segmentation...")
        
        query = """
        SELECT 
            c.income_category,
            c.education,
            c.gender,
            COUNT(DISTINCT c.customer_id) as customer_count,
            CONCAT('$', FORMAT(AVG(cs.total_spent), 2)) as avg_customer_value,
            ROUND(AVG(cs.total_orders), 1) as avg_orders_per_customer,
            CONCAT('$', FORMAT(AVG(cs.avg_order_value), 2)) as avg_order_value,
            COUNT(CASE WHEN cs.customer_tier IN ('Gold', 'Platinum', 'Diamond') THEN 1 END) as high_value_customers,
            CONCAT(ROUND((COUNT(CASE WHEN cs.customer_tier IN ('Gold', 'Platinum', 'Diamond') THEN 1 END) / 
                   COUNT(DISTINCT c.customer_id)) * 100, 2), '%') as high_value_percentage
        FROM dim_customers c
        LEFT JOIN customer_summary cs ON c.customer_id = cs.customer_id
        WHERE c.income_category IS NOT NULL AND cs.customer_id IS NOT NULL
        GROUP BY c.income_category, c.education, c.gender
        ORDER BY AVG(cs.total_spent) DESC
        """
        
        df = self.execute_insight_query("Customer Segmentation", query)
        if df is not None:
            print(f"   Segments analyzed: {len(df)}")
            if len(df) > 0:
                print(f"   Highest value segment: {df.iloc[0]['income_category']} - {df.iloc[0]['education']}")
        
        return df
    
    def generate_seasonal_patterns_insight(self):
        """Insight 5: Seasonal Sales Patterns"""
        print("Generating Insight 5: Seasonal Sales Patterns...")
        
        query = """
        SELECT 
            d.quarter,
            CASE d.quarter
                WHEN 1 THEN 'Q1 (Jan-Mar)'
                WHEN 2 THEN 'Q2 (Apr-Jun)'
                WHEN 3 THEN 'Q3 (Jul-Sep)'
                WHEN 4 THEN 'Q4 (Oct-Dec)'
            END as quarter_name,
            COUNT(DISTINCT f.sales_order_number) as total_orders,
            CONCAT('$', FORMAT(SUM(f.sales_amount), 2)) as total_revenue,
            CONCAT('$', FORMAT(AVG(f.sales_amount), 2)) as avg_order_value,
            RANK() OVER (ORDER BY SUM(f.sales_amount) DESC) as revenue_rank,
            CONCAT(ROUND((SUM(f.sales_amount) / (SELECT SUM(sales_amount) FROM fact_sales)) * 100, 2), '%') as revenue_percentage
        FROM fact_sales f
        JOIN dim_date d ON f.order_date_key = d.date_key
        GROUP BY d.quarter
        ORDER BY d.quarter
        """
        
        df = self.execute_insight_query("Seasonal Patterns", query)
        if df is not None:
            print(f"   Quarters analyzed: {len(df)}")
            if len(df) > 0:
                best_quarter = df.loc[df['revenue_rank'] == 1, 'quarter_name'].iloc[0]
                print(f"   Best performing quarter: {best_quarter}")
        
        return df
    
    def generate_territory_performance_insight(self):
        """Insight 6: Territory Performance"""
        print("Generating Insight 6: Territory Performance...")
        
        query = """
        SELECT 
            t.region,
            t.country,
            COUNT(DISTINCT f.customer_id) as unique_customers,
            COUNT(DISTINCT f.sales_order_number) as total_orders,
            CONCAT('$', FORMAT(SUM(f.sales_amount), 2)) as total_revenue,
            CONCAT('$', FORMAT(AVG(f.sales_amount), 2)) as avg_order_value,
            CONCAT('$', FORMAT(SUM(f.profit_amount), 2)) as total_profit,
            CONCAT(ROUND((SUM(f.profit_amount) / SUM(f.sales_amount)) * 100, 2), '%') as profit_margin,
            RANK() OVER (ORDER BY SUM(f.sales_amount) DESC) as revenue_rank
        FROM dim_sales_territory t
        LEFT JOIN fact_sales f ON t.territory_id = f.territory_id
        GROUP BY t.region, t.country
        HAVING total_orders > 0
        ORDER BY SUM(f.sales_amount) DESC
        """
        
        df = self.execute_insight_query("Territory Performance", query)
        if df is not None:
            print(f"   Territories analyzed: {len(df)}")
            if len(df) > 0:
                print(f"   Top territory: {df.iloc[0]['region']} - {df.iloc[0]['country']}")
        
        return df
    
    def generate_top_products_insight(self):
        """Insight 7: Top Performing Products"""
        print("Generating Insight 7: Top Performing Products...")
        
        query = """
        SELECT 
            ROW_NUMBER() OVER (ORDER BY ps.total_revenue DESC) as rank_position,
            LEFT(p.product_name, 50) as product_name,
            p.product_category,
            p.product_subcategory,
            p.price_category,
            ps.total_orders,
            ps.total_quantity_sold,
            CONCAT('$', FORMAT(ps.total_revenue, 2)) as total_revenue,
            CONCAT('$', FORMAT(ps.avg_order_value, 2)) as avg_order_value,
            CONCAT('$', FORMAT(ps.total_profit, 2)) as total_profit,
            CONCAT(ROUND(ps.profit_margin_percent, 2), '%') as profit_margin,
            ps.performance_category
        FROM dim_products p
        JOIN product_performance_summary ps ON p.product_id = ps.product_id
        ORDER BY ps.total_revenue DESC
        LIMIT 15
        """
        
        df = self.execute_insight_query("Top Products", query)
        if df is not None:
            print(f"   Top products analyzed: {len(df)}")
            if len(df) > 0:
                print(f"   #1 Product: {df.iloc[0]['product_name']}")
                print(f"   #1 Revenue: {df.iloc[0]['total_revenue']}")
        
        return df
    
    def generate_customer_retention_insight(self):
        """Insight 8: Customer Retention Analysis"""
        print("Generating Insight 8: Customer Retention Analysis...")
        
        query = """
        SELECT 
            CASE 
                WHEN cs.customer_lifetime_days = 0 THEN 'One-time Purchase'
                WHEN cs.customer_lifetime_days BETWEEN 1 AND 30 THEN '1-30 Days'
                WHEN cs.customer_lifetime_days BETWEEN 31 AND 90 THEN '31-90 Days'
                WHEN cs.customer_lifetime_days BETWEEN 91 AND 180 THEN '91-180 Days'
                WHEN cs.customer_lifetime_days BETWEEN 181 AND 365 THEN '181-365 Days'
                WHEN cs.customer_lifetime_days > 365 THEN '365+ Days'
                ELSE 'Unknown'
            END as retention_period,
            COUNT(DISTINCT cs.customer_id) as customer_count,
            ROUND(AVG(cs.total_orders), 1) as avg_orders,
            CONCAT('$', FORMAT(AVG(cs.total_spent), 2)) as avg_revenue,
            CONCAT('$', FORMAT(AVG(cs.avg_order_value), 2)) as avg_order_value,
            CONCAT(ROUND((COUNT(DISTINCT cs.customer_id) / (SELECT COUNT(*) FROM customer_summary)) * 100, 2), '%') as percentage_of_customers
        FROM customer_summary cs
        GROUP BY 
            CASE 
                WHEN cs.customer_lifetime_days = 0 THEN 'One-time Purchase'
                WHEN cs.customer_lifetime_days BETWEEN 1 AND 30 THEN '1-30 Days'
                WHEN cs.customer_lifetime_days BETWEEN 31 AND 90 THEN '31-90 Days'
                WHEN cs.customer_lifetime_days BETWEEN 91 AND 180 THEN '91-180 Days'
                WHEN cs.customer_lifetime_days BETWEEN 181 AND 365 THEN '181-365 Days'
                WHEN cs.customer_lifetime_days > 365 THEN '365+ Days'
                ELSE 'Unknown'
            END
        ORDER BY AVG(cs.total_spent) DESC
        """
        
        df = self.execute_insight_query("Customer Retention", query)
        if df is not None:
            print(f"   Retention periods analyzed: {len(df)}")
            if len(df) > 0:
                one_time = df[df['retention_period'] == 'One-time Purchase']
                if not one_time.empty:
                    print(f"   One-time customers: {one_time.iloc[0]['percentage_of_customers']}")
        
        return df
    
    def generate_day_of_week_insight(self):
        """Insight 9: Day of Week Sales Analysis"""
        print("Generating Insight 9: Day of Week Sales Analysis...")
        
        query = """
        SELECT 
            d.day_of_week,
            d.day_name,
            CASE WHEN d.is_weekend THEN 'Weekend' ELSE 'Weekday' END as day_type,
            COUNT(DISTINCT f.sales_order_number) as total_orders,
            CONCAT('$', FORMAT(SUM(f.sales_amount), 2)) as total_revenue,
            CONCAT('$', FORMAT(AVG(f.sales_amount), 2)) as avg_order_value,
            COUNT(DISTINCT f.customer_id) as unique_customers,
            CONCAT(ROUND((SUM(f.sales_amount) / (SELECT SUM(sales_amount) FROM fact_sales)) * 100, 2), '%') as revenue_percentage,
            RANK() OVER (ORDER BY SUM(f.sales_amount) DESC) as revenue_rank
        FROM fact_sales f
        JOIN dim_date d ON f.order_date_key = d.date_key
        GROUP BY d.day_of_week, d.day_name, d.is_weekend
        ORDER BY d.day_of_week
        """
        
        df = self.execute_insight_query("Day of Week", query)
        if df is not None:
            print(f"   Days analyzed: {len(df)}")
            if len(df) > 0:
                best_day = df.loc[df['revenue_rank'] == 1, 'day_name'].iloc[0]
                print(f"   Best sales day: {best_day}")
        
        return df
    
    def generate_price_income_insight(self):
        """Insight 10: Price Category vs Customer Income"""
        print("Generating Insight 10: Price vs Income Analysis...")
        
        query = """
        SELECT 
            p.price_category,
            c.income_category,
            COUNT(DISTINCT f.sales_order_number) as total_orders,
            COUNT(DISTINCT f.customer_id) as unique_customers,
            CONCAT('$', FORMAT(SUM(f.sales_amount), 2)) as total_revenue,
            CONCAT('$', FORMAT(AVG(f.sales_amount), 2)) as avg_order_value,
            SUM(f.order_quantity) as total_quantity,
            CONCAT(ROUND((SUM(f.sales_amount) / (SELECT SUM(sales_amount) FROM fact_sales WHERE EXISTS (SELECT 1 FROM dim_products dp JOIN dim_customers dc WHERE dp.product_id = fact_sales.product_id AND dc.customer_id = fact_sales.customer_id AND dp.price_category IS NOT NULL AND dc.income_category IS NOT NULL))) * 100, 2), '%') as revenue_percentage
        FROM fact_sales f
        JOIN dim_products p ON f.product_id = p.product_id
        JOIN dim_customers c ON f.customer_id = c.customer_id
        WHERE p.price_category IS NOT NULL AND c.income_category IS NOT NULL
        GROUP BY p.price_category, c.income_category
        ORDER BY SUM(f.sales_amount) DESC
        """
        
        df = self.execute_insight_query("Price vs Income", query)
        if df is not None:
            print(f"   Price-Income combinations: {len(df)}")
            if len(df) > 0:
                top_combo = df.iloc[0]
                print(f"   Top combination: {top_combo['price_category']} products + {top_combo['income_category']} income")
        
        return df
    
    def generate_business_summary(self):
        """Generate overall business summary"""
        print("Generating Business Summary...")
        
        query = """
        SELECT 
            (SELECT COUNT(DISTINCT customer_id) FROM customer_summary) as total_customers,
            (SELECT COUNT(DISTINCT product_id) FROM product_performance_summary) as total_products,
            (SELECT COUNT(DISTINCT sales_order_number) FROM fact_sales) as total_orders,
            CONCAT('$', FORMAT((SELECT SUM(sales_amount) FROM fact_sales), 2)) as total_revenue,
            CONCAT('$', FORMAT((SELECT AVG(sales_amount) FROM fact_sales), 2)) as avg_order_value,
            CONCAT('$', FORMAT((SELECT SUM(profit_amount) FROM fact_sales), 2)) as total_profit,
            CONCAT(ROUND((SELECT (SUM(profit_amount) / SUM(sales_amount)) * 100 FROM fact_sales), 2), '%') as overall_profit_margin,
            (SELECT COUNT(*) FROM customer_summary WHERE customer_tier IN ('Gold', 'Platinum', 'Diamond')) as high_value_customers,
            (SELECT p.product_category FROM dim_products p JOIN product_performance_summary ps ON p.product_id = ps.product_id ORDER BY ps.total_revenue DESC LIMIT 1) as top_product_category,
            (SELECT t.region FROM dim_sales_territory t JOIN fact_sales f ON t.territory_id = f.territory_id GROUP BY t.region ORDER BY SUM(f.sales_amount) DESC LIMIT 1) as top_region
        """
        
        df = self.execute_insight_query("Business Summary", query)
        return df
    
    def export_insights_to_excel(self):
        """Export all insights to Excel file"""
        output_dir = os.path.dirname(os.path.abspath(__file__))
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        filename = f"Adventure_Works_Insights_{timestamp}.xlsx"
        filepath = os.path.join(output_dir, filename)
        
        try:
            with pd.ExcelWriter(filepath, engine='openpyxl') as writer:
                for sheet_name, df in self.insights.items():
                    if df is not None and not df.empty:
                        # Clean sheet name (Excel has 31 char limit and no special chars)
                        clean_name = sheet_name.replace(" ", "_").replace("/", "_")[:31]
                        df.to_excel(writer, sheet_name=clean_name, index=False)
            
            print(f"Insights exported to: {filename}")
            return filepath
            
        except Exception as e:
            print(f"Error exporting to Excel: {e}")
            return None
    
    def print_insight_summary(self):
        """Print summary of all insights"""
        print("\n" + "=" * 80)
        print("ADVENTURE WORKS BUSINESS INSIGHTS SUMMARY")
        print("=" * 80)
        
        # Business Summary
        if "Business Summary" in self.insights and self.insights["Business Summary"] is not None:
            summary = self.insights["Business Summary"].iloc[0]
            print(f"Total Customers: {summary['total_customers']:,}")
            print(f"Total Products: {summary['total_products']:,}")
            print(f"Total Orders: {summary['total_orders']:,}")
            print(f"Total Revenue: {summary['total_revenue']}")
            print(f"Average Order Value: {summary['avg_order_value']}")
            print(f"Total Profit: {summary['total_profit']}")
            print(f"Overall Profit Margin: {summary['overall_profit_margin']}")
            print(f"High Value Customers: {summary['high_value_customers']:,}")
            print(f"Top Product Category: {summary['top_product_category']}")
            print(f"Top Region: {summary['top_region']}")
        
        print("\nGenerated Insights:")
        for i, (name, df) in enumerate(self.insights.items(), 1):
            if df is not None:
                print(f"   {i:2d}. {name}: {len(df)} records")
            else:
                print(f"   {i:2d}. {name}: Failed")

def main():
    """Main execution function"""
    print("=" * 60)
    print("ADVENTURE WORKS BUSINESS INSIGHTS - CLASS 4")
    print("=" * 60)
    
    generator = InsightsGenerator()
    
    print("\nGenerating 10 Business Insights...")
    print("-" * 60)
    
    # Generate all insights
    generator.generate_business_summary()
    generator.generate_top_customers_insight()
    generator.generate_monthly_trends_insight()
    generator.generate_product_category_insight()
    generator.generate_customer_segmentation_insight()
    generator.generate_seasonal_patterns_insight()
    generator.generate_territory_performance_insight()
    generator.generate_top_products_insight()
    generator.generate_customer_retention_insight()
    generator.generate_day_of_week_insight()
    generator.generate_price_income_insight()
    
    # Export to Excel
    print("\nExporting insights...")
    excel_file = generator.export_insights_to_excel()
    
    # Print summary
    generator.print_insight_summary()
    
    print("\nClass 4 completed successfully!")
    print("All business insights have been generated and exported!")
    
    if excel_file:
        print(f"View detailed insights in: {os.path.basename(excel_file)}")
    
    return True

if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)