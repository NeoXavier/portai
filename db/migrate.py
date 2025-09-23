#!/usr/bin/env python3
"""
PortAI Database Migration Script
Simple migration system for database schema changes.
"""

import sqlite3
import os
import sys
from pathlib import Path
from datetime import datetime

class DatabaseMigrator:
    def __init__(self, db_path: str):
        self.db_path = db_path
        self.migrations_dir = Path(__file__).parent / "migrations"
        self.migrations_dir.mkdir(exist_ok=True)
        
    def ensure_migrations_table(self, cursor):
        """Create migrations table if it doesn't exist."""
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS migrations (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                version TEXT NOT NULL UNIQUE,
                description TEXT NOT NULL,
                applied_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)
    
    def get_applied_migrations(self, cursor):
        """Get list of already applied migrations."""
        cursor.execute("SELECT version FROM migrations ORDER BY applied_at")
        return [row[0] for row in cursor.fetchall()]
    
    def get_pending_migrations(self):
        """Get list of pending migration files."""
        if not self.migrations_dir.exists():
            return []
        
        migration_files = []
        for file in sorted(self.migrations_dir.glob("*.sql")):
            version = file.stem
            migration_files.append((version, file))
        
        return migration_files
    
    def apply_migration(self, cursor, version: str, migration_file: Path):
        """Apply a single migration."""
        try:
            print(f"Applying migration: {version}")
            
            # Read migration SQL
            with open(migration_file, 'r') as f:
                migration_sql = f.read()
            
            # Execute migration
            cursor.executescript(migration_sql)
            
            # Record migration as applied
            cursor.execute(
                "INSERT INTO migrations (version, description) VALUES (?, ?)",
                (version, f"Migration applied from {migration_file.name}")
            )
            
            print(f"✓ Migration {version} applied successfully")
            return True
            
        except Exception as e:
            print(f"✗ Migration {version} failed: {e}")
            return False
    
    def migrate(self):
        """Run all pending migrations."""
        if not os.path.exists(self.db_path):
            print(f"Error: Database not found at {self.db_path}")
            print("Please run 'python db/init.py' first to create the database.")
            return False
        
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        try:
            # Ensure migrations table exists
            self.ensure_migrations_table(cursor)
            
            # Get current state
            applied_migrations = self.get_applied_migrations(cursor)
            pending_migrations = self.get_pending_migrations()
            
            print(f"Applied migrations: {len(applied_migrations)}")
            print(f"Pending migrations: {len(pending_migrations)}")
            
            if not pending_migrations:
                print("No pending migrations.")
                return True
            
            # Apply pending migrations
            print("\nApplying pending migrations...")
            for version, migration_file in pending_migrations:
                if version in applied_migrations:
                    print(f"Skipping {version} (already applied)")
                    continue
                
                if not self.apply_migration(cursor, version, migration_file):
                    conn.rollback()
                    return False
            
            # Commit all migrations
            conn.commit()
            print("\nAll migrations completed successfully!")
            return True
            
        except Exception as e:
            print(f"Migration error: {e}")
            conn.rollback()
            return False
            
        finally:
            conn.close()
    
    def create_migration(self, description: str):
        """Create a new migration file template."""
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        version = f"migration_{timestamp}"
        
        migration_file = self.migrations_dir / f"{version}.sql"
        
        template = f"""-- Migration: {version}
-- Description: {description}
-- Created: {datetime.now().isoformat()}

-- Add your SQL changes here
-- Example:
-- ALTER TABLE table_name ADD COLUMN new_column TEXT;

-- Remember to test your migration before applying!
"""
        
        with open(migration_file, 'w') as f:
            f.write(template)
        
        print(f"Created migration template: {migration_file}")
        print("Edit the file with your schema changes, then run 'python db/migrate.py'")

def main():
    """Main function for migration script."""
    
    if len(sys.argv) < 2:
        print("Usage:")
        print("  python db/migrate.py                    # Apply pending migrations")
        print("  python db/migrate.py create <desc>      # Create new migration")
        return
    
    command = sys.argv[1]
    db_path = "portai.db"
    
    migrator = DatabaseMigrator(db_path)
    
    if command == "create":
        if len(sys.argv) < 3:
            print("Error: Description required for migration creation")
            return
        description = " ".join(sys.argv[2:])
        migrator.create_migration(description)
        
    elif command == "apply":
        migrator.migrate()
        
    else:
        print(f"Unknown command: {command}")
        print("Available commands: create, apply")

if __name__ == "__main__":
    main()
