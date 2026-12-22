import anthropic

client = anthropic.Anthropic()

response = client.messages.create(
    model="claude-opus-5-6",
    max_tokens=4096,
    temperature=0.3,
    thinking={"type": "disabled"},
    messages=[{"role": "user", "content": "Plan the migration."}],
)
