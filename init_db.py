from app import app
from models import db

def init_db():
    with app.app_context():
        # Drop all existing tables
        db.drop_all()
        
        # Create all database tables
        db.create_all()
        
        # Print table schemas
        for table in db.metadata.tables.values():
            print(f"\nTable: {table.name}")
            for column in table.columns:
                print(f"  {column.name}: {column.type} (nullable: {column.nullable})")
        
        print("\nDatabase tables created successfully!")

if __name__ == '__main__':
    init_db() 