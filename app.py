from flask import Flask, request, jsonify, send_file
from store import connect, seed, board, execute, logs, techs, psycopg, flush
from agent import graph
from cases import check, cases
from pymongo.errors import PyMongoError

app = Flask(__name__)
app.config["MAX_CONTENT_LENGTH"]=8192


@app.get("/")
def index():
    return send_file("index.html")


@app.get("/board")
def status():
    with connect() as c:
        data = dict(rows=board(c),techs=techs,cases=cases,day=c.execute("SELECT min(visit_day) FROM visits").fetchone()[0].isoformat())
        data["schedule"]=c.execute(open("schedule.sql").read()).fetchall()
        data["history"]=c.execute("SELECT visit_id,outcome,reason FROM responses ORDER BY created_at DESC LIMIT 20").fetchall()
    try:
        flush()
        data["reviews"]=list(logs.find({"human":True},{"_id":0}).sort("_id",-1).limit(25))
    except PyMongoError:
        data["reviews"]=None
    return jsonify(data)


@app.post("/call")
def call():
    d=request.get_json()
    if type(d.get("visit"))!=int or not 1<=d["visit"]<=14 or d.get("key") not in list("0123456789")+[""] or not isinstance(d.get("reply"),str):
        return "Invalid input",400
    return jsonify(execute(graph,d["visit"],d["key"],d["reply"][:800]))


@app.get("/tests")
def tests():
    return jsonify(check())


if __name__=="__main__":
    with connect() as c:
        seed(c)
    app.run(port=5088,threaded=False)

