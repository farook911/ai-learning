from openai import OpenAI
import os
import json

# Load env directly to be sure (though Docker provides it)
api_key = os.getenv("OPENAI_API_KEY")
if not api_key:
    # Fallback to reading .env manually if needed (debug only)
    try:
        with open('.env', 'r') as f:
            for line in f:
                if line.startswith('OPENAI_API_KEY'):
                    api_key = line.strip().split('=')[1]
                    os.environ["OPENAI_API_KEY"] = api_key
    except:
        pass

print(f"Using API Key: {api_key[:5]}... (masked)")
client = OpenAI(api_key=api_key)

# Use GPT-4o-mini model
model_name = 'gpt-4o-mini' 
print(f"Testing model: {model_name}")

try:
    prompt = """
    Return a simple JSON object: {"status": "success", "message": "Hello from OpenAI"}
    """
    
    print("Sending request...")
    response = client.chat.completions.create(
        model=model_name,
        messages=[
            {"role": "system", "content": "You are a helpful assistant. Return only valid JSON."},
            {"role": "user", "content": prompt}
        ],
        response_format={"type": "json_object"},
        temperature=0.7
    )
    
    print("Raw Response:")
    print(response.choices[0].message.content)
    
    data = json.loads(response.choices[0].message.content)
    print("Parsed JSON:")
    print(data)
    print("SUCCESS: AI Generation works.")

except Exception as e:
    print(f"FAILURE: {e}")
    # Print full traceback
    import traceback
    traceback.print_exc()
