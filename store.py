import os
import time
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo
from pathlib import Path
from uuid import uuid4
from dotenv import load_dotenv
import psycopg
from psycopg.types.json import Jsonb
from pymongo import MongoClient

load_dotenv()
URL = os.getenv("DATABASE_URL", "postgresql://postgres:relay_demo@localhost:55436/relay")
logs = MongoClient(os.getenv("MONGO_URI", "mongodb://127.0.0.1:27028"),
                   serverSelectionTimeoutMS=2500).relay_demo.calls
names = "Asha Ravi Neha Kabir Mira Dev Isha Arjun Priya Aman Tara Nikhil Sana Jai".split()
techs = ["Anil", "Leela", "Omar"]
hours = [9, 11, 14, 16]


def connect():
    # Retry connection establishment only, never replay a committed call.
    for attempt in range(3):
        try:
            return psycopg.connect(URL, prepare_threshold=None, connect_timeout=5)
        except psycopg.OperationalError:
            if attempt == 2:
                raise
            time.sleep(0.2 * (attempt+1))


def tomorrow():
    return (datetime.now(ZoneInfo("Asia/Kolkata")).date() + timedelta(days=1))


def seed(c):
    c.execute(Path("schema.sql").read_text())
    if c.execute("SELECT count(*) FROM visits").fetchone()[0]:
        return
    for i, name in enumerate(techs, 1):
        c.execute("INSERT INTO technicians VALUES (%s,%s)", (i, name))
    for i, name in enumerate(names, 1):
        c.execute("INSERT INTO customers VALUES (%s,%s)", (i, name))
        c.execute("INSERT INTO visits VALUES (%s,%s,%s,%s)",
                  (i, i, tomorrow(), "Booked" if i <= 10 else "Waiting"))
        if i <= 10:
            c.execute("INSERT INTO schedule VALUES (%s,%s,%s,%s)",
                      (tomorrow(), (i-1)%3+1, hours[(i-1)//3], i))
        else:
            c.execute("INSERT INTO waiting_list VALUES (%s,%s)", (i-10, i))


def board(c):
    rows = c.execute("""SELECT v.id,c.name,v.status,c.opted_out,s.tech,s.hour
        FROM visits v JOIN customers c ON c.id=v.customer_id
        LEFT JOIN schedule s ON v.id=s.visit_id ORDER BY v.id""").fetchall()
    return [dict(zip(("id","name","status","stop","tech","hour"), row)) for row in rows]


def flush():
    # Idempotent outbox delivery, including retries after a Mongo outage.
    with connect() as c:
        for rid, doc in c.execute("SELECT run_id,payload FROM responses WHERE NOT delivered").fetchall():
            logs.replace_one({"_id": str(rid)}, doc, upsert=True)
            c.execute("UPDATE responses SET delivered=true,payload=NULL WHERE run_id=%s", (rid,))


def execute(graph, visit, key, reply):
    from pymongo.errors import PyMongoError
    with connect() as c:
        c.execute("SELECT pg_advisory_xact_lock(73518)")
        state = graph.invoke(dict(rows=board(c), visit=visit, key=key, reply=reply))
        for row in state["rows"]:
            i = row["id"]
            c.execute("UPDATE customers SET opted_out=%s WHERE id=%s", (row["stop"], i))
            c.execute("UPDATE visits SET status=%s WHERE id=%s", (row["status"], i))
            if row["status"] != "Waiting":
                c.execute("DELETE FROM waiting_list WHERE visit_id=%s", (i,))
        c.execute("DELETE FROM schedule WHERE visit_id=%s", (visit,))
        day = c.execute("SELECT visit_day FROM visits WHERE id=%s", (visit,)).fetchone()[0]
        for row in state["rows"]:
            if row["hour"]:
                c.execute("""INSERT INTO schedule VALUES (%s,%s,%s,%s)
                    ON CONFLICT (visit_id) DO NOTHING""", (day,row["tech"],row["hour"],row["id"]))
        doc = {k:v for k,v in state.items() if k != "rows"}
        doc["day"] = str(day)
        c.execute("INSERT INTO responses(run_id,visit_id,keypad,outcome,reason,payload) VALUES (%s,%s,%s,%s,%s,%s)",
                  (uuid4(),visit,key,state["outcome"],state["reason"],Jsonb(doc)))
    try:
        flush()
    except PyMongoError:
        state["pending"] = True
    return state

