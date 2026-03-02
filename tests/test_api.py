import requests

BASE = "http://localhost:8000"

# 1. Health check
print(requests.get(f"{BASE}/health").json())

# 2. Upload file
with open("data/documents/thanh hoa.pdf", "rb") as f:
    res = requests.post(f"{BASE}/upload", files={"file": f})
    print(res.json())

# 3. Query
res = requests.post(f"{BASE}/query", json={"query": "học phí là bao nhiêu"})
print(res.json())

# 4. Clear history
print(requests.post(f"{BASE}/clear").json())