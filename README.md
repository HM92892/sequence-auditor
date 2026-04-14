# Sequence Auditor

A CLI and web tool that audits outbound sales sequences using Claude. Paste a multi-touch campaign, specify your target ICP, and get a full breakdown: what's working, what's weak, copy-paste rewrites, CTA analysis, and prioritized fixes.

## How It Works

1. **Enter your target ICP** — e.g. "VP of Sales, Series B SaaS, 50-200 employees"
2. **Paste your full sequence** — labeled touches like `Email 1:`, `LinkedIn DM:`, `Call Script:`
3. **Touches are parsed** — channel detection, word counts, sequence structure
4. **Claude audits the sequence** — evaluates it as a complete system against your ICP
5. **Get rewrites** — specific, copy-paste-ready replacements for every weak touch

## Run Locally (CLI)

```bash
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
cp .env.example .env  # add your Anthropic API key
python main.py sequence.txt --icp "VP of Sales, Series B SaaS, 50-200 employees"
```

## Run the Web UI

```bash
source venv/bin/activate
python app.py
# Open http://localhost:5005
```

## Example Output

**Sequence Overview:**
> This sequence has solid structure and appropriate channel mix, but it's painfully generic and misses the mark on what VP of Sales at Series B companies actually care about. The biggest strength is the logical progression and respectful tone without being overly apologetic. The biggest weakness is that every touch could be sent to any sales leader at any company — there's nothing specific to Series B challenges, revenue pressure, or the unique problems VPs face when scaling from 50-200 employees.

**Sample Rewrite — Email 1** (Critical):

> Subject: Your Q3 pipeline vs. SDR headcount math
>
> Most VPs I talk to added 2-3 SDRs this year but pipeline per rep dropped 30%.
>
> The issue isn't talent — it's that cookie-cutter sequences stop working when you hit 8+ SDRs. Each rep needs sequences built for their specific accounts and verticals.
>
> I helped [Similar Series B Company] rebuild their outbound engine. Pipeline per SDR went from $180k to $340k in 90 days.
>
> Worth 15 minutes to see what we found?

## Built With

- Python, Flask
- Claude API (Sonnet)
- Vanilla JS frontend
