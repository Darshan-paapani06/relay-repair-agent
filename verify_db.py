"""Read-only evidence plus a deliberately rejected duplicate booking."""
import psycopg
from store import connect, logs
from pathlib import Path

with connect() as c:
    print(c.execute("SELECT version()").fetchone()[0].split(" on ")[0])
    schedule=c.execute(Path("schedule.sql").read_text()).fetchall()
    assert schedule, "Seed the database by starting app.py first"
    for row in schedule:
        print(*row)
    try:
        with c.transaction():
            c.execute("INSERT INTO schedule SELECT visit_day,tech,hour,NULL FROM schedule LIMIT 1")
    except psycopg.errors.UniqueViolation:
        print("Duplicate technician slot rejected")
    else:
        raise AssertionError("Unique slot constraint missing")
print("MongoDB handoffs:",logs.count_documents({"human":True}))
print(logs.find_one({"human":True},{"_id":0}))
