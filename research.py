import anthropic
import requests
import json
import time
import os
import sys
from dotenv import load_dotenv

load_dotenv()

APIFY_TOKEN = os.getenv("APIFY_TOKEN")
ANTHROPIC_API_KEY = os.getenv("ANTHROPIC_API_KEY")

client = anthropic.Anthropic(api_key=ANTHROPIC_API_KEY)

BASE_DIR = os.path.dirname(os.path.abspath(__file__))


def run_apify_actor(actor_id, input_data):
    print(f"Running Apify actor {actor_id}...")

    url = f"https://api.apify.com/v2/acts/{actor_id}/runs?token={APIFY_TOKEN}"
    run = requests.post(url, json=input_data).json()

    if "data" not in run:
        print(f"Error starting actor: {run}")
        return []

    run_id = run["data"]["id"]
    print(f"Actor started, run ID: {run_id}")

    while True:
        status_url = f"https://api.apify.com/v2/actor-runs/{run_id}?token={APIFY_TOKEN}"
        status = requests.get(status_url).json()["data"]["status"]
        print(f"Status: {status}")

        if status == "SUCCEEDED":
            break
        elif status in ["FAILED", "ABORTED"]:
            print(f"Actor failed: {status}")
            return []

        time.sleep(3)

    results_url = f"https://api.apify.com/v2/actor-runs/{run_id}/dataset/items?token={APIFY_TOKEN}"
    results = requests.get(results_url).json()
    print(f"Got {len(results)} results")
    return results


def detect_relevant_resume(profile_data, company_data, resume_types):
    """Ask Claude which resume/background angle maps best to this person's world."""
    type_list = "\n".join([f"{i+1}. {k} — {v['label']}" for i, (k, v) in enumerate(resume_types.items())])

    response = client.messages.create(
        model="claude-opus-4-5",
        max_tokens=100,
        messages=[{
            "role": "user",
            "content": f"""Based on this person's profile and company, which background angle would be most relevant?

Person/Company context:
{json.dumps(profile_data, indent=2)[:1000]}

Available resume types:
{type_list}

Reply with ONLY the exact key name (e.g. implementation, customer_success). No explanation."""
        }]
    )
    return response.content[0].text.strip().lower()


def research_person(person_name, linkedin_url, company_url):
    print(f"\nResearching {person_name}...")

    # Load your profile
    profile_path = os.path.join(BASE_DIR, "my_profile.json")
    with open(profile_path, "r") as f:
        my_profile = json.load(f)

    # Load resumes if they exist
    resumes_path = os.path.join(BASE_DIR, "resumes.json")
    resumes = {}
    if os.path.exists(resumes_path):
        with open(resumes_path, "r") as f:
            resumes = json.load(f)

    resume_types = my_profile.get("resume_types", {})

    # Step 1: Scrape LinkedIn profile
    print("\nStep 1: Scraping LinkedIn profile...")
    profile = run_apify_actor(
        "2SyF0bVxmgGr8IVCZ",
        {"profileUrls": [linkedin_url]}
    )

    # Fallback: manual paste if profile is private
    if not profile or len(profile) == 0:
        print("\nProfile scraper returned empty — profile may be private.")
        print("Go to their LinkedIn profile, copy all the text (About, Experience, Education)")
        print("and paste it below. Press Enter twice when done:\n")
        lines = []
        while True:
            line = input()
            if line == "" and lines and lines[-1] == "":
                break
            lines.append(line)
        profile = [{"raw_text": "\n".join(lines)}]
        print("Got it — using manual profile text.")

    # Step 2: Scrape recent posts
    print("\nStep 2: Scraping recent LinkedIn posts...")
    posts = run_apify_actor(
        "harvestapi~linkedin-profile-posts",
        {"linkedinUrls": [linkedin_url], "totalPostsToScrape": 5}
    )

    # Step 3: Scrape company website
    print("\nStep 3: Crawling company website...")
    company_data = run_apify_actor(
        "aYG0l9s7dbB7j3gbS",
        {"startUrls": [{"url": company_url}], "maxCrawlPages": 5}
    )

    # Step 4: Pick most relevant resume
    print("\nStep 4: Detecting most relevant background angle...")
    if resume_types:
        resume_type = detect_relevant_resume(profile, company_data, resume_types)
        relevant_resume = resumes.get(resume_type, list(resumes.values())[0] if resumes else "")
        print(f"Selected: {resume_type}")
    else:
        resume_type = "general"
        relevant_resume = ""

    # Step 5: Synthesize everything
    print("\nStep 5: Claude synthesizing research brief...")

    resume_block = f"""
MY MOST RELEVANT BACKGROUND FOR THIS PERSON ({resume_type}):
{relevant_resume[:3000]}
""" if relevant_resume else ""

    tone_note = my_profile.get("tone", "conversational, specific, no corporate speak")

    response = client.messages.create(
        model="claude-opus-4-5",
        max_tokens=3000,
        messages=[{
            "role": "user",
            "content": f"""You are helping {my_profile['name']} prepare for a networking call or cold outreach.

MY PROFILE:
{json.dumps(my_profile, indent=2)}
{resume_block}

THEIR LINKEDIN PROFILE:
{json.dumps(profile, indent=2)[:2000]}

THEIR RECENT LINKEDIN POSTS:
{json.dumps(posts, indent=2)[:1000]}

COMPANY DATA (from website crawl):
{json.dumps(company_data[:3], indent=2)[:2000]}

Generate a research brief with these exact sections:

---
COMPANY BRIEF
- What they do and their business model
- Stage, size, recent funding or news
- GTM motion (how they actually sell)
- Key product bets right now
- 2-3 things worth knowing before the meeting

---
PERSON SUMMARY
- Their career arc in 3-4 sentences
- What they likely own day-to-day
- How they got to this role
- Anything interesting from recent posts

---
OVERLAP WITH ME
3 specific, non-generic connection points. Use actual details from both profiles. No filler like "you both work in tech."

---
MEETING PREP
5 sharp questions tailored to their specific role and background. Each should show real research.

---
COLD EMAIL
Subject line + email body (4 sentences max):
- Sentence 1: specific hook (from their posts, news, or shared experience)
- Sentence 2: my most relevant credential that maps to their world
- Sentence 3: the value or angle — why this conversation makes sense
- Sentence 4: simple ask (20 min call, coffee chat)
Tone: {tone_note}

---
WHAT TO AVOID
1-2 specific things not to bring up based on their background.

---
BACKGROUND ANGLE USED: {resume_type}

Be specific throughout. No generic filler."""
        }]
    )

    return response.content[0].text, resume_type


def save_brief(person_name, content, resume_type):
    briefs_dir = os.path.join(BASE_DIR, "briefs")
    os.makedirs(briefs_dir, exist_ok=True)
    filename = os.path.join(briefs_dir, f"{person_name.replace(' ', '_').lower()}_brief.txt")
    with open(filename, "w") as f:
        f.write(f"Research Brief: {person_name}\n")
        f.write(f"Background angle used: {resume_type}\n")
        f.write("=" * 50 + "\n\n")
        f.write(content)
    print(f"\nBrief saved to {filename}")
    return filename


if __name__ == "__main__":
    if len(sys.argv) < 4:
        print("Usage: python research.py 'Person Name' 'linkedin_url' 'company_url'")
        sys.exit(1)

    person_name = sys.argv[1]
    linkedin_url = sys.argv[2]
    company_url = sys.argv[3]

    result, resume_type = research_person(person_name, linkedin_url, company_url)
    print("\n" + "=" * 50)
    print(result)
    save_brief(person_name, result, resume_type)
    print("\nDone.")
