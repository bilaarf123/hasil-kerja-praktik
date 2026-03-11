import sqlite3
import os

def migrate_db():
    db_path = os.path.join('instance', 'attendance.db')
    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()
    
    try:
        # List all tables
        cursor.execute("SELECT name FROM sqlite_master WHERE type='table'")
        tables = [t[0] for t in cursor.fetchall()]
        print(f"Tables found: {tables}")
        
        # Find the user table (could be 'user' or 'User')
        user_table = None
        for t in tables:
            if t.lower() == 'user':
                user_table = t
                break
        
        if not user_table:
            print("No user table found!")
            return
            
        print(f"Using table: {user_table}")
        
        # Check existing columns
        cursor.execute(f"PRAGMA table_info({user_table})")
        columns = [info[1] for info in cursor.fetchall()]
        print(f"Existing columns: {columns}")
        
        if 'rank' not in columns:
            print("Adding 'rank' column...")
            cursor.execute(f"ALTER TABLE {user_table} ADD COLUMN rank TEXT")
            
        if 'nrp' not in columns:
            print("Adding 'nrp' column...")
            cursor.execute(f"ALTER TABLE {user_table} ADD COLUMN nrp TEXT")
            
        conn.commit()
        print("Database migration completed successfully.")
    except Exception as e:
        print(f"Error migrating database: {e}")
        import traceback
        traceback.print_exc()
        conn.rollback()
    finally:
        conn.close()

if __name__ == "__main__":
    migrate_db()
