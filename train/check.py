import os
import pandas as pd

# 한글이 섞여도 출력 줄이 맞게 하기
pd.set_option("display.unicode.east_asian_width", True)
pd.set_option("display.width", 200)
pd.set_option("display.max_rows", None)

items = pd.read_csv("data/items.csv", dtype=str)
rates = pd.read_csv("data/rates.csv", dtype={"hs": str})
evals = pd.read_csv("data/eval.csv", dtype=str)
files = {"items": items, "rates": rates, "eval": evals}

# 1. 파일별 기본 점검
summary = pd.DataFrame([
    {
        "파일": name,
        "행": len(df),
        "열": len(df.columns),
        "중복된 행": df.duplicated().sum(),
        "10자리 아닌 번호": (df["hs"].str.len() != 10).sum(),
        "번호순 정렬": "예" if df["hs"].is_monotonic_increasing else "아니오",
    }
    for name, df in files.items()
])
print("\n===== 기본 점검 =====")
print(summary.to_string(index=False))

# 2. 결측치 표 만들기 (많은 순서로 정렬)
missing = pd.DataFrame([
    {
        "파일": name,
        "열": col,
        "전체 행": len(df),
        "빈칸 수": df[col].isna().sum(),
        "빈칸 비율(%)": round(df[col].isna().mean() * 100, 1),
    }
    for name, df in files.items()
    for col in df.columns
])
missing = missing.sort_values("빈칸 수", ascending=False, kind="stable")
print("\n===== 결측치 (빈칸이 있는 열만) =====")
print(missing[missing["빈칸 수"] > 0].to_string(index=False))

# 3. 세율 범위 (최고 세율이 높은 순서로 정렬)
rate_range = rates.drop(columns=["hs", "종량세주의"]).agg(["min", "max"]).T
rate_range = rate_range.sort_values("max", ascending=False)
print("\n===== 세율 범위 =====")
print(rate_range)

# 4. 파일끼리 비교
valid = set(evals[evals["구분"] == "검증"]["hs"])
test = set(evals[evals["구분"] == "테스트"]["hs"])
print("\n===== 파일 비교 =====")
print("한쪽에만 있는 번호:", len(set(items["hs"]) ^ set(rates["hs"])))
print("사전에 없는 시험 정답:", (~evals["hs"].isin(items["hs"])).sum())
print("검증과 테스트에 겹치는 번호:", len(valid & test))

# 5. 결과를 파일로 저장
os.makedirs("train/results", exist_ok=True)
summary.to_csv("train/results/기본점검.csv", index=False, encoding="utf-8-sig")
missing.to_csv("train/results/결측치.csv", index=False, encoding="utf-8-sig")
print("\n저장 완료: train/results 폴더")