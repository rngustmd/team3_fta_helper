# risk.py : 추천이 틀릴 가능성을 판단할 때 보는 신호 만들기 (학습과 서비스가 같이 쓴다)
COLUMNS = ["SVM_1등점수", "SVM_1등2등차이", "추천번호의_SVM점수", "SVM과_1순위_같음", "SVM_5등안에_있음", "후보_3개중_같은번호", "글자수"]


def signals(svm, name, picks):
    """name: 상품 이름, picks: 추천된 HS코드 목록 (1순위부터)"""
    score = svm.decision_function([name])[0]
    order = score.argsort()[::-1]
    rank = [svm.classes_[i] for i in order[:5]]
    first = picks[0][:4]   # 최종 1순위의 앞 4자리
    return {
        "SVM_1등점수": score[order[0]],
        "SVM_1등2등차이": score[order[0]] - score[order[1]],
        "추천번호의_SVM점수": score[list(svm.classes_).index(first)],
        "SVM과_1순위_같음": int(first == rank[0]),
        "SVM_5등안에_있음": int(first in rank),
        "후보_3개중_같은번호": sum(p[:4] == first for p in picks),
        "글자수": len(name),
    }
