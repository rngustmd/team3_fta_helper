# AppStart.py : 서버 실행 파일
# 실행 위치 : team3_fta_helper 폴더에서 python app/AppStart.py
# 확인 : http://127.0.0.1:8000/docs
import uvicorn
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from Controller import router

app = FastAPI()
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173"],   # React 화면 주소
    allow_methods=["*"],
    allow_headers=["*"],
)
app.include_router(router)

if __name__ == "__main__":
    uvicorn.run(app, host="127.0.0.1", port=8000)