import os
import time
from dotenv import load_dotenv
from google import genai

load_dotenv()
print("키 읽기:", "성공" if os.getenv("GEMINI_API_KEY") else "실패")

# 30초 안에 답이 없으면 멈추기
client = genai.Client(http_options={"timeout": 60000})

for name in ["gemini-3.5-flash-lite", "gemini-3.8-flash"]:
    print(f"\n{name}에 질문하는 중...")
    start = time.time()
    try:
        answer = client.models.generate_content(
            model=name,
            contents="텀블러는 어떤 물건인가요? 한 문장으로 답해 주세요.",
        )
        print("답:", answer.text)
    except Exception as e:
        print("오류:", type(e).__name__, str(e)[:300])
    print(f"걸린 시간: {time.time() - start:.1f}초")