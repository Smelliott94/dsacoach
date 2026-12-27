import httpx

API_BASE = "https://api.openai.com/v1"
http = httpx.Client(timeout=httpx.Timeout(60.0, connect=10.0))
