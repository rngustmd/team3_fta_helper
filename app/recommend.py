import joblib
import numpy as np
import pandas as pd
import time
from dotenv import load_dotenv
from google import genai
from pydantic import BaseModel

from calc import calculate

# 0) 준비: 키, Gemini, SVM, 상품 사전 불러오기
load_dotenv()
client = genai.Client(http_options={"timeout": 20000, "retry_options": {"attempts": 1}})
MODELS = ["gemini-3.5-flash-lite", "gemini-3.6-flash", "gemini-3.1-flash-lite", "gemini-3.8-flash"]
svm = joblib.load("app/svm.joblib")

items = pd.read_csv("data/items.csv", dtype=str).fillna("")
items["앞4자리"] = items["hs"].str[:4]
headings = items.drop_duplicates("앞4자리").set_index("앞4자리")["호"]


# 1) Gemini 답의 모양 정하기
class Headings(BaseModel):
    codes: list[str]


class Pick(BaseModel):
    hs: str
    reason: str


class Picks(BaseModel):
    picks: list[Pick]


def ask(prompt, shape):
    """Gemini에게 묻고 정해 둔 모양으로 답 받기. 붐비면 다음 모델로 바꿔서 시도"""
    for turn in range(2):
        for model in MODELS:
            try:
                answer = client.models.generate_content(
                    model=model,
                    contents=prompt,
                    config={"temperature": 0, "response_mime_type": "application/json", "response_schema": shape},
                )
                print(f"  ({model} 사용)")
                return shape.model_validate_json(answer.text)
            except Exception as e:
                code = getattr(e, "code", None)
                if code in (400, 401, 403):   # 키나 요청이 잘못된 오류는 바로 알리기
                    raise
                print(f"  ({model} 실패: {code or type(e).__name__})")
        time.sleep(5)
    raise RuntimeError("Gemini가 모두 붐벼요. 잠시 뒤에 다시 해주세요.")


def top(model, names, k=3):
    """점수가 높은 순서로 HS코드 앞 4자리 후보 k개 고르기"""
    scores = model.decision_function(names)
    order = np.argsort(-scores, axis=1)[:, :k]
    return model.classes_[order]


def gemini_codes(name):
    """Gemini에게 앞 4자리 후보 5개 받기"""
    codes = ask(
        f"수입 상품 '{name}'에 맞는 HS코드 앞 4자리를 가능성이 높은 순서로 5개 고르세요. 숫자 4자리만 쓰세요.",
        Headings,
    ).codes
    return [c for c in codes if c in headings.index]   # 실제로 있는 번호만


def pick(name, codes):
    """앞 4자리 후보에 속한 상품 중에서 Gemini가 3개 고르기"""
    # 3) 관세청 목록에서 후보 상품 찾기
    found = items[items["앞4자리"].isin(codes)]
    lines = (found["hs"] + " | " + found["호"].str[:60] + " > " + found["소호"].str[:60] + " > " + found["품목"]).tolist()

    # 4) Gemini가 목록 안에서만 3개 고르기
    prompt = f"""너는 수입 초보자를 돕는 HS코드 안내원이다.
아래 [목록] 안에서만 상품에 맞는 HS코드 3개를 가능성이 높은 순서로 고른다.
- 목록에 없는 번호는 만들지 않는다.
- 재질이나 용도를 알 수 없으면 서로 다른 경우를 골고루 고른다.
- 이유는 쉬운 말로 한 문장만 쓴다.
[상품] {name}
[목록]
""" + "\n".join(lines)
    picks = ask(prompt, Picks).picks

    # 5) 목록에 없는 번호와 중복은 버리기
    result, used = [], set()
    for p in picks:
        if p.hs in set(found["hs"]) and p.hs not in used:
            used.add(p.hs)
            result.append({"hs": p.hs, "이유": p.reason})
    return result[:3]


def recommend(name):
    # 2) 앞 4자리 후보 모으기: SVM 5개 + Gemini 5개
    from_svm = list(top(svm, [name], 5)[0])
    from_ai = gemini_codes(name)
    codes = list(dict.fromkeys(from_ai + from_svm))   # 합치고 중복 빼기
    return {"SVM 후보": from_svm, "Gemini 후보": from_ai, "추천": pick(name, codes)}


if __name__ == "__main__":
    for name in ["면 티셔츠", "가죽 지갑", "텀블러"]:
        print(f"\n===== {name} =====")
        answer = recommend(name)
        print("SVM 후보:", answer["SVM 후보"])
        print("Gemini 후보:", answer["Gemini 후보"])
        for i, r in enumerate(answer["추천"], start=1):
            row = items[items["hs"] == r["hs"]].iloc[0]
            cost = calculate(r["hs"], "중국", 1000, 100, 10, 1400)
            print(f"\n{i}순위 {r['hs']} | {row['호'][:30]} > {row['소호'][:30]} > {row['품목']}")
            print("  이유:", r["이유"])
            print("  일반 총비용:", cost["일반"]["총비용"], "/ FTA 총비용:", cost.get("FTA", {}).get("총비용", "없음"))