# Twenty-minute walkthrough
1. **0–3 min** · Start with a booking and play the IVR. Explain that each request represents one simulated call turn. The phone provider is outside the demo.
2. **3–7 min** · Follow State from calling through detail, decide and handoff. Show the Pydantic fields. Explain why an urgent phrase bypasses model latency and why an ambiguous reply preserves the original booking.
3. **7–10 min** · Compare inspection fee and total repair cost. The lexical retriever requires an intent anchor and word overlap. It returns the exact FAQ answer with its ID. This is deliberately narrow and can miss paraphrases.
4. **10–14 min** · Open schema.sql. Explain the advisory transaction lock and unique slot constraint. Demonstrate cancellation and FIFO promotion. PostgreSQL owns the booking. Mongo holds flexible evidence. A failed document write leaves an outbox record for retry.
5. **14–17 min** · Show results.json, the test fixture and graph path. Rules mode isolates scheduling tests from model variability. Discuss real model errors separately.
6. **17–20 min** · Show integration.md. For scale, run extraction before locking and verify the booking revision at commit. Partition locks by team and day. Add consent checks, webhook deduplication and staffed escalation. The prototype has no actual telephony or background retry scheduler.
