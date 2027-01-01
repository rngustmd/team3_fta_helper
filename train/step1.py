import pandas as pd
pd.set_option("display.unicode.east_asian_width", True)

items = pd.read_csv("data/items.csv", dtype=str)
rates = pd.read_csv("data/rates.csv", dtype={"hs": str})

word = "티셔츠"
found = items[items["품목"].str.contains(word)]
result = found.merge(rates, on="hs")

print(result[["hs", "소호", "품목", "기본", "WTO", "한중FTA"]])