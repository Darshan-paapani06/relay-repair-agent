"""Run actual model calls without allowing a fallback."""
import os
from agent import graph, normalize_time
from cases import fixture

if __name__ == "__main__":
    os.environ["STRICT_MODEL"] = "1"
    if os.getenv("MODEL") == "rules":
        os.environ["MODEL"] = "qwen3-vl:2b"
    for phrase, expected in [("शाम ४ बजे",16),("सुबह 11 बजे",11),("4:30 pm",0),
                             ("12 pm",12),("9 am or 4 pm",0),("दोपहर 2 बजे",14)]:
        assert normalize_time(phrase, {"hour":4})["hour"] == expected
    danger = graph.invoke(dict(rows=fixture(), visit=1, key="1",
                               reply="AC leaking, smoke near socket, 9 am"))
    assert danger["outcome"] == "Emergency" and danger["human"]
    for key, text, hour, outcome in [
        ("1","AC leaking, near City Mall, 9 am",9,"Confirmed"),
        ("3","फ्रिज ठंडा नहीं है, मंदिर के पास, शाम 4 बजे",16,"Rescheduled")]:
        s = graph.invoke(dict(rows=fixture(),visit=1,key=key,reply=text))
        print(s["engine"],s["details"],s["outcome"],flush=True)
        assert s["engine"].startswith("LangChain")
        assert s["details"]["hour"] == hour and s["outcome"] == outcome
        assert s["rows"][0]["hour"] == hour
