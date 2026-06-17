# AP Agent — Live Interview Prep

Round 2 with **Prabhu Sachdeva** (CEO's Office Strategy @ Zamp, ex-BCG, ex-Duff & Phelps, ISB).

This doc is comprehensive on purpose. Read it once end-to-end, then drill the sections you feel weakest on. The goal is to walk into the call with so many questions pre-rehearsed that whatever he throws lands on something you've already thought about.

---

## 1. Self-introduction (45–60 seconds)

You want to open with the *role*, not the *story*. Say this once before the demo:

> "Hi Prabhu, I'm Harshit. Quick context — I've been building AI-powered workflows at the intersection of product and engineering for about a year now, mostly LLM-driven systems where the business logic matters as much as the model. At KWEZY I'm running AI feedback engines and content ingestion pipelines; before that I was at Superlinear doing LLM orchestration at scale.
>
> What drew me to ASA at Zamp specifically is that the role sits at the same intersection — understanding the operational problem deeply, designing the automated solution, owning it from requirement to deployment. That's the work I enjoy most, and the case study was a small version of it. Happy to walk you through what I built whenever you're ready."

Why this works:
- Doesn't lead with stack names (engineering bait)
- Frames you as someone who *thinks about the problem*, which is what ASA values
- Names your current role briefly without bragging
- Ends with explicit handoff so he runs the call

Don't volunteer that you're a fresh grad. Don't apologise for the Tier-2 college. Don't say "junior" anywhere.

---

## 2. Mental model: how Prabhu actually thinks

Internalise this before the call. Every answer you give should pass through this filter:

- **BCG-trained.** Structured answers (hypothesis → evidence → conclusion). Rambling kills.
- **Valuation analyst by origin.** Sees a number and asks "how was it measured?". Has zero patience for unsubstantiated metrics.
- **CEO's Office.** Cares about productisation, defensibility, GTM angle, scaling story. Not "is the code clean" but "can this become a real product line at Zamp?".
- **Strategy generalist, not engineer.** Won't ask you LangGraph syntax. Will ask you "why this over that?".
- **He's not testing if you can code.** He's testing if you'd be a useful thinking partner on a Zamp client engagement.

Mental shift: he's the **buyer**, not the engineer. Talk about users, problems, trade-offs, and judgment. Not models, libraries, or frameworks.

---

## 3. Live demo walkthrough

### Pre-call checklist

- **T-30 min**: hit `https://ap-agent.onrender.com/api/health` until it returns JSON (warms the Render container)
- **T-15 min**: run reset curl from terminal
  ```bash
  curl -X POST -H "X-Admin-Token: demo-reset-x9k2" https://ap-agent.onrender.com/api/admin/reset
  ```
- **T-5 min**: open three tabs in order
  1. The deployed app (PO Master expanded)
  2. The GitHub repo
  3. LangSmith workspace
- **T-2 min**: water, breathe, close Slack/email

### The opening line

After he says "okay, walk me through it", say:

> "Quick framing before I run anything. PS-1 was invoice processing from PDF to decision. I'll show you the happy path, then three edge cases that I think actually test whether the system understands the problem. About 4–5 minutes if I run it clean. Feel free to stop me anywhere."

That last sentence gives him permission to interrupt. He'll relax and engage more.

### The five demo moves (with timestamps)

**Move 1 — Happy path (0:30 → 1:30)**

Action: Download "Clean · APPROVED" → drag → Run Agent.

Say while running: *"Five stages — parse, extract, match, validate, decide. This isn't a replay; it's a live event stream from the LangGraph state machine."*

After decision card appears, point at PO Master:

> "Notice PO-1042's remaining budget just dropped by ₹84,500. The agent consumes budget on approval, which is what makes the partial-PO case meaningful. We'll see that next."

Pause 3 seconds. Let him interject if he wants.

**Move 2 — Partial PO overage (1:30 → 2:30)**

This is your strongest narrative. Use it deliberately.

Before clicking, point at PO-3055:

> "BuildMart, ₹85k total, ₹60k already paid. Only ₹25k remaining. Watch what happens when I upload an invoice for ₹40k against this same PO."

Run partial_po_invoice.pdf. When it rejects:

> "₹40k exceeds remaining ₹25k by ₹15k. That's the kind of error a tired AP person on a Friday afternoon misses. The system catches it deterministically."

Click the row to expand. Show validation checklist:

> "Every rule is auditable — pass or fail, with the actual numbers."

**Move 3 — Fuzzy match (2:30 → 3:15)**

Run missing_po_invoice.pdf. When it flags:

> "Invoice from 'Tech Parts Co' with no PO reference. The agent matched it to 'TechParts Co' in the database — different spacing, same vendor. It got there by combining word-overlap and character-level similarity, taking the better of the two. Flagged, not approved, because if the vendor didn't cite a PO number, a human should eyeball before payment moves. That's a deliberate guardrail, not an accuracy issue."

**Move 4 — OCR + duplicate (3:15 → 3:50)**

Run scanned_invoice.pdf:

> "Image-only PDF. PyMuPDF returns nothing, Tesseract takes over. Flagged because OCR accuracy isn't trustworthy enough for auto-approval — same must-flag rule as fuzzy."

Then re-upload clean_invoice.pdf:

> "Duplicate detection. Same invoice number as the first run, instant reject with the original run ID. Notice this came back in milliseconds — extraction was cached, no LLM call."

**Move 5 — Architecture wrap (3:50 → 4:30)**

Pull back from UI:

> "Three deliberate choices worth flagging. One — extraction uses an LLM, decisions use Python. LLMs are great at parsing messy text; they're bad at being auditors. Two — extractions are content-hash cached; same invoice twice means zero LLM calls. Three — fuzzy matches and OCR results never auto-approve regardless of confidence. That's a trust guardrail, not a tech limit."

Pause. Don't ask "any questions?". Let him respond.

---

## 4. Every design decision and why we made it

This is your defence map. He may pick *any* of these and ask why. Memorise the 2-sentence answer for each.

### Stack choices

**LangGraph** — chose for the state-machine narrative. The 5-node graph IS the demo storytelling structure. Alternative: bare LangChain (less explicit), custom Python orchestrator (more code, harder to explain).

**Gemini 2.5 Flash Lite** — chose for free-tier RPD ceiling (1000/day vs 200 for 2.0-flash), low cost, fast latency, and Gemini's strong structured-output support. Alternative: GPT-4o Mini (paid only), Claude Haiku (no free tier), local Ollama (slow on Mac without GPU).

**FastAPI** — chose for async SSE support and modern Python. Alternative: Flask (no native async), Django (overkill for this scope).

**SQLite** — chose for zero-config and embedded. Production would obviously move to Postgres; for a one-week case study with ephemeral free-tier hosting, SQLite is the right scope choice.

**React + Vite** — fast dev cycle, easy hot-reload, common knowledge. Alternative: Next.js (heavier, SSR isn't needed here).

**Tailwind** — utility-first, no design system overhead, fast iteration.

**Server-Sent Events (not WebSockets)** — chose because the data flow is one-way (server → client). WebSockets are bidirectional overkill. SSE also auto-reconnects and works through proxies.

**Render + Vercel** — both have real free tiers. Render handles Docker + Tesseract via apt-install. Vercel handles Vite zero-config. Alternative: Railway (no longer truly free), Fly.io (more setup).

### Architecture choices

**5-node graph (parse → extract → match → validate → decide)** — chose for the explainability story. Each node maps to a step a human AP analyst would do. Alternative: monolithic function (faster to write, terrible to explain).

**Two-stage parsing (PyMuPDF first, Tesseract fallback)** — chose for cost. Clean PDFs have a text layer; PyMuPDF reads it in 10ms for free. Only fall back to OCR when needed. Alternative: send every PDF to a vision LLM (10x the cost).

**LLM for extraction, Python rules for decisions** — most important call I made. LLMs are good at parsing messy text. They're bad at being auditors. Determinism + explainability + safety all point the same way.

**Content-hash extraction cache** — chose for cost + demo reliability. Re-uploading the same PDF skips Gemini entirely. In production, vendors send similar templates; cache hit rate would be high after warm-up.

**Exact-then-fuzzy PO match** — natural fallback. If the invoice cites a PO number, look it up directly. If not, guess by vendor + amount.

**Hybrid vendor similarity (Jaccard ∪ difflib char-ratio)** — handles two different failure modes. Jaccard catches different word order ("Acme Supplies" vs "Supplies Acme"). Char-ratio catches spacing variants ("Tech Parts" vs "TechParts"). Taking the max means we win on either. Alternative: embeddings (overkill, slow, opaque).

**Two budget rules** — `amount_tolerance` for fully-OPEN POs (invoice should match PO total ±2%), `po_overage` for PARTIALLY_PAID POs (invoice can't exceed remaining ±2%). Splitting them gives cleaner reasoning narratives. Alternative: one universal rule (confuses the two cases).

**`must_flag` rule on OCR + fuzzy matches** — chose to enforce human-in-loop on uncertainty. Even if overall confidence is high, a fuzzy match means "we guessed which PO" — human should eyeball.

**Early-exit validation** — fast-fail at the first rule that breaks, with clean attribution. Alternative: collect all failures (verbose, harder to render in UI).

**PO budget consumption on APPROVE** — added `update_po_paid_amount` so the partial-PO case is dynamic across runs. Without this, the demo state is frozen.

**Failure persistence (REJECTED row on agent crash)** — chose so the dashboard reflects failures instead of swallowing them. Wraps `ap_agent.invoke()` in a safety net.

**Token-gated admin reset endpoint** — chose so I can wipe state between demo runs without redeploying. Disappears entirely if `ADMIN_TOKEN` env var isn't set, so production stays safe.

**CORS via `ALLOWED_ORIGINS` env var** — locked down to the Vercel domain in production. Default `*` in dev.

**Auto-seed POs on startup if empty** — chose because Render's free-tier filesystem is ephemeral. Container restart = fresh DB = empty `purchase_orders`. The auto-seed ensures the demo never breaks because of cold-storage state.

### Validation rule order

1. Duplicate check (fast, blocks early on dupes)
2. PO exists (blocks if no match)
3. PO status (blocks on CLOSED)
4. Amount check (different for OPEN vs PARTIALLY_PAID)
5. Overage check (PARTIALLY_PAID only)
6. Confidence floor (used as decision input, not strict block)

Order chosen for fastest path to the most common failure modes. Duplicates and missing POs are the cheapest checks and most common rejection reasons.

### Edge case choices

The 5 demo PDFs cover all 4 case-study-stated edge case categories plus the happy path:
- Clean PDF → extraction quality + happy match
- Scanned PDF → OCR path + low confidence
- Duplicate → invoice-number dedup
- Missing PO ref → fuzzy match path
- Partial-PO overage → budget mathematics + remaining-balance logic

We generate them via ReportLab + Pillow (rasterised scan with light noise so OCR confidence reflects reality). Reproducible — anyone can regenerate them with one command.

### UI/UX choices

**Live run view with per-node timing** — makes "live" feel live, not a replay. Each event carries `ts_ms`; the UI renders the duration between first and last event per node.

**PO Master at the top, collapsible** — gives the interviewer a cross-reference panel. They can verify "yes, PO-3055 has ₹25k remaining" before watching the agent process an invoice against it.

**Validation checklist in expanded row** — concrete explainability. Each rule with ✓/✕ and the detail text.

**Demo invoice download buttons** — so anyone hitting the deployed URL can test without cloning the repo.

**Decision card with LangSmith link** — links to the trace project so the reviewer can verify the LLM call tree if they want.

**Auto-refresh after run completes** — `onDone` callback bumps the dashboard tick; Dashboard + PO Master both re-fetch. Reviewer sees state mutations without manual refresh.

---

## 5. Cross-questions to expect (categorized)

### Category A — Problem understanding

**Q1. Walk me through what an AP person actually does today, without your tool.**

Open email → download PDF → eyeball vendor name → search PO spreadsheet manually → cross-check amounts → check for duplicates by scrolling history → approve in ERP. 5–15 minutes per invoice. 30–50 invoices/day. By Friday afternoon they make mistakes — wrong PO, missed duplicate, approved an amount 10% over budget.

**Q2. Who's the actual buyer? Analyst, manager, or CFO?**

Three buyers, three pitches. **Analyst** feels the pain, doesn't sign cheques. **AP Manager** feels the throughput problem and error rate — they have budget authority for a tool that visibly reduces hours per week. That's the buyer I'd lead with. **CFO** cares about audit trail and fraud prevention — the validation checklist sells to them on the second meeting.

**Q3. What's the actual cost of an error?**

Two costs. Hard cost: an approved invoice against a closed PO is a duplicate payment to the vendor, recoverable but creates AR friction and possibly fraud incident reports. Soft cost: every error caught downstream by audit eats AP's credibility with finance leadership.

**Q4. Why is this still manual at most mid-size companies?**

Two reasons. **Tooling gap** — enterprise OCR vendors (Kofax, Hyperscience) cost $50K+ to deploy; SMBs can't justify. Free OCR is too brittle alone. **Process gap** — most mid-market AP teams are 2–5 people; the cost-benefit of building internal automation never hits the IT roadmap. They live with the pain until they hit $10M+ revenue.

**Q5. How would you size this market?**

India has ~1.3M registered companies above 50 employees. Of those, maybe 30-40% process enough invoices monthly (>200) to justify automation. So ~400K addressable mid-market companies in India alone. Average willingness to pay for AP automation in this segment is roughly ₹10-30K/month based on competitor pricing. That's a multi-thousand-crore TAM in India before you go global.

### Category B — Customer / buyer perspective

**Q6. What would make an AP manager switch from their current process?**

Three things in order: **(1) Time saved per invoice** that's visible in a dashboard — if you can show "30 hours/month saved" they'll trial it. **(2) Error reduction** with explainable reasons — the validation checklist sells this. **(3) Integration with their existing ERP** — they won't double-key into your system.

**Q7. What's the pricing model?**

Probably per-invoice with volume tiers. Maybe ₹5–15/invoice depending on volume and features. Per-seat doesn't fit because AP teams are small. Flat monthly works for SMBs but caps the upside at enterprise scale.

**Q8. What's the moat?**

Three layers. **(1) Vendor fingerprinting** — after processing N invoices from the same vendor, you learn their format, your extraction quality goes up vs cold-start LLM. Compounds. **(2) PO master integration** — once you've wired into a customer's SAP/NetSuite, switching cost is real. **(3) Audit trail** — finance teams need historical records of *why* something was approved; that's stickier than the workflow itself.

**Q9. Why hasn't SAP or Oracle just added this?**

They have, sort of — SAP Concur, Oracle Cloud AP. Two problems: (a) priced for enterprises ($50K+/year), out of reach for mid-market; (b) UX still 2010s, designed for finance ops not for AI-native workflows. There's a gap in the middle for a modern, AI-first tool priced for the SMB-to-mid-market band.

### Category C — Business model & strategy

**Q10. If you were running Zamp and had to decide whether to invest in this — what would you say?**

Two filters. **Adjacency** — is this close to Zamp's existing customer base? AP is adjacent to tax/compliance, same finance buyer, same procurement workflows. Sells well as an upsell, doesn't need a new sales motion. **Defensibility** — fast-followers can copy the surface UI, but the vendor fingerprinting + ERP integrations take 18 months to build. That's a credible moat. So: invest, but as an add-on to the existing finance suite, not as a standalone wedge.

**Q11. What's the GTM angle?**

Don't sell it standalone — sell it as **"AI for your AP team"** to existing Zamp customers first. They already trust Zamp with tax compliance; this is the natural second product. Cross-sell pricing ~70% of standalone gets them to yes. Once you have 50+ customers using it, you have the case studies + vendor templates to go upmarket as a standalone.

**Q12. What's the unit economics?**

Per-invoice cost is mostly LLM tokens. Gemini Flash Lite at scale is ~$0.0005/invoice. With cache hits (probably 40-60% after warmup), effective cost is ~$0.0002/invoice. Charge ₹5–10/invoice, gross margin >95%. Real costs are CAC and integration engineering for ERP connectors.

### Category D — Tech & architecture trade-offs

**Q13. Why LangGraph and not bare LangChain?**

LangGraph gives me state-machine semantics out of the box — explicit nodes, explicit edges, conditional routing. The 5-node structure IS the demo narrative. With bare LangChain I'd have to hand-roll a state machine or use chains that obscure where errors actually happen.

**Q14. Why Gemini specifically and not OpenAI or Claude?**

Cost + free tier. Gemini Flash Lite has 1000 free requests/day, faster than Claude Haiku's free option, and Google's structured output mode is mature. For a case study with no budget, the math is clear. In production I'd benchmark all three on a representative invoice set and pick by accuracy-per-dollar.

**Q15. Why deterministic rules and not let the LLM decide?**

Three reasons. **Determinism** — auditors need the same input to produce the same output every time. **Explainability** — "₹40k exceeds ₹25k by ₹15k" is verifiable arithmetic. **Safety** — an LLM might hallucinate a justification for approving something it shouldn't. The validation rules are 200 lines of Python that I can reason about completely. The LLM call is one function with a clear contract — JSON in, JSON out.

**Q16. SQLite isn't a real database. What's your plan for production?**

Postgres. The schema migrates cleanly. The only SQLite-specific feature I use is `json_extract` which has a direct Postgres equivalent (`jsonb_extract_path_text`). Migration is a one-day refactor.

**Q17. Why SSE not WebSockets?**

Data flow is one-way: server pushes events, client renders them. SSE handles this with auto-reconnect, works through corporate proxies, and uses standard HTTP. WebSockets would be the right call if the client needed to send mid-run instructions back to the agent — but it doesn't.

### Category E — Scale & production

**Q18. How does this handle 10,000 invoices a day?**

Three bottlenecks. **(1) Gemini quota** — move to paid tier, ~$5/day at that volume. **(2) SQLite** — replace with Postgres for concurrent writes. **(3) Single-threaded processing** — queue uploads to Celery or RQ, process N in parallel workers. Each is a 1–2 day refactor. The agent logic itself doesn't change.

**Q19. What about 100,000 a day?**

Now you need real architecture. Kafka or similar for the upload queue. Multiple worker pools by stage (parse-pool, extract-pool, validate-pool). Redis for the extraction cache instead of in-DB. Probably a vector DB like Pinecone for vendor fingerprinting. PO master sync becomes a streaming job, not a batch refresh. This is a 2-month engineering effort.

**Q20. What breaks first?**

The Gemini call. It's the slowest step (1–3 seconds), most expensive, and has rate limits. Caching helps but doesn't help on net-new invoices. Past a few hundred invoices/hour you'd want a dedicated quota or a fallback to a self-hosted model for non-critical extractions.

**Q21. What about latency?**

Cold path: ~3 seconds end-to-end. Cached path: ~50ms. For interactive use that's fine. For batch processing it's irrelevant. The user-perceived latency in the demo is mostly Render's free-tier 0.1 CPU — production would be sub-second.

**Q22. What's missing for a real production deploy?**

Punch list: (1) ERP integration for PO master sync, (2) SSO for the upload UI, (3) immutable audit log (S3 with object lock), (4) multi-tenancy, (5) approval workflow for flagged invoices (Slack/email notifications), (6) feedback loop — let humans correct extractions and feed those back as few-shot examples.

### Category F — Edge case probing (BCG-style)

**Q23. What if the invoice references three POs (split billing)?**

Current system handles one PO per invoice. For split billing: extract all PO references, validate each line item against its claimed PO, require all to pass. Structural change, ~1 day of work. Real pattern in enterprise AP — worth doing in production.

**Q24. What if vendor name is in Hindi or Tamil?**

Tesseract supports 100+ languages — swap the `lang` parameter by document. Gemini handles multilingual extraction natively. Real risk is the vendor name lookup: "Acme Supplies" in English vs "एक्मे सप्लाईज" in Devanagari. That needs a transliteration layer in the fuzzy matcher. Doable in a few days.

**Q25. What if two POs match equally well?**

Current code picks the top score. The fix is a confidence-spread check: if top two are within X% of each other, flag for human review with "ambiguous match between PO-X and PO-Y". 30 lines of code.

**Q26. Invoice currency doesn't match PO currency?**

Current system assumes INR throughout. Production: track currency on both sides, reject if currency mismatch (different vendor relationship), or apply FX conversion if the PO is multi-currency authorized.

**Q27. Credit note / refund invoice (negative amount)?**

Doesn't apply to the current rule set — `po_overage` would underflow if amount is negative. Production handling: detect negative totals, route to a separate "credit application" path that reverses budget consumption on a previously approved invoice.

**Q28. PO that was edited after the original invoice was approved?**

Audit problem. Need PO versioning — every PO mutation creates a new version with timestamp, invoices reference the version at approval time. Not in the current system.

**Q29. Vendor is "approved" but flagged for compliance recently?**

Vendor status check is a separate compliance system. Production: add a `vendor_status` field on the vendor master, check it as part of validation, reject if flagged. Two-line change in `validate.py`.

**Q30. Same invoice arrives twice with one cent difference (vendor re-issued)?**

Current dedup is by exact `invoice_number` match. If vendor re-issues with same invoice number, it dedupes. If invoice number changed, both go through — that's a known limitation. Production: add a secondary dedup by hash of (vendor, amount, date) within 7 days.

### Category G — Process & judgment

**Q31. How did you scope this project?**

Read the PS-1 brief, mapped the 4 edge case categories the brief named (different formats, scanned vs clean, line items bundled/itemised, missing fields), and decided each one needed a demonstrable scenario. From there, picked the smallest stack that could handle all of them end-to-end with a UI. Built the happy path first, edge cases second, polish third.

**Q32. What did you cut?**

Three things. **(1) Multi-document line-item matching** — out of scope for one week. **(2) ERP integration mock** — chose to make the PO master SQLite-local instead of mocking a SAP/NetSuite API call. **(3) Approval workflow for flagged invoices** — flagged invoices today just sit in the dashboard with no notification path. Would be the first thing I'd build in a v2.

**Q33. What's the one thing you'd change if you started over?**

Use Gemini's structured output mode from day one. I added a JSON-parse safety net because Gemini occasionally returns prose; structured output mode would eliminate that entire class of issues. Also: drop the LLM's self-rated `confidence_score` — it's noise, and I already compute confidence deterministically in code.

**Q34. Where did you get stuck?**

LangSmith URL deep-linking. LangGraph and LangSmith use different ID spaces — the run_id captured from `collect_runs` doesn't match what LangSmith stores server-side. Spent an hour debugging before I realised it's a known cross-cutting issue. Resolved by linking to the project view instead of the per-run view. Honest answer: a small detail that didn't change the substance.

**Q35. What would you build next if I gave you another week?**

Three things in order. **One** — replace Tesseract with Gemini native vision for scanned PDFs. Lifts OCR quality dramatically. **Two** — build the approval inbox: queue + notifications + one-click resolve for flagged invoices. **Three** — vendor format learning loop: when a human corrects an extraction, feed it back as a few-shot example, so the system gets better per vendor over time. That third one is the moat.

### Category H — Hypotheticals

**Q36. If I'm Zamp's CEO and you have 6 months, what do you build?**

Not the full AP product. I'd build the **vendor onboarding + fingerprinting layer** first — because that's the moat. Once you have 100 vendors fingerprinted across 20 customers, your extraction beats GPT-4 on those vendors. Then build the AP workflow on top. The sequencing matters: extraction quality is a moat; pretty UI isn't.

**Q37. If Gemini shuts down tomorrow?**

Two-layer protection. **(1)** Cache is content-hash keyed; production traffic that's repeat invoices is unaffected. **(2)** LLM client is a thin wrapper — swap to Claude Haiku or self-hosted Llama in a day. The cost goes up slightly. The system still runs.

**Q38. Legal team says "we can't send invoice data to external LLMs"?**

Three options. **(a)** Self-host an open model (Llama 3, Mixtral) for extraction. Quality is 80% of Gemini, latency is 2x. **(b)** Use Google Vertex AI in customer's own GCP project — same Gemini, but the data never leaves the customer's tenant. **(c)** Build a fine-tuned smaller extraction model on customer's data once you have enough. Cheapest at scale.

**Q39. Client says "we need it integrated with SAP in 2 weeks"?**

Two weeks is tight. I'd scope it as: read-only PO sync from SAP via BAPI (3–5 days), the agent runs as-is against the synced data, approved invoices export to SAP as a journal entry batch (3–5 days), the remaining time on dry-runs against their actual data and incident handling. Skip multi-tenant, skip approval workflow, skip everything that isn't the read-write data path. Hand off a working pilot, plan v2 after.

**Q40. What if the AP team refuses to use it because they don't trust the AI?**

Same answer as for any AI rollout: never replace a human, always assist them. Show every decision with the validation checklist. Flag aggressively in the first month — make the human feel in control. After 60 days they'll trust the system enough to let it auto-approve high-confidence cases. Cultural rollout matters more than accuracy.

### Category I — Behavioral

**Q41. Tell me about a time you disagreed with a stakeholder.**

Pick a real example from KWEZY or Superlinear. Structure: situation → what they wanted → why I disagreed → how I framed the trade-off → outcome. 90 seconds max.

**Q42. Tell me about a project that didn't work.**

Pick a real example. Don't pick something trivial. The structure: what we were trying → what went wrong → what I learned → how I'd do it differently. Show ownership, not blame.

**Q43. How do you decide what to build vs not build?**

Two-question filter: (1) Does this directly impact the user's day? (2) Will I be embarrassed in 6 weeks that I didn't build it? Both yes → build. One yes → defer. Neither → kill.

---

## 6. The 7 hardest hypotheticals (BCG-style)

These are the curveballs. Have an *approach*, not necessarily an answer. The approach matters more than the conclusion.

**H1. "Estimate how many invoices a 200-person Indian mid-market company processes per month."**

Frame: 200 people → ~₹100Cr annual revenue (Indian benchmark). Vendor spend ~30% of revenue = ₹30Cr/year. Average invoice size ₹50K. Yearly invoices ~6000. Monthly ~500. Sanity check: 200 people, 500 invoices/month = 2.5 per person ratio, reasonable for a mid-market firm. Answer: ~500–800/month.

**H2. "If you had ₹1Cr to invest in this product, where would you spend it?"**

Three buckets. **70% on engineering** (ERP integrations, multi-tenant infra, vendor fingerprinting) — the moat. **20% on GTM** (one founding AE who's worked AP automation before; two design partners). **10% on legal/compliance** (SOC 2 readiness — AP data triggers it). Don't spend on marketing yet.

**H3. "What's the one thing that would kill this product?"**

A free Google or Microsoft AP product bundled with Workspace/365. Probability is real — they already have OCR. Mitigation: get to 100 paying customers in India fast (where Workspace penetration is lower) and build vendor fingerprinting that's hard to copy.

**H4. "Walk me through how this competes with the AP module in NetSuite."**

NetSuite AP is built for NetSuite-native shops, batched monthly close workflow. Ours is real-time + works across ERPs + lower price point. Different segment. NetSuite is the IBM of the AP world — incumbent, deeply integrated, expensive to replace. We're the productivity tool that lives on top.

**H5. "What if accuracy goes from 95% to 85% after launch?"**

Two things in parallel. **(1)** Audit which invoice types are failing — usually it's a vendor template you haven't seen before. Manual extraction → feed back as few-shot examples → retrain prompt. **(2)** Open the must-flag threshold so more invoices route to humans. Customers prefer "agent flags 30% for review" over "agent silently wrong 15% of the time."

**H6. "How would you measure ROI for the customer?"**

Three metrics, in order. **(1) Hours saved per month per AP person** (target: 50%+). **(2) Error rate reduction** vs baseline (target: 80%+ on auto-approved). **(3) Cycle time** — invoice arrival to payment authorisation (target: cut from days to hours). The first one sells. The other two retain.

**H7. "If I told you this product can't use any external LLM, build me the same thing."**

Self-hosted Llama 3.1 8B for extraction (Ollama or vLLM). Quality drops to ~80% of Gemini. Cost goes up (you need a GPU). Latency doubles. But it works. The architecture doesn't change — the LLM call is one function. The trade-off is real but the system survives.

---

## 7. Smart questions to ask Prabhu at the end

When he says "any questions for me?", don't ask about benefits or work hours. Ask one of these:

**Q1 (recommended).** "What's a problem Zamp wanted to solve in the last year but couldn't — either because it was too far from the core, or because the team didn't have the right capability?"

Why this works: positions you as someone who thinks about *strategic gaps* not just feature lists. Lets him talk about Zamp's actual roadmap thinking. You learn something real about the company.

**Q2 (backup).** "You moved from BCG to operating at Zamp. What's the most surprising thing about operator life that BCG didn't prepare you for?"

Why this works: warm, personal, treats him as a peer thinker not a gatekeeper. He'll enjoy answering it. People remember candidates who made them feel interesting.

**Q3 (only if there's time).** "What does success look like for an ASA in the first 6 months? Not the formal goals — the unwritten ones."

Why this works: signals you care about delivering, not just about the title.

Pick ONE to lead with. If he engages, have the second as a backup. Don't dump all three.

---

## 8. Things to NEVER say

- "It's basically a wrapper around Gemini" → undersells the work.
- "I used LangGraph because..." → leading with stack name signals tech-bias.
- "I'm not sure" with nothing after it → make it a guess, not an admission.
- "I would need more time to..." → say "the next thing I'd build is..." instead.
- "It only handles the happy path well" → defensive. If asked about gaps, name them confidently.
- Any apology for the Render cold start, the LangSmith link, the SQLite choice, or anything else. You made deliberate trade-offs. Defend them.
- Don't badmouth your current job. "KWEZY's been a great place to ship things end-to-end. I'm looking now because Zamp's work matches what I want to do for the next 3–5 years."

---

## 9. Quick-fire mental rehearsal (10 min before call)

Run through these silently:

- The 60-second intro
- Move 1 → Move 5 of the demo with mental cues
- 3 design decisions and why (LLM vs rules, two budget rules, must_flag)
- 2 production gaps and how you'd fix (ERP integration, approval workflow)
- 1 hypothetical you've practiced (the ₹1Cr question)
- The closing pitch

If you can do all of these in 10 minutes, you're ready.

---

## 10. The closing pitch (when he says "anything to add?")

> "One thing worth saying — the most important call I made was keeping the final decision deterministic. Most AI case studies probably let the LLM decide. Mine doesn't, on purpose. AP teams want a tool that does the boring 80% reliably and surfaces the messy 20% for them to handle. Full automation where confidence is high, structured handoff where it isn't. That framing — knowing when to automate and when to escalate — is how I'd approach every problem at Zamp. Happy to dig deeper on anything you want to see."

That line lands. It positions you as a strategic thinker with engineering judgment, not just a builder. Use it.

---

## 11. After the call

Send a short thank-you email within 4 hours:

> "Hi Prabhu, thanks for the time today. Two things stuck with me from our conversation: [one thing he said about Zamp/the role] and [one substantive point from his question that you've kept thinking about]. Happy to follow up on either if useful. — Harshit"

No pitch, no recap. Two sentences. Shows you listened.

---

**Go win this.**
