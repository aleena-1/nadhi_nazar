# Competition demo and user discovery

## Three-minute demo

1. **Problem (20 seconds):** A household sees cloudy water or a sudden pressure change, but isolated reports are hard to distinguish from a shared neighbourhood incident.
2. **Submit observations (40 seconds):** Open one seeded locality and show a few reports from distinct demo residents. Explain that the demo seed is available only in the local Vite development UI and the local FastAPI API.
3. **Show detection (40 seconds):** Point out the resulting incident, report count, severity transition, and detection reasons. State that corroboration is an operational signal, not a laboratory result.
4. **Show resident record (30 seconds):** Open My Reports and explain that its history is stored only in this browser profile, not in a private resident account or server-side history service.
5. **Show safe handoff boundary (30 seconds):** Open Authority Connect and explain that the complaint draft is simulated; no authority was contacted.
6. **Close (20 seconds):** Summarize the next step: test with a local resident group and use approved locality data before considering a cloud pilot.

## Interview prompts

Ask residents or community water volunteers about their current process before showing the product:

- What do you do when water looks, smells, or flows differently than usual?
- How do you find out whether neighbours have noticed the same issue?
- Who do you contact, and what information do they ask you for?
- What would make you trust or distrust a neighbourhood-level alert?
- Would you report without giving your name? What privacy concerns would you have?
- What is unclear or concerning in this demo?
- What one change would make this useful in your locality?

Do not ask interviewees to upload real household, health, or water-quality evidence into the demo. Record only consented, non-identifying notes. Separate opinions from verified utility or laboratory findings.

## Demo setup

- Start the local FastAPI app and Vite dev server as documented in `README.md`.
- Confirm `.env.local` points at `http://127.0.0.1:8000`.
- Use the **Load 3-report demo** button to produce a repeatable Watch → Advisory scenario.
- Restarting the backend clears its in-memory reports and incidents. Browser-local My Reports entries may remain in `localStorage`; clear browser site data before a fresh recording if needed.
