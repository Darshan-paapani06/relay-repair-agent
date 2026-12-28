"""Generate two genuine LangSmith runs using only mock data."""
import os
from dotenv import load_dotenv
load_dotenv()
if not os.getenv("LANGSMITH_API_KEY"):
    raise SystemExit("Add LANGSMITH_API_KEY to .env first.")
os.environ["LANGSMITH_TRACING"]="true"
from cases import fixture
from agent import graph
from langchain_core.tracers.langchain import wait_for_all_tracers

for failed in (False,True):
    if failed:
        # Controlled outage: a closed loopback port makes model extraction fail.
        os.environ.update(STRICT_MODEL="1",MODEL_URL="http://127.0.0.1:1/v1",MODEL="offline-test",MODEL_KEY="dummy")
    try:
        result=graph.invoke(dict(rows=fixture(),visit=1,key="1",reply="AC leaking, near City Mall, 9 am"),
                            config={"run_name":"Relay simulated outage" if failed else "Relay confirmation"})
        print(result["outcome"],result.get("engine"))
        if failed:
            raise SystemExit("Unexpected success during outage")
    except Exception as exc:
        if not failed:
            raise
        print("Expected outage:",type(exc).__name__)
    finally:
        wait_for_all_tracers()
