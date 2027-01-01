# train_risk.py : 추천이 틀릴 가능성을 예측하는 경고 모델
# 준비 : python train/evaluate.py 검증 150   ->   실행 : python train/train_risk.py
import sys

import joblib
import pandas as pd
from sklearn.ensemble import RandomForestClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import confusion_matrix, f1_score, precision_score, recall_score, roc_auc_score
from sklearn.model_selection import StratifiedGroupKFold, cross_val_predict
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.tree import DecisionTreeClassifier

sys.path.append("app")
from risk import COLUMNS, signals

svm = joblib.load("app/svm.joblib")


# 1) 시험 결과를 학습 표로 바꾸기 : 입력은 신호 7개, 정답은 틀렸으면 1
def make_table(kind):
    d = pd.read_csv(f"train/results/정답률_{kind}.csv", dtype=str).fillna("")
    d = d[d["SVM+Gemini"] != ""]
    X = pd.DataFrame([signals(svm, r["이름"], r["SVM+Gemini"].split()) for _, r in d.iterrows()])[COLUMNS]
    wrong = (d["SVM+Gemini"].str[:4] != d["정답"].str[:4]).astype(int).to_numpy()
    return X, wrong, d["정답"].str[:4].to_numpy()


# 2) 점수표 한 줄 만들기 (정밀도: 경고한 것 중 진짜 틀린 비율, 재현율: 틀린 것 중 경고한 비율)
def report(name, wrong, risk, cut):
    warn = (risk >= cut).astype(int)
    return {
        "방법": name,
        "ROC_AUC": round(roc_auc_score(wrong, risk), 3),
        "정밀도": round(precision_score(wrong, warn, zero_division=0), 3),
        "재현율": round(recall_score(wrong, warn, zero_division=0), 3),
        "F1": round(f1_score(wrong, warn, zero_division=0), 3),
        "경고_비율": round(warn.mean(), 3),
    }


X, y, group = make_table("검증")
print(f"학습 문제 {len(y)}개 / 틀린 문제 {y.sum()}개")
if len(y) < 80:
    print("※ 문제가 적어서 아래 숫자는 믿으면 안 돼요. 코드가 돌아가는지만 확인하세요.")

# 3) 기준 규칙과 모델 3개 비교 (5번 나눠서 시험, 같은 번호는 한쪽에만 넣기)
models = {
    "로지스틱회귀": make_pipeline(StandardScaler(), LogisticRegression(C=0.3, class_weight="balanced")),
    "의사결정나무": DecisionTreeClassifier(max_depth=3, min_samples_leaf=5, class_weight="balanced", random_state=42),
    "랜덤포레스트": RandomForestClassifier(300, min_samples_leaf=5, class_weight="balanced", random_state=42),
}
folds = StratifiedGroupKFold(5, shuffle=True, random_state=42)
rule = 1 - X["SVM과_1순위_같음"].to_numpy()
rows = [report("규칙: SVM과 다르면 경고", y, rule, 0.5)]
for name, model in models.items():
    risk = cross_val_predict(model, X, y, groups=group, cv=folds, method="predict_proba")[:, 1]
    rows.append(report(name, y, risk, 0.5))
table = pd.DataFrame(rows)
pd.set_option("display.unicode.east_asian_width", True)
pd.set_option("display.width", 200)
print("\n[검증 문제로 비교]")
print(table.to_string(index=False))
table.to_csv("train/results/경고모델_비교.csv", index=False, encoding="utf-8-sig")
if len(y) < 80:
    sys.exit("\n'검증 150'을 돌린 뒤 다시 실행하면 모델을 저장하고 최종 시험까지 해요.")

# 4) 로지스틱회귀를 전체 검증 문제로 학습하고 저장
best = models["로지스틱회귀"].fit(X, y)
joblib.dump(best, "app/risk.joblib")
weight = pd.Series(best[-1].coef_[0], COLUMNS).sort_values(key=abs, ascending=False).round(2)
print("\n[중요하게 본 신호] + 이면 틀릴 가능성이 올라감")
print(weight.to_string())

# 5) 마지막 시험 : 학습에 쓰지 않은 테스트 문제
Xt, yt, _ = make_table("테스트")
risk = best.predict_proba(Xt)[:, 1]
final = pd.DataFrame([report("규칙: SVM과 다르면 경고", yt, 1 - Xt["SVM과_1순위_같음"], 0.5), report("로지스틱회귀", yt, risk, 0.5)])
print(f"\n[테스트 문제 {len(yt)}개로 최종 시험]")
print(final.to_string(index=False))
print("\n혼동행렬 (줄: 실제 맞음/틀림, 칸: 경고 안 함/경고함)")
print(confusion_matrix(yt, risk >= 0.5))
final.to_csv("train/results/경고모델_최종.csv", index=False, encoding="utf-8-sig")
print("\n저장 완료: app/risk.joblib")
