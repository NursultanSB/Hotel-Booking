import psycopg2, os
from psycopg2.extensions import ISOLATION_LEVEL_AUTOCOMMIT

def init_db():
    # 1. Создание БД, если её нет
    conn = psycopg2.connect(dbname="postgres", user="postgres", password="1234", host="127.0.0.1", port=5432)
    conn.set_isolation_level(ISOLATION_LEVEL_AUTOCOMMIT)
    cur = conn.cursor()
    cur.execute("SELECT 1 FROM pg_catalog.pg_database WHERE datname = 'hotel_booking_db'")
    if not cur.fetchone():
        cur.execute("CREATE DATABASE hotel_booking_db")
    cur.close(); conn.close()

    # 2. Очистка таблиц и создание по моделям
    from main import Base, engine
    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)

    # 3. Выполнение SQL из seed.sql (только русская версия в строках 15-27)
    conn = psycopg2.connect(dbname="hotel_booking_db", user="postgres", password="1234", host="127.0.0.1", port=5432)
    cur = conn.cursor()
    
    with open(r"C:\Projects\РПО tasks\Hotel Booking\seed.sql", "r", encoding="utf-8") as f:
        lines = f.readlines()
        
    sql_commands = []
    current_command = ""
    for line in lines[14:]:
        cleaned = line.strip()
        if not cleaned: continue
        current_command += " " + cleaned
        if cleaned.endswith(";"):
            sql_commands.append(current_command.strip())
            current_command = ""
            
    for cmd in sql_commands:
        if cmd.startswith("INSERT INTO rooms"):
            cur.execute(cmd)
            
    conn.commit()
    cur.close(); conn.close()
    print("БД успешно инициализирована и наполнена русскими данными о номерах!")

if __name__ == "__main__":
    init_db()
