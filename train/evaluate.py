# evaluate.py : SVM만 / Gemini만 / SVM+Gemini 정답률 비교
# 실행 위치 : team3_fta_helper 폴더
# 연습 : python train/evaluate.py 검증 20
# 경고 모델용 : python train/evaluate.py 검증 220 경고용   (Gemini만 쓰는 시험을 빼서 한 문제에 2번만 부름)
# 본 시험 : python train/evaluate.py 테스트 200   (멈춰도 다시 실행하면 이어서 진행)
import contextlib
import io
import os
import sys
import time

import pandas as pd

sys.path.append("app")
import recommend as rec
from Service import svm_only

kind = sys.argv[1] if len(sys.argv) > 1 else "검증"
count = int(sys.argv[2]) if len(sys.argv) > 2 else 20
MODEL = "gemini-3.5-flash-lite"
rec.MODELS = [MODEL]   # 점수를 비교하려면 모델을 하나로 고정해야 한다
METHODS = ["SVM만", "Gemini만", "SVM+Gemini"]
FAST = len(sys.argv) > 3 and sys.argv[3] == "경고용"
FILE = f"train/results/정답률_{kind}.csv"


# 1) Gemini가 붐비면 기다렸다가 다시 하기
def patient(work):
    for wait in [20, 40, 60, 0]:
        try:
            with contextlib.redirect_stdout(io.StringIO()):
                return work()
        except RuntimeError:
            if wait:
                print(f"  Gemini가 붐벼서 {wait}초 기다려요")
                time.sleep(wait)
    sys.exit("Gemini가 계속 붐벼서 멈췄어요. 나중에 같은 명령을 실행하면 이어서 해요.")


# 2) 한 문제를 세 가지 방법으로 풀기 (10자리 후보 3개씩)
def solve(name):
    from_svm = list(rec.top(rec.svm, [name], 5)[0])
    from_ai = patient(lambda: rec.gemini_codes(name))
    both = list(dict.fromkeys(from_ai + from_svm))
    return {
        "SVM만": [r["hs"] for r in svm_only(name)],
        "Gemini만": [r["hs"] for r in patient(lambda: rec.pick(name, from_ai))] if from_ai and not FAST else [],
        "SVM+Gemini": [r["hs"] for r in patient(lambda: rec.pick(name, both))],
    }


# 3) 문제 뽑기 (항상 같은 문제가 나오도록 42로 고정)
evals = pd.read_csv("data/eval.csv", dtype=str)
quiz = evals[evals["구분"] == kind].sample(frac=1, random_state=42).head(count)

os.makedirs("train/results", exist_ok=True)
done = pd.read_csv(FILE, dtype=str).fillna("") if os.path.exists(FILE) else pd.DataFrame(columns=["이름"])

# 4) 한 문제 풀 때마다 바로 저장
for i, q in enumerate(quiz.itertuples(), start=1):
    if q.이름 in set(done["이름"]):
        continue
    answer = solve(q.이름)
    row = {"이름": q.이름, "정답": q.hs, **{m: " ".join(answer[m]) for m in METHODS}}
    done = pd.concat([done, pd.DataFrame([row])], ignore_index=True)
    done.to_csv(FILE, index=False, encoding="utf-8-sig")
    print(f"{i}/{count} {q.이름[:20]}")

# 5) 채점
if FAST:
    METHODS.remove("Gemini만")   # 풀지 않은 방법은 채점하지 않기
done = done[done["이름"].isin(quiz["이름"])]
table = []
for m in METHODS:
    picks = done[m].str.split()
    line = {"방법": m}
    for digit in [4, 10]:
        right = [[p[:digit] == a[:digit] for p in ps] for ps, a in zip(picks, done["정답"])]
        line[f"{digit}자리 1순위"] = f"{sum(r[0] for r in right if r) / len(done):.1%}"
        line[f"{digit}자리 3개 안"] = f"{sum(any(r) for r in right) / len(done):.1%}"
    table.append(line)
table = pd.DataFrame(table)
pd.set_option("display.unicode.east_asian_width", True)
pd.set_option("display.width", 200)
print(f"\n{kind} 문제 {len(done)}개 / 모델: {MODEL}")
print(table.to_string(index=False))
table.to_csv(f"train/results/정답률_{kind}{'_경고용' if FAST else ''}_요약.csv", index=False, encoding="utf-8-sig")
