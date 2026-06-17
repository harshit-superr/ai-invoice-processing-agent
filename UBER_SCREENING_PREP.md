# Uber Screening Round Prep — Associate Program Manager, Analytics & AI

This is the first round. Usually a 30-45 min call with a recruiter or someone from the hiring manager's team. The bar at this stage is mostly **fit and basics** — they want to see if you can do the work, if you fit the team, and if you're serious about Uber. Deep technical comes later.

You've got this. Read this end to end once, then re-read the top sections morning of.

---

## If you only remember 5 things

1. **You meet the bar.** 1+ years experience? You have it (June 2025 to now). Don't apologize for being junior — own that you're an Associate.
2. **Your AI/ML experience is your edge.** Most candidates for this role have analytics backgrounds with light AI exposure. You have the opposite — you build production AI systems. Lead with this.
3. **Your "no PM experience" is the role's whole point.** It's an *Associate* role for people who haven't been PMs yet. They want someone who's done the work under a different title. That's you.
4. **Lead with the customer/business outcome, not the tech.** Uber's interviewers are mostly business + ops people. "Reduced manual processing by 80%" lands harder than "used LangGraph and Gemini."
5. **Ask thoughtful questions at the end.** A junior candidate who asks good questions feels senior. Two good questions are at the bottom of this doc.

---

## What this team actually does (so you can speak to it)

**GSS DAS** = Global Sourcing & Strategy, Data & Analytics Services. They're an internal services team at Uber that:
- Builds AI tools and automations to make Uber's operations teams faster
- Runs analytics for business decision-making across Ops, Product, Engineering
- Coordinates AI/ML projects across teams
- Builds dashboards and tracks performance

In plain words: they're the AI/automation layer that makes Uber's internal teams more productive. You'd be building tools for Uber's own operations people, not for end users.

This is actually a great fit for you because:
- The "build AI-powered tools and automations" work is exactly what you do at KWEZY
- The "gather requirements, work with cross-functional teams" work matches your resume bullets word-for-word
- The "build dashboards and reports" angle uses your SQL + Python skills

---

## Your 90-second self-introduction (memorize the shape)

When they say "tell me about yourself" — this is the script:

> "Hi, I'm Harshit. I'm currently a Product Engineer at KWEZY HQ where I've spent the last year building production AI workflows end-to-end. My work has been at the intersection of three things — gathering requirements from product and stakeholders, building the AI systems that solve those requirements, and shipping them all the way to production.
>
> Before KWEZY I was at Superlinear Technologies as a Product Engineer Intern, where I built LLM-powered learning content pipelines that handled 10K+ requests with 99.9% reliability. And while I was there I also built an AI textbook extraction pipeline using Gemini that processed 10K+ documents in multiple Indian languages.
>
> What drew me to this role at Uber is the description honestly matches what I enjoy most — taking a business problem, working with cross-functional teams to translate it into requirements, then building AI tools that actually solve it. The 'Associate Program Manager' framing fits where I am in my career — I've been doing this kind of work, but under an engineering title."

Why this works:
- It tells your story in 90 seconds without being a resume read-out
- It directly mirrors the job description language
- It positions you as "I've been doing this work" not "I want to learn this work"
- It addresses the title concern proactively without apologizing

---

## Common screening questions (with simple answers)

### Q1. "Why Uber?"

> "Three things. One — Uber's data and operations problems are some of the most interesting in the world. You move a billion rides a year; the operations layer behind that is unmatched. Two — the GSS DAS team specifically is interesting because it's where AI meets internal operations, which is exactly the work I want to be doing. Three — I want to learn from the scale and the people. I've been working at startups where I have to figure most things out alone; at Uber I'd be surrounded by people who've been solving these problems at scale for years."

### Q2. "Why this role specifically? Why not a pure engineering role?"

> "Honest read of my last year — the engineering work I enjoyed most was the customer-aligned stuff. Gathering requirements, working with product, figuring out what to build before writing the code. This Program Manager role is that work at the center, not on the side. I want to be the person who sits with the operations team, understands their pain point, and figures out the right AI workflow to fix it."

### Q3. "Walk me through your most impactful project."

Pick **BYOB or the Textbook Pipeline** — both are real, both have numbers. Don't pick AP Agent (it's a case study, not work). Don't pick Travel Itinerary (academic).

Use BYOB if they care about end-to-end product work. Use Textbook Pipeline if they care about scale and reliability.

**BYOB version (simple):**

> "BYOB is a real-time AI book-generation product at KWEZY. The user describes the book they want, our system asks clarifying questions, and 2-5 minutes later they have a fully generated book with an illustrated cover. It streams to the UI live so they can see each step happen.
>
> My contributions were the featured-books submission flow — where users can submit their book to be featured publicly — the email notification system, several of the tools in our v2 conversational agent, and a production reliability fix when we hit a silent-slowness bug. That last one I'm proud of — users were seeing 10-15 minute generation times instead of 2-5, no errors anywhere. I dropped into the database with SQL queries to find stuck jobs by joining the events log against the jobs table, and identified three different issues stacking on top of each other. Fixed all three in one PR. Generation times dropped back to normal."

**Textbook Pipeline version (simple):**

> "At Superlinear and KWEZY I've been working on a pipeline that takes NCERT textbook PDFs, uses Gemini to extract structured curriculum — chapters, topics, learning objectives — and pushes them into our production database. It handles multiple Indian languages including Hindi and Sanskrit. We've processed 10K+ documents.
>
> The hardest part was getting it reliable. We had partial-write bugs where a chapter would get created but its topics would fail to insert, leaving orphan rows. I wrapped the database operations in transactions and added schema validation upstream of every write. That class of bug effectively went to zero. And we built a caching layer so reprocessing the same chapter doesn't re-call Gemini, which cut our LLM costs by about 80%."

### Q4. "Tell me about a time you worked with cross-functional teams."

> "Most of my work has been cross-functional by default. At KWEZY, the quiz management system I built started with sitting with the product team to understand what teachers actually needed — they wanted CSV/Excel uploads because most of them already had their question banks in Excel files. I designed the API to accept the formats they were already using rather than asking them to change their workflow.
>
> The harder cross-functional work was on the AI feedback engine. I had to translate teachers' grading rubrics — qualitative things like 'mentions photosynthesis' or 'uses correct technical vocabulary' — into structured prompts the LLM could grade reliably. Sitting with the actual teachers was harder than the engineering. Taught me that the gap between business and tech isn't tools, it's translation."

### Q5. "Tell me about a time you had to handle ambiguity."

> "The silent-slowness bug I mentioned earlier. Users were complaining 'it's slow.' That was all I had. No error, no failed state, no SLA breach in our monitoring. Just a feeling that something wasn't right.
>
> I had to define what 'slow' even meant before I could fix it. I started by pulling expected generation times from our logs, then querying for jobs that exceeded the 95th percentile. That gave me a few dozen stuck jobs. From there I worked backward — what was the last event each one emitted, what state was it stuck in. That investigation took two days but it revealed three different bugs stacking on top of each other. Lesson — when the symptom is fuzzy, define the symptom precisely before chasing the cause."

### Q6. "What's a project that didn't go as planned?"

> "An early project of mine — the travel itinerary planner I built as a final-year project. I trusted the LLM's self-rated confidence score and showed it to users as a quality signal. Took me about a week to realize that LLMs are bad at self-assessing — they were over-confident on hallucinated outputs and weirdly cautious on actually good ones. Replaced the confidence signal with a retrieval-based one (how well the output matched the user's stated preferences). Lesson — LLMs are bad judges of their own work. Anything that matters needs an external grader."

### Q7. "Where do you see yourself in 3-5 years?"

> "Honest answer — I want to be running a small AI team or owning a real workflow product end-to-end at a company like Uber. The next 2-3 years I want to be operating at the intersection of customer problems and AI tools. Get really good at translating ambiguous business problems into systems that ship. Beyond that, open. I'd rather do the next 18 months well than optimize five moves ahead."

### Q8. "Why are you leaving KWEZY?"

> "KWEZY has been a great place to ramp on production AI work. I've shipped multiple end-to-end systems and learned a lot. The reason I'm looking now is the scale and the customer set. KWEZY is a great early-stage team but I want to learn from operating at Uber's scale and across Uber's kind of operational problems. I'd rather be honest about that than wait two more years just to optimize the resume."

### Q9. "What's your notice period?"

Honest answer. Most Indian startups have 1-month or 2-month notice. Don't lie. If your notice is 2 months and you want to negotiate, say so directly:

> "My current notice is [X]. I can probably negotiate it down to [Y] if needed. Happy to start a conversation with my current team once we get to that stage."

### Q10. "What's your salary expectation?"

Don't anchor low. Don't anchor crazy high. Honest framing:

> "I'd like to understand the role and team fit better before getting too specific on numbers. My current compensation is [X]. I'm looking for a meaningful step up given the scale and impact of this role, but I'm flexible based on the total package. Where does the role sit?"

The last question — "where does the role sit?" — is important. It gets THEM to anchor first, which is the better negotiating position.

---

## Technical questions they might ask

This is a screening round, so technical questions will be light. They're checking you can actually code, not testing depth.

### SQL questions

You'll probably get something simple like:

**Q. "Write a SQL query to find the top 10 cities by ride count last month."**

```sql
SELECT city, COUNT(*) AS ride_count
FROM rides
WHERE created_at >= DATE_TRUNC('month', CURRENT_DATE) - INTERVAL '1 month'
  AND created_at < DATE_TRUNC('month', CURRENT_DATE)
GROUP BY city
ORDER BY ride_count DESC
LIMIT 10;
```

**Q. "How would you find duplicate rows in a table?"**

```sql
SELECT col1, col2, COUNT(*)
FROM my_table
GROUP BY col1, col2
HAVING COUNT(*) > 1;
```

**Q. "What's the difference between INNER JOIN and LEFT JOIN?"**

Simple answer: INNER JOIN returns only matching rows from both tables. LEFT JOIN returns all rows from the left table plus matching rows from the right; if no match, right-side columns are NULL.

**Q. "How would you optimize a slow query?"**

> "First — look at the EXPLAIN plan to see what's actually slow. Common culprits: missing index on the filter column, full table scans, joins on unindexed columns. Quick fixes: add indexes on WHERE/JOIN columns, avoid SELECT *, push filters as early as possible, use LIMIT when you can. For really slow ones, consider materialized views or pre-aggregations."

### Python questions

**Q. "How would you read a CSV file in Python and find the average of one column?"**

```python
import pandas as pd
df = pd.read_csv("data.csv")
avg = df["column_name"].mean()
```

**Q. "What's the difference between a list and a tuple?"**

Lists are mutable (you can modify, append, remove). Tuples are immutable (once created, can't change). Tuples are slightly faster and use less memory. Use tuples for fixed data (coordinates, records), lists for collections you'll modify.

**Q. "What's a Python decorator?"**

A function that wraps another function to add behavior without modifying the original. Like `@staticmethod`, `@property`, or for logging/caching. Common pattern: `@my_decorator def my_func(): ...`.

### AI/ML conceptual questions

**Q. "What's the difference between RAG and fine-tuning?"**

> "RAG — Retrieval-Augmented Generation — means before asking the LLM something, you first search a database for relevant context and include it in the prompt. The LLM uses that retrieved context to answer. Good for keeping facts current without retraining.
>
> Fine-tuning means actually retraining the model on your data so it learns new patterns. Much more expensive, slower to iterate, but produces a model that knows your domain natively.
>
> Rule of thumb — RAG for fast-changing knowledge, fine-tuning for stable patterns or style. Most production systems use RAG first because it's cheaper and easier to debug."

**Q. "How do you evaluate an LLM-based system?"**

> "Three layers. One — golden test cases — known input-output pairs you replay on every change to make sure quality hasn't regressed. Two — LLM-as-judge — using another LLM to grade outputs at scale, useful for evaluation throughput but has known biases. Three — human eval — small samples reviewed by domain experts. Honestly, eval is the hardest unsolved problem in AI systems. The best you can do is layer all three and not pretend any of them is a perfect score."

**Q. "What's prompt engineering?"**

> "The discipline of writing LLM prompts that consistently produce good outputs. It's part clarity (clear instructions), part structure (specify the output format), part examples (few-shot pairs that show the pattern you want), and part trial-and-error. The honest truth is most production AI systems live or die by prompt quality more than by model choice."

### AI agents (since the role mentions building agents)

**Q. "What's an AI agent?"**

> "An AI system that can take actions — call tools, query databases, send emails — in a loop, based on what the LLM decides at each step. The pattern is: LLM thinks → LLM picks a tool to call → tool runs → result feeds back to LLM → LLM decides next step. Loop continues until the LLM decides to respond to the user. Different from a single LLM call because the agent has multiple steps and can react to intermediate results."

**Q. "Have you worked with no-code AI tools like Copilot or n8n?"**

Honest answer if you haven't used those specifically:

> "I haven't used Copilot or n8n specifically. I've built agent systems from scratch using LangGraph in Python and custom Go code at KWEZY. The concepts are very similar — define tools, give the LLM a system prompt, run the loop. I'm sure I could pick up n8n quickly if needed; it's the underlying ideas that matter."

---

## Behavioral questions

### "Tell me about a time you took ownership of something."

> "The reliability fix at KWEZY. Users were complaining about slowness, no one had clear ownership of the issue. I dug in because I'd touched related code recently. Spent two days in the database identifying the actual cause. Wrote up the three-layer fix proposal, walked it through with my lead and two senior engineers, got buy-in, shipped it. Most-junior person on the team but the one who actually solved it."

### "Tell me about a time you had to push back on a stakeholder."

If you have a real example, use it. If not:

> "At KWEZY, a product team member wanted us to add a feature that would have made the UI cleaner but would have hidden important information about why an AI decision was made. I pushed back because explainability was a core promise of our product — hiding the reasoning would make users distrust the system. We landed on a compromise — the reasoning was collapsed by default but one click expanded it. Both sides got what they actually needed."

### "Tell me about a time you missed a deadline."

> "The reliability fix I mentioned. I'd estimated 2 days, took 4. The initial estimate assumed the bug was in one layer. By day 2 I'd realized it was three different issues stacking. I flagged the slip to my lead by end of day 2, gave a revised estimate, finished by day 4. Lesson — when investigation goes deeper than expected, communicate the revised estimate immediately. Stakeholders prefer 'this is taking longer because X' over 'here it is, two days late, no warning.'"

### "What's a weakness you're working on?"

> "Honest one — I tend to under-communicate when I'm heads-down on a problem. I'll go 2-3 days deep into a bug, come up for air, and realize my lead has no idea what I've been working on. I'm trying to force myself to send a Slack update at end of each day — what I tried, what I learned, what I'm trying next — even when I haven't finished anything. Still working on it."

### "What's your biggest strength?"

> "Going deep on hard problems until I actually understand them. The reliability fix was the clearest example — most people would have patched the obvious cause and moved on. I kept digging until I understood why it was failing across three layers. That sometimes hurts me (I go too deep without surfacing — see weakness above) but on hard problems it's the difference between a half-fix and a real fix."

---

## Questions YOU should ask them

Pick ONE or TWO. Don't ask a list — that drains energy at the end of the call.

**Q1 (best):** "Could you walk me through what a typical day-to-day looks like in this role, in the first 3 months? I want to make sure I understand what success looks like early on."

Why this works: shows you care about doing the job well, not just getting the offer. Gives the recruiter something concrete to answer.

**Q2 (backup):** "What's the GSS DAS team most excited about right now, and what's the biggest open problem the team is trying to solve?"

Why this works: shows you think about the team's roadmap, not just your seat. Recruiters love this kind of question because they can answer it well.

**Q3 (warm closer):** "What does the rest of the interview process look like from here, and what should I be focusing on to prepare?"

Always good to end with this. Practical, shows you're serious, gives them a chance to tell you the next round structure.

Don't ask: salary, benefits, work-from-home flexibility, promotion timelines. Save for the offer call.

---

## Things to NEVER say in the screening call

- "I don't have PM experience" → just don't volunteer this. You have the work experience, the title was different.
- "My current company is small/early-stage" → don't undersell. "Startup at an early stage" sounds better than "small/struggling."
- "I just love AI" → meaningless filler. Talk about specific AI problems instead.
- "I'm a perfectionist" as a weakness → cliche. Use the under-communication answer instead.
- "I'd need more time to think" → use "my instinct is X" instead.
- Multi-paragraph answers → keep it tight. Two short paragraphs max.
- Anything bad about KWEZY, Superlinear, or any previous employer.

---

## Pre-call checklist

**T-1 hour:** Re-read the "5 things to remember" + the self-introduction + 2 questions to ask.

**T-30 min:** Hydrate. Eat something light if you haven't.

**T-15 min:** Open tabs:
- Uber's careers page for the role (in case they reference something)
- Your LinkedIn (in case they reference something)
- The job description

**T-5 min:** Test your audio. Sit somewhere quiet. Set phone to silent.

**T-0:** Smile when you say hello. Energy transfers over the phone.

---

## Logistics they will probably ask

| Question | What to say |
|---|---|
| Notice period | Honest. Most Indian startups: 1-2 months. Mention you can negotiate. |
| Current location | Where you are. If asked about relocating, "yes, open to Bangalore or Hyderabad." |
| Salary expectation | Don't anchor first. Ask them where the role sits. Use the script from Q10 above. |
| Available start date | Honest. Notice period + buffer. |
| Office vs remote | The JD says hybrid (at least 50% in office). If you're okay with that, just say "yes, hybrid works." |

---

## After the call

- Send a thank-you message within 4 hours. Short. *"Hi [name], thanks for the call today. Really enjoyed the conversation and learning more about the GSS DAS team. Excited about the next steps."*
- Don't follow up daily. Most processes take 5-7 working days between rounds.
- If 10 working days pass with no update, one polite ping is fine.

---

**Go land this one.** You're walking in with real shipped work, a referral, and recent interview reps. That's a strong combination.

The Zamp round taught you something valuable — lead with business and customer thinking, not pure tech. Bring that mindset into this call and you'll do well.
