# Relay | Booking platform integration
**Proposed production boundary** · The local demo simulates the phone and booking platform.

```mermaid
flowchart LR
 P[Booking platform] -->|GET visits| W[Dispatch worker]
 W -->|POST calls| T[Phone provider]
 T -->|Signed webhook| G[LangGraph]
 G -->|Read only| K[FAQ and rates]
 G -->|Transaction| D[(PostgreSQL)]
 D -->|Outbox| M[(MongoDB)]
 D -->|PATCH visit| P
 G -->|Escalation| H[Human review]
```

**Booking sync.** Fetch `GET /visits?date=YYYY-MM-DD` in Asia/Kolkata. Import customer consent, technician availability and the FIFO queue. Use the external visit ID and revision for idempotent updates. Check opt-out immediately before `POST /calls`.

**Phone events.** Verify the provider signature and timestamp on `POST /webhooks/calls`. Persist a unique event ID, call ID, digits or transcript and status before returning 202. Ignore duplicate events. Retry unanswered calls once within permitted hours. Stop on opt-out. Route hazards directly to a staffed queue.

**Data and consistency.** PostgreSQL owns customers, visits, technicians, waiting_list, responses and schedule. Commit the schedule and response together. Enforce one technician per day and slot, and one slot per visit. Send versioned `PATCH /visits/{id}` with an idempotency key. On conflict, refresh availability and ask the customer before moving them. MongoDB calls store transcript, extraction, graph path, reason and human flag.

**Recovery.** Use the response outbox for idempotent Mongo writes. Retry temporary platform errors with exponential backoff, then move failures to a manual queue. Do not confirm an uncommitted change. Restrict reviewer access, redact personal data from traces and expire transcripts according to retention policy.
