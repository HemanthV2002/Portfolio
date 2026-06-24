import os
import json
import requests
from dotenv import load_dotenv

from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.discovery import build
from google.auth.transport.requests import Request

# Load configuration from .env in this folder
load_dotenv()

BLOG_ID = os.environ.get("BLOG_ID")
GROQ_API_KEY = os.environ.get("GROQ_API_KEY")

if not GROQ_API_KEY or not BLOG_ID:
    raise RuntimeError(
        "Missing configuration values in .env file. "
        "Expected: GROQ_API_KEY and BLOG_ID"
    )

SCOPES = ['https://www.googleapis.com/auth/blogger']


def get_blogger_service():
    """Handles Google OAuth authentication smoothly."""
    creds = None
    if os.path.exists('token.json'):
        creds = Credentials.from_authorized_user_file('token.json', SCOPES)
    
    if not creds or not creds.valid:
        if creds and creds.expired and creds.refresh_token:
            creds.refresh(Request())
        else:
            flow = InstalledAppFlow.from_client_secrets_file('credentials.json', SCOPES)
            creds = flow.run_local_server(port=0)
        with open('token.json', 'w') as token:
            token.write(creds.to_json())

    return build('blogger', 'v3', credentials=creds)

def generate_ai_content():
    """Generates an electronics/tech article using Groq API."""
    url = "https://api.groq.com/openai/v1/chat/completions"
    headers = {
        "Authorization": f"Bearer {GROQ_API_KEY}",
        "Content-Type": "application/json"
    }
    
    prompt = (
        "Write a short, engaging technical blog post about basic PCB troubleshooting tips "
        "for electronics beginners. Format the body entirely in clean HTML paragraphs (<p>) "
        "and subheadings (<h3>). Provide the output strictly in a valid JSON structure with "
        "two keys: 'title' and 'body'."
    )
    
    data = {
        "model": "llama-3.3-70b-versatile",


        "messages": [{"role": "user", "content": prompt}],
        "response_format": {"type": "json_object"}  # Forces Groq to reply in pristine JSON format
    }
    
    print("Contacting Groq API...")
    response = requests.post(url, headers=headers, json=data).json()
    
    if 'error' in response:
        print("Groq API Error Details:", json.dumps(response, indent=2))
        raise Exception(f"Groq API Error: {response['error'].get('message')}")
        
    raw_content = response['choices'][0]['message']['content']
    
    # Safely parse the structural JSON string sent by the AI
    content_data = json.loads(raw_content)
    
    # Return the parsed data so the publisher block can receive it
    return content_data['title'], content_data['body']

def publish_to_blogger(title, content):
    """Publishes the article straight to your Blogger site."""
    service = get_blogger_service()
    body = {
        "kind": "blogger#post",
        "title": title,
        "content": content
    }
    
    request = service.posts().insert(blogId=BLOG_ID, body=body)
    result = request.execute()
    print(f"\n🎉 Successfully published! Post URL: {result.get('url')}")

if __name__ == "__main__":
    print("Generating content...")
    title, body_content = generate_ai_content()
    print(f"Generated Title: {title}")
    print(f"Publishing to Blogger...")
    publish_to_blogger(title, body_content)