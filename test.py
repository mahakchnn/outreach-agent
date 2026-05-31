"""
Quick test to verify your Anthropic API key is working.

Usage:
    python test.py
"""
import anthropic
from dotenv import load_dotenv

load_dotenv()

client = anthropic.Anthropic()
msg = client.messages.create(
    model="claude-opus-4-5",
    max_tokens=50,
    messages=[{"role": "user", "content": "Say 'API connection works!' and nothing else."}]
)
print(msg.content[0].text)
