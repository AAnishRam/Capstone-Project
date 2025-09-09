# Database Configuration
import os
from urllib.parse import quote_plus

class DatabaseConfig:
    """Centralized database configuration"""
    
    HOST = "localhost"
    PORT = 3306
    USER = "root"
    PASSWORD = "Anish@1912"
    DATABASE = "adventureworks"
    
    @classmethod
    def get_connection_url(cls):
        """Get properly formatted connection URL"""
        encoded_password = quote_plus(cls.PASSWORD)
        return f"mysql+pymysql://{cls.USER}:{encoded_password}@{cls.HOST}:{cls.PORT}/{cls.DATABASE}?charset=utf8mb4"
    
    @classmethod
    def get_connection_params(cls):
        """Get connection parameters as dictionary"""
        return {
            'host': cls.HOST,
            'port': cls.PORT,
            'user': cls.USER,
            'password': cls.PASSWORD,
            'database': cls.DATABASE,
            'charset': 'utf8mb4'
        }