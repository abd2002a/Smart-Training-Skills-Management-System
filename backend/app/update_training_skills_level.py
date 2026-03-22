"""One-time script: Update all training skill levels to 5."""
from sqlalchemy import text
from app.core.database import engine

def main():
    with engine.connect() as conn:
        result = conn.execute(text("UPDATE training_skills SET skill_level_gain = 5"))
        conn.commit()
        print(f"Updated {result.rowcount} training skill(s) to level 5.")

if __name__ == "__main__":
    main()
