# Class 1: Enhanced CSV Loader with Better Error Handling
import os
import time
import socket
import getpass
import traceback
import glob
import pandas as pd
from sqlalchemy import create_engine, text
from sqlalchemy.dialects.mysql import TEXT
import sys
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from config.database_config import DatabaseConfig

class CSVLoader:
    """Enhanced CSV loader with comprehensive audit logging"""
    
    def __init__(self, load_mode="replace"):
        self.load_mode = load_mode
        self.process_name = "enhanced_csv_loader"
        self.audit_table = "etl_audit"
        self.engine = create_engine(DatabaseConfig.get_connection_url(), pool_pre_ping=True)
    
    def ensure_audit_table(self, conn):
        """Create audit table if it doesn't exist"""
        ddl = f"""
        CREATE TABLE IF NOT EXISTS {self.audit_table} (
            audit_id BIGINT AUTO_INCREMENT PRIMARY KEY,
            process_name VARCHAR(128) NOT NULL,
            database_name VARCHAR(128) NOT NULL,
            table_name VARCHAR(128) NOT NULL,
            load_mode ENUM('replace','append') NOT NULL,
            csv_path TEXT,
            records_attempted BIGINT,
            records_inserted BIGINT,
            started_at DATETIME NOT NULL,
            finished_at DATETIME NOT NULL,
            duration_seconds DECIMAL(12,3) NOT NULL,
            status ENUM('SUCCESS','FAIL') NOT NULL,
            error_message TEXT,
            triggered_by VARCHAR(128),
            host_name VARCHAR(128),
            mysql_user VARCHAR(128),
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
        """
        conn.execute(text(ddl))
    
    def validate_csv_file(self, csv_path):
        """Validate CSV file before processing"""
        if not os.path.exists(csv_path):
            raise FileNotFoundError(f"CSV file not found: {csv_path}")
        
        if os.path.getsize(csv_path) == 0:
            raise ValueError(f"CSV file is empty: {csv_path}")
        
        # Try to read first few rows to validate structure
        try:
            df_sample = pd.read_csv(csv_path, nrows=5, encoding="latin-1")
            if len(df_sample.columns) == 0:
                raise ValueError(f"CSV file has no columns: {csv_path}")
        except Exception as e:
            raise ValueError(f"Invalid CSV format: {csv_path} - {str(e)}")
    
    def clean_column_names(self, df):
        """Clean and standardize column names"""
        # Remove special characters and spaces, convert to lowercase
        df.columns = df.columns.str.replace(r'[^a-zA-Z0-9_]', '_', regex=True)
        df.columns = df.columns.str.lower()
        df.columns = df.columns.str.replace(r'_+', '_', regex=True)  # Replace multiple underscores
        df.columns = df.columns.str.strip('_')  # Remove leading/trailing underscores
        return df
    
    def load_csv_to_mysql(self, csv_path, table_name):
        """Load CSV file to MySQL with comprehensive error handling"""
        print(f"Starting load for: {os.path.basename(csv_path)}")
        
        # Validation
        self.validate_csv_file(csv_path)
        
        # Read CSV
        df = pd.read_csv(csv_path, encoding="latin-1", dtype=str, na_filter=False)
        df = self.clean_column_names(df)
        
        attempted = len(df)
        triggered_by = getpass.getuser()
        host_name = socket.gethostname()
        started_ts = time.time()
        mysql_user = None
        
        try:
            with self.engine.begin() as conn:
                mysql_user = conn.execute(text("SELECT CURRENT_USER()")).scalar()
                self.ensure_audit_table(conn)
                
                # Create dtype mapping for all columns as TEXT
                dtype_map = {col: TEXT() for col in df.columns}
                
                # Load data
                df.to_sql(
                    table_name,
                    conn,
                    if_exists=self.load_mode,
                    index=False,
                    dtype=dtype_map,
                    method="multi",
                    chunksize=1000
                )
                
                inserted = attempted
                finished_ts = time.time()
                
                # Log success
                self._log_audit(conn, table_name, csv_path, attempted, inserted, 
                              started_ts, finished_ts, 'SUCCESS', None, 
                              triggered_by, host_name, mysql_user)
                
            print(f"Successfully loaded {attempted} rows into {DatabaseConfig.DATABASE}.{table_name}")
            return True
            
        except Exception as e:
            finished_ts = time.time()
            err = traceback.format_exc(limit=5)
            
            # Log failure
            try:
                with self.engine.begin() as conn:
                    self.ensure_audit_table(conn)
                    if mysql_user is None:
                        mysql_user = conn.execute(text("SELECT CURRENT_USER()")).scalar()
                    
                    self._log_audit(conn, table_name, csv_path, attempted, 0, 
                                  started_ts, finished_ts, 'FAIL', err[:5000], 
                                  triggered_by, host_name, mysql_user)
            except Exception as log_error:
                print(f"Failed to log error: {log_error}")
            
            print(f"Load failed for {os.path.basename(csv_path)}: {str(e)}")
            return False
    
    def _log_audit(self, conn, table_name, csv_path, attempted, inserted, 
                   started_ts, finished_ts, status, error_message, 
                   triggered_by, host_name, mysql_user):
        """Log audit information"""
        conn.execute(
            text(f"""
                INSERT INTO {self.audit_table}
                (process_name, database_name, table_name, load_mode, csv_path,
                 records_attempted, records_inserted, started_at, finished_at,
                 duration_seconds, status, error_message, triggered_by, host_name, mysql_user)
                VALUES
                (:process_name, :database_name, :table_name, :load_mode, :csv_path,
                 :records_attempted, :records_inserted, FROM_UNIXTIME(:started), FROM_UNIXTIME(:finished),
                 :duration, :status, :error_message, :triggered_by, :host_name, :mysql_user)
            """),
            {
                'process_name': self.process_name,
                'database_name': DatabaseConfig.DATABASE,
                'table_name': table_name,
                'load_mode': self.load_mode,
                'csv_path': os.path.abspath(csv_path),
                'records_attempted': attempted,
                'records_inserted': inserted,
                'started': started_ts,
                'finished': finished_ts,
                'duration': round(finished_ts - started_ts, 3),
                'status': status,
                'error_message': error_message,
                'triggered_by': triggered_by,
                'host_name': host_name,
                'mysql_user': mysql_user,
            }
        )
    
    def get_audit_summary(self):
        """Get summary of all loads"""
        with self.engine.connect() as conn:
            result = conn.execute(text(f"""
                SELECT 
                    COUNT(*) as total_loads,
                    SUM(CASE WHEN status = 'SUCCESS' THEN 1 ELSE 0 END) as successful_loads,
                    SUM(CASE WHEN status = 'FAIL' THEN 1 ELSE 0 END) as failed_loads,
                    SUM(records_inserted) as total_records_inserted,
                    ROUND(AVG(duration_seconds), 2) as avg_duration_seconds
                FROM {self.audit_table}
                WHERE process_name = :process_name
            """), {'process_name': self.process_name})
            
            return result.fetchone()