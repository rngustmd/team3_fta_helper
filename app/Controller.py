# Controller.py : 화면의 요청을 받는 곳
from typing import Literal
from fastapi import APIRouter
from pydantic import BaseModel, Field
from Service import compare
from fx import get_fx

router = APIRouter(prefix="/api")


# 1) 받을 값의 모양 (잘못된 값이 오면 자동으로 422 오류)
class Product(BaseModel):
    name: str = Field(min_length=1, max_length=200)
    country: Literal["중국", "베트남", "미국", "EU", "일본", "인도"]
    goods: float = Field(gt=0)
    freight: float = Field(ge=0)
    insurance: float = Field(ge=0)
    fx: float = Field(gt=0)


# 2) HS코드 추천 + 비용 비교
# {"name":"텀블러","country":"중국","goods":1000,"freight":100,"insurance":10,"fx":1400}
@router.post("/recommend")
def recommend_api(p: Product):
    return compare(p.name, p.country, p.goods, p.freight, p.insurance, p.fx)


# 3) 관세청 주간환율
@router.get("/fx")
def fx_api():
    return get_fx()
