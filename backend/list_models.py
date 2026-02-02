from openai import OpenAI
import os

api_key = os.getenv("OPENAI_API_KEY")
if not api_key:
    print("Error: OPENAI_API_KEY is not set.")
    exit(1)

client = OpenAI(api_key=api_key)

print("Listing available OpenAI models...")
try:
    models = client.models.list()
    print("\nAvailable models:")
    for model in models.data:
        print(f"- {model.id}")
    
    print("\n✅ Recommended models for this project:")
    print("  - gpt-4o-mini (Fast, cost-effective)")
    print("  - gpt-4o (More powerful)")
    print("  - gpt-3.5-turbo (Legacy, cheaper)")
except Exception as e:
    print(f"Error listing models: {e}")
