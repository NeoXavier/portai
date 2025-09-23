#!/usr/bin/env python3
"""
PortAI Database Initialization Script
Creates SQLite database with all required tables and sample data.
"""

import sqlite3
import os
import sys
from pathlib import Path

def create_database(db_path: str = "portai.db"):
    """Create the database and initialize schema."""
    
    # Ensure db directory exists
    db_dir = Path(db_path).parent
    db_dir.mkdir(exist_ok=True)
    
    # Connect to database (creates it if it doesn't exist)
    print(f"Creating database at: {db_path}")
    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()
    
    try:
        # Read and execute schema
        schema_file = Path(__file__).parent / "schema.sql"
        if not schema_file.exists():
            print(f"Error: Schema file not found at {schema_file}")
            return False
            
        print("Reading schema file...")
        with open(schema_file, 'r') as f:
            schema_sql = f.read()
        
        # Execute schema
        print("Creating tables...")
        cursor.executescript(schema_sql)
        
        # Verify tables were created
        cursor.execute("SELECT name FROM sqlite_master WHERE type='table'")
        tables = cursor.fetchall()
        
        print(f"Created {len(tables)} tables:")
        for table in tables:
            print(f"  - {table[0]}")
        
        # Verify views were created
        cursor.execute("SELECT name FROM sqlite_master WHERE type='view'")
        views = cursor.fetchall()
        
        print(f"Created {len(views)} views:")
        for view in views:
            print(f"  - {view[0]}")
        
        # Check sample data
        cursor.execute("SELECT COUNT(*) FROM stock_symbols")
        symbol_count = cursor.fetchone()[0]
        print(f"Sample data: {symbol_count} stock symbols")
        
        # Commit changes
        conn.commit()
        print("Database initialization completed successfully!")
        
        return True
        
    except sqlite3.Error as e:
        print(f"Database error: {e}")
        conn.rollback()
        return False
        
    except Exception as e:
        print(f"Error: {e}")
        conn.rollback()
        return False
        
    finally:
        conn.close()

def verify_database(db_path: str = "portai.db"):
    """Verify the database structure and sample data."""
    
    if not os.path.exists(db_path):
        print(f"Error: Database file not found at {db_path}")
        return False
    
    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()
    
    try:
        # Check table structure
        required_tables = [
            'historical_prices', 'market_cache', 'user_logs',
            'portfolio_positions', 'portfolio_tx', 'stock_symbols',
            'ml_predictions', 'news_cache'
        ]
        
        cursor.execute("SELECT name FROM sqlite_master WHERE type='table'")
        existing_tables = [row[0] for row in cursor.fetchall()]
        
        missing_tables = set(required_tables) - set(existing_tables)
        if missing_tables:
            print(f"Warning: Missing tables: {missing_tables}")
        else:
            print("✓ All required tables present")
        
        # Check sample data
        cursor.execute("SELECT ticker, company_name FROM stock_symbols LIMIT 5")
        sample_symbols = cursor.fetchall()
        
        print("Sample stock symbols:")
        for ticker, company in sample_symbols:
            print(f"  {ticker}: {company}")
        
        # Check database size
        db_size = os.path.getsize(db_path)
        print(f"Database size: {db_size / 1024:.1f} KB")
        
        return True
        
    except sqlite3.Error as e:
        print(f"Database verification error: {e}")
        return False
        
    finally:
        conn.close()

def main():
    """Main function to initialize database."""
    
    # Default database path
    db_path = "portai.db"
    
    # Allow custom database path via command line argument
    if len(sys.argv) > 1:
        db_path = sys.argv[1]
    
    print("PortAI Database Initialization")
    print("=" * 40)
    
    # Create database
    if create_database(db_path):
        print("\nVerifying database...")
        verify_database(db_path)
        
        print(f"\nDatabase ready at: {os.path.abspath(db_path)}")
        print("You can now run the backend and start using the API!")
        
    else:
        print("Database initialization failed!")
        sys.exit(1)

if __name__ == "__main__":
    main()
