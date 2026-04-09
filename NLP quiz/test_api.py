from fastapi.testclient import TestClient
from main import app
import io

client = TestClient(app)

def test_generate():
    print("Testing generate API...")
    file_content = b"Transformer allows processing sequences in parallel using attention."
    files = [
        ('files', ('test.txt', file_content, 'text/plain'))
    ]
    data = {
        'question_count': 1,
        'theory_pct': 50,
        'coding_pct': 25,
        'math_pct': 25
    }
    response = client.post("/api/generate", files=files, data=data)
    print("Status:", response.status_code)
    print("Response:", response.json())

test_generate()
