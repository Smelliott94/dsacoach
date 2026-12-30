import httpx2

API_BASE = "https://api.openai.com/v1"
http = httpx2.Client(timeout=httpx2.Timeout(60.0, connect=10.0))
