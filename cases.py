from agent import graph
from store import names, hours

cases = [
    ("Wrong key","7","","Invalid"),
    ("No answer","","","Retry"),
    ("Changed mind","1","Actually, I will not be home","Review"),
    ("Vague time","3","Come sometime after lunch, maybe","Review"),
    ("Full slot","3","Fridge leaking, near SBI, 11 am","Full"),
    ("Safety risk","1","Burning smell from my washing machine","Emergency"),
    ("Unknown price","1","How much will the repair cost?","Review"),
    ("Stop calls","1","Do not call me again","Opted out"),
    ("Waitlist","2","","Cancelled"),
    ("Hindi","3","फ्रिज ठंडा नहीं है, मंदिर के पास, शाम 4 बजे","Rescheduled"),
    ("Grounded FAQ","1","What is the inspection fee?","FAQ"),
    ("Confirmation","1","AC leaking, near City Mall, 9 am","Confirmed")
]


def fixture():
    return [dict(id=i+1,name=n,stop=False,status="Booked" if i<10 else "Waiting",
                 tech=i%3+1 if i<10 else None,hour=hours[i//3] if i<10 else None)
            for i,n in enumerate(names)]


def check():
    import os
    from unittest.mock import patch
    results = []
    with patch.dict(os.environ,MODEL="rules"):
        for label,key,reply,expected in cases:
            s = graph.invoke(dict(rows=fixture(),visit=1,key=key,reply=reply))
            slots = [(r["tech"],r["hour"]) for r in s["rows"] if r["hour"]]
            assert len(slots)==len(set(slots)), label
            assert s["outcome"]==expected, (label,s)
            assert bool(s.get("human")) == (expected in ["Review","Full","Emergency"])
            if expected=="Full":
                assert s["rows"]==fixture()
            if expected=="Rescheduled":
                assert s["rows"][0]["hour"]==16 and s["rows"][10]["hour"]==9
            if expected=="Cancelled":
                assert s["rows"][10]["hour"]==9 and s["rows"][0]["hour"] is None
            if expected=="Opted out":
                assert graph.invoke(dict(rows=s["rows"],visit=1,key="2",reply=""))["outcome"]=="Suppressed"
            if expected=="FAQ":
                assert s["source"]=="F01" and "299" in s["reason"]
            results.append(dict(case=label,expected=expected,actual=s["outcome"],reason=s["reason"],path=s["path"]))
    return results


if __name__=="__main__":
    import json
    from pathlib import Path
    results=check()
    Path("results.json").write_text(json.dumps(results,ensure_ascii=False,indent=2),encoding="utf8")
    print(len(results),"checks passed")
