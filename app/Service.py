# Service.py : 추천과 비용 계산을 합치는 곳
from calc import calculate
from recommend import recommend, top, svm, items


# 1) Gemini가 안 될 때 : SVM 결과만으로 3개 고르기
def svm_only(name):
    result = []
    for code in top(svm, [name], 3)[0]:
        group = items[items["앞4자리"] == code].reset_index(drop=True)
        names = group["호"] + " " + group["소호"] + " " + group["품목"]
        score = (svm[0].transform(names) @ svm[0].transform([name]).T).toarray()
        best = group.loc[score.argmax()]   # 이름이 가장 비슷한 상품
        result.append({"hs": best["hs"], "이유": "Gemini가 응답하지 않아 머신러닝(SVM)만으로 골랐어요."})
    return result


# 2) 추천 -> 후보별 비용 계산 -> 비용 차이 비교
def compare(name, country, goods, freight, insurance, fx):
    warn = False
    try:
        answer = recommend(name)
        picks = answer["추천"]
        method = "SVM + Gemini"
        # SVM 1등과 최종 1순위의 앞 4자리가 다르면 틀릴 가능성이 높다고 경고
        warn = bool(picks) and picks[0]["hs"][:4] != answer["SVM 후보"][0]
    except Exception as e:
        print("Gemini 실패:", type(e).__name__, str(e)[:100])
        picks = []
    if not picks:
        picks = svm_only(name)
        method = "SVM"

    results = []
    for p in picks:
        row = items[items["hs"] == p["hs"]].iloc[0]
        cost = calculate(p["hs"], country, goods, freight, insurance, fx)
        results.append({
            "hs": p["hs"],
            "이름": " > ".join(x for x in [row["호"], row["소호"], row["품목"]] if x),
            "이유": p["이유"],
            "과세가격": cost["과세가격"],
            "일반세율": float(cost["일반세율"]),
            "일반": cost["일반"],
            "협정": cost.get("협정"),
            "FTA세율": float(cost["FTA세율"]) if "FTA" in cost else None,
            "FTA": cost.get("FTA"),
            "주의": [cost[k] for k in ["주의1", "주의2"] if k in cost],
        })

    # 3) 후보끼리 총비용이 얼마나 차이 나는지 (FTA가 없으면 일반 비용으로 비교)
    general = [r["일반"]["총비용"] for r in results]
    fta = [(r["FTA"] or r["일반"])["총비용"] for r in results]
    diff = {"일반": max(general) - min(general), "FTA": max(fta) - min(fta)}
    signal = "빨강" if max(diff.values()) > 0 else "초록"
    return {"방식": method, "경고": warn, "signal": signal, "diff": diff, "items": results}