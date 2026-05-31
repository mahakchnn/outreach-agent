# Outreach Agent — AI-Powered Networking Prep

> Turn 45 minutes of research into 2 minutes. Built with Claude Desktop, Python, and Apify.

---

## The Problem

Living in NYC or SF, there's a new company to learn about every week. Every networking call needs real prep — their LinkedIn, the company website, recent news, how they actually talk about what they're building. I was spending ~45 minutes preparing for a single conversation, 3–4 times a week.

So I automated it.

---

## What This Does

Three inputs. One tool call from Claude Desktop. In ~2 minutes you get:

- **Company brief** — GTM motion, business model, stage, key product bets
- **Person summary** — career arc, what they likely own, how they got there
- **3 connection points** — specific overlaps between your world and theirs (not "you both work in tech")
- **5 sharp questions** — tailored to their actual role and background
- **Cold email draft** — with a real hook, not a template
- **What to avoid** — 1–2 things not to bring up

All saved to a local `briefs/` folder. Optionally push to Notion to build a relationship layer over time.

---

## Architecture

```
Claude Desktop
     │
     │  JSON-RPC 2.0
     ▼
mcp_server.py  (Python MCP server)
     │
     │  subprocess
     ▼
research.py
     ├── Apify: LinkedIn profile scraper
     ├── Apify: LinkedIn posts scraper
     ├── Apify: Company website crawler (deep — pricing, case studies, docs)
     └── Claude API (2 passes):
          Pass 1: Which part of my background maps best to this person?
          Pass 2: Synthesize everything into a prep brief
     │
     ▼
briefs/person_name_brief.txt
(optionally → Notion)
```

### Why Two API Calls?

The biggest unlock was separating two questions:
- **"What should I know about them?"** — company, role, posts, career arc
- **"How should I show up?"** — which of my experiences is most relevant to their world

One prompt gives generic summaries. Two passes create actual relationship context.

---

## Stack

| Component | What it does |
|---|---|
| **Claude Desktop** | Chat interface — you just type the person's name, LinkedIn URL, company URL |
| **Python MCP Server** | JSON-RPC 2.0 server that Claude Desktop talks to |
| **Apify** | Scrapes LinkedIn profiles, recent posts, and company websites |
| **Claude API** (`claude-opus-4-5`) | Two-pass synthesis — resume matching + brief generation |
| **Notion** *(optional)* | Relationship layer — briefs live there, searchable across all contacts |

---

## Setup

### Prerequisites

- Python 3.10+
- [Claude Desktop](https://claude.ai/download) (free or Pro)
- [Anthropic API key](https://console.anthropic.com/)
- [Apify account](https://apify.com/) (free tier works for low volume)

### 1. Clone the repo

```bash
git clone https://github.com/YOUR_USERNAME/outreach-agent.git
cd outreach-agent
```

### 2. Create a virtual environment

```bash
python -m venv venv
source venv/bin/activate        # Mac/Linux
# venv\Scripts\activate         # Windows
pip install -r requirements.txt
```

### 3. Set up your API keys

```bash
cp .env.example .env
```

Open `.env` and fill in:
```
ANTHROPIC_API_KEY=sk-ant-...
APIFY_TOKEN=apify_api_...
```

Get your Apify token from: https://console.apify.com/account/integrations

### 4. Set up your profile

Copy the template and fill it in with your own background:

```bash
cp my_profile.template.json my_profile.json
```

Edit `my_profile.json` with your actual experience, stories, and target roles. This is what Claude uses to find connection points and pick the right background angle.

### 5. Add your resume PDFs (optional but recommended)

If you have multiple resume versions, place them in this directory:

```
resume_implementation.pdf
resume_product_marketing.pdf
resume_customer_success.pdf
resume_project_manager.pdf
```

Then run:

```bash
python extract_resumes.py
```

This creates `resumes.json` with all the text extracted. The agent uses this to tailor the brief to each specific person's world.

If you only have one resume, just put it in the directory as `resume.pdf` and simplify `extract_resumes.py` accordingly.

### 6. Connect to Claude Desktop

Open your Claude Desktop config file:

- **Mac**: `~/Library/Application Support/Claude/claude_desktop_config.json`
- **Windows**: `%APPDATA%\Claude\claude_desktop_config.json`

Add this (update the path to match where you cloned the repo):

```json
{
  "mcpServers": {
    "outreach-agent": {
      "command": "/path/to/outreach-agent/venv/bin/python",
      "args": ["/path/to/outreach-agent/mcp_server.py"]
    }
  }
}
```

Restart Claude Desktop. You should see a hammer icon (🔨) in the chat — that means the tool is connected.

---

## Usage

In Claude Desktop, just ask:

> Research [Person Name] — [LinkedIn URL] — [Company URL]

Example:
> Research John Smith — https://linkedin.com/in/johnsmith — https://acme.com

Claude will call the tool, run the research pipeline, and return the full brief in the chat. It's also saved to `briefs/john_smith_brief.txt`.

---

## Testing Without Claude Desktop

You can run the research script directly:

```bash
python research.py "John Smith" "https://linkedin.com/in/johnsmith" "https://acme.com"
```

Or test your API connection:

```bash
python test.py
```

---

## Privacy Notes

- Your `.env` file (API keys) is in `.gitignore` — never committed
- `my_profile.json` is in `.gitignore` — stays on your machine
- `resumes.json` is in `.gitignore` — stays on your machine
- `briefs/` is in `.gitignore` — your notes stay private

Only code gets committed to GitHub. Your personal data never leaves your machine.

---

## Customization

### Change the output format

Edit the prompt in `research.py` under `# Step 5: Synthesize everything`. The sections (Company Brief, Person Summary, etc.) are all defined there — add, remove, or rename as you like.

### Add more resume types

In `extract_resumes.py`, add your PDF to the `resumes` dict. In `my_profile.json`, add a matching entry to `resume_types`.

### Push briefs to Notion

The brief text is returned as a string from `research_person()`. You can add a Notion API call in `save_brief()` to push it there after saving locally. The [Notion API](https://developers.notion.com/) is straightforward — you'll need a database ID and an integration token.

---

## Apify Actors Used

| Actor | Purpose |
|---|---|
| `2SyF0bVxmgGr8IVCZ` | LinkedIn profile scraper |
| `harvestapi~linkedin-profile-posts` | LinkedIn recent posts |
| `aYG0l9s7dbB7j3gbS` | Website crawler (deep — not just homepage) |

These are public actors on Apify's marketplace. The website crawler is what makes this useful — it hits pricing pages, case studies, and documentation, not just the homepage.

---

## Limitations

- LinkedIn scraping works on public profiles. Private profiles trigger a manual paste fallback (you paste the text directly in the terminal).
- Apify free tier has usage limits. For high volume (10+ briefs/day), you'll want a paid plan.
- The two-pass Claude call adds ~30 seconds. Total runtime is typically 90–120 seconds depending on website crawl depth.

---

## What's Next

- **Push meeting notes to Notion** — before and after every call, building a full picture of every relationship over time
- **Slack integration** — get the brief as a Slack DM before the meeting
- **CRM layer** — track follow-up dates and conversation threads per person

---

## Questions

Built by [Mahak Sharma](https://linkedin.com/in/mahaksharma) — Cornell Tech MBA '26. If you build something with this or have questions, feel free to reach out.
