import pandas as pd

rates = pd.read_csv("data/rates.csv", dtype={"hs": str}).set_index("hs")

FTA = {
    "중국": ["한중FTA", "RCEP_중국"],
    "베트남": ["한베트남FTA", "한아세안FTA", "RCEP_아세안"],
    "미국": ["한미FTA"],
    "EU": ["한EU_FTA"],
    "일본": ["RCEP_일본"],
    "인도": ["한인도CEPA"],
}

def cost(base, rate):
    duty = base * rate / 100
    vat = (base + duty) * 0.1
    return {"관세": round(duty), "부가세": round(vat), "총비용": round(base + duty + vat)}

def calculate(hs, country, goods, freight, insurance, fx):
    row = rates.loc[hs]
    base = (goods + freight + insurance) * fx

    # 일반 세율: 기본과 WTO 중 낮은 것
    general = row[["기본", "WTO"]].min()

    # FTA 세율: 일반 세율보다 낮은 것 중 가장 낮은 것
    fta = row[FTA[country]].dropna().astype(float)
    fta = fta[fta < general]

    result = {"과세가격": round(base), "일반세율": general, "일반": cost(base, general)}
    if len(fta) > 0:
        result["협정"] = fta.idxmin()
        result["FTA세율"] = fta.min()
        result["FTA"] = cost(base, fta.min())

    if row["종량세주의"] == 1:
        result["주의1"] = "무게나 수량으로도 관세를 매기는 품목"
    if pd.notna(row["추천없을때_세율"]):
        result["주의2"] = f"일반 세율은 추천을 못 받으면 {row['추천없을때_세율']:g}%"
    return result

if __name__ == "__main__":
    tests = [("면 티셔츠", "6109101000"), ("참깨", "1207400000")]
    for name, hs in tests:
        print(f"\n===== {name} ({hs}) =====")
        for key, value in calculate(hs, "중국", 1000, 100, 10, 1400).items():
            print(f"{key}: {value}")