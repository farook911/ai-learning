import google.generativeai as genai
import os
import json

# Load env directly to be sure (though Docker provides it)
api_key = os.getenv("GOOGLE_API_KEY")
if not api_key:
    # Fallback to reading .env manually if needed (debug only)
    try:
        with open('.env', 'r') as f:
            for line in f:
                if line.startswith('GOOGLE_API_KEY'):
                    api_key = line.strip().split('=')[1]
                    os.environ["GOOGLE_API_KEY"] = api_key
    except:
        pass

print(f"Using API Key: {api_key[:5]}... (masked)")
genai.configure(api_key=api_key)

# Use the model we just configured
model_name = 'gemini-flash-latest' 
print(f"Testing model: {model_name}")

try:
    model = genai.GenerativeModel(model_name)
    
    prompt = """
    Return a simple JSON object: {"status": "success", "message": "Hello from Gemini"}
    """
    
    print("Sending request...")
    response = model.generate_content(
        prompt,
        generation_config=genai.GenerationConfig(
            response_mime_type="application/json"
        )
    )
    
    print("Raw Response:")
    print(response.text)
    
    data = json.loads(response.text)
    print("Parsed JSON:")
    print(data)
    print("SUCCESS: AI Generation works.")

except Exception as e:
    print(f"FAILURE: {e}")
    # Print full traceback
    import traceback
    traceback.print_exc()
