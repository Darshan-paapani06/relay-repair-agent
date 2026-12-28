import json
import os
import requests
from pathlib import Path
from langchain_core.prompts import PromptTemplate
from langchain_core.runnables import RunnableLambda


def local_chain(schema):
    """Use Ollama native schema-constrained completion for the local CPU model."""
    def generate(prompt):
        response = requests.post("http://127.0.0.1:11434/api/generate", json={
            "model": os.getenv("MODEL", "qwen3-vl:2b"),
            "prompt": prompt.to_string(), "raw": True, "stream": False,
            "format": schema.model_json_schema(),
            "options": {"temperature": 0, "num_predict": 160}
        }, timeout=180)
        response.raise_for_status()
        return response.json()["response"]

    samples = [json.loads(line) for line in Path("training.jsonl").read_text(encoding="utf8").splitlines()]
    examples = "\n".join("Reply: "+s["input"]+"\nJSON: "+json.dumps(s["output"],ensure_ascii=False)
                         for s in (samples[4],samples[2],samples[7]))
    prompt = PromptTemplate.from_template(
        "Extract repair details in the original language. Use 24-hour time. "
        "Set urgent to false for routine faults. Only explicit danger such as fire, gas leak or shock is urgent. Use empty strings and hour 0 for missing details.\n{examples}\nReply: {reply}\nJSON: "
    ).partial(examples=examples)
    return prompt | RunnableLambda(generate, name="Ollama structured completion")

