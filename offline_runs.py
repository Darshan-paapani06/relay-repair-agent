"""Offline evidence from the same graph, without uploading customer data."""
import os
import json
from datetime import datetime, timezone
from pathlib import Path
os.environ.update(LANGSMITH_TRACING="false", LANGCHAIN_TRACING_V2="false",
                  STRICT_MODEL="1", MODEL="qwen3-vl:2b")
from cases import fixture
from agent import graph
from openai import APIConnectionError


def now():
    return datetime.now(timezone.utc).isoformat()


def capture(fail):
    if fail:
        os.environ.update(MODEL_URL="http://127.0.0.1:1/v1", MODEL_KEY="dummy", MODEL="offline-test")
    inputs=dict(visit=1, key="1", reply="AC leaking, near City Mall, 9 am")
    record=dict(start=now(),inputs=inputs,events=[],mode="Local LangGraph execution")
    try:
        for event in graph.stream(dict(rows=fixture(),**inputs),stream_mode="updates"):
            for node, update in event.items():
                record["events"].append(dict(time=now(),node=node,output={
                    k:v for k,v in update.items() if k!="rows"}))
        assert not fail and record["events"][-1]["output"]["outcome"]=="Confirmed"
        record["status"]="success"
    except APIConnectionError:
        if not fail:
            raise
        record.update(status="error",error="APIConnectionError in detail node during controlled model outage")
    record["end"]=now()
    Path("local-"+record["status"]+".json").write_text(json.dumps(record,indent=2,ensure_ascii=False),encoding="utf8")
    print(record["status"],flush=True)


if __name__=="__main__":
    capture(False)
    capture(True)
