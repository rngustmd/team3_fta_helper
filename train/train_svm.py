import joblib
import numpy as np
import pandas as pd
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.pipeline import make_pipeline
from sklearn.svm import LinearSVC


def top(model, names, k=3):
    """점수가 높은 순서로 HS코드 앞 4자리 후보 k개 고르기"""
    scores = model.decision_function(names)
    order = np.argsort(-scores, axis=1)[:, :k]
    return model.classes_[order]


if __name__ == "__main__":
    # 1. 공부할 자료 만들기: 상품 이름(문제)과 HS코드 앞 4자리(정답)
    items = pd.read_csv("data/items.csv", dtype=str)
    items["앞4자리"] = items["hs"].str[:4]
    study = items.melt("앞4자리", ["호", "소호", "품목", "성질"], value_name="이름")
    study = study.dropna()[["이름", "앞4자리"]].drop_duplicates()
    study = study[study["이름"] != "기타"]
    print("공부할 이름 수:", len(study))

    # 2. 학습: 글자를 1~3개씩 잘라 숫자로 바꾼 뒤 SVM으로 공부
    model = make_pipeline(
        TfidfVectorizer(analyzer="char_wb", ngram_range=(1, 3), sublinear_tf=True),
        LinearSVC(class_weight="balanced"),
    )
    model.fit(study["이름"], study["앞4자리"])
    model[-1].sparsify()
    joblib.dump(model, "app/svm.joblib", compress=3)
    print("학습 완료: app/svm.joblib 저장")

    # 3. 연습 문제(검증)로 정답률 확인
    evals = pd.read_csv("data/eval.csv", dtype=str)
    valid = evals[evals["구분"] == "검증"]
    pred = top(model, valid["이름"])
    real = valid["hs"].str[:4].to_numpy()
    print(f"\n검증 문제 {len(valid)}개 (앞 4자리 기준)")
    print(f"1순위 정답률: {(pred[:, 0] == real).mean():.1%}")
    print(f"3개 안 정답률: {(pred == real[:, None]).any(axis=1).mean():.1%}")

    # 4. 직접 넣어 보기
    names = items.drop_duplicates("앞4자리").set_index("앞4자리")["호"]
    for word in ["면 티셔츠", "가죽 지갑", "텀블러"]:
        print(f"\n[{word}]")
        for h in top(model, [word])[0]:
            print(" ", h, names[h][:40])