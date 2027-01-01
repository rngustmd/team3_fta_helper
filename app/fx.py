# fx.py : 관세청 주간환율(과세환율) 가져오기
import json
import os
from datetime import date, datetime
from urllib.parse import quote, unquote
from urllib.request import urlopen
from xml.etree import ElementTree

from dotenv import load_dotenv

load_dotenv()
URL = "https://apis.data.go.kr/1220000/retrieveTrifFxrtInfo/getRetrieveTrifFxrtInfo"
FILE = "data/fx.json"   # API가 안 될 때 쓸, 마지막으로 받은 환율
CURRENCY = {"중국": "CNY", "베트남": "VND", "미국": "USD", "EU": "EUR", "일본": "JPY", "인도": "INR"}
cache = {}              # 하루에 한 번만 부르기


# 1) 관세청 API에서 오늘 적용되는 수입 환율 받기 (모두 외화 1단위당 원)
def download():
    key = quote(unquote(os.environ["DATA_GO_KR_KEY"]), safe="")
    today = date.today().strftime("%Y%m%d")
    text = urlopen(f"{URL}?serviceKey={key}&aplyBgnDt={today}&weekFxrtTpcd=2", timeout=5).read().decode("utf-8")
    items = {i.findtext("currSgn"): i for i in ElementTree.fromstring(text).findall(".//item")}
    return {
        "적용시작": items["USD"].findtext("aplyBgnDt"),
        "환율": {country: float(items[code].findtext("fxrt")) for country, code in CURRENCY.items()},
    }


# 2) API가 되면 저장하고, 안 되면 저장해 둔 환율 쓰기
def get_fx():
    today = date.today()
    if today in cache:
        return cache[today]
    try:
        data = download()
        with open(FILE, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
        cache[today] = data
    except Exception as e:
        print("환율 API 실패:", type(e).__name__)   # 주소에 키가 있으므로 자세한 내용은 출력하지 않기
        with open(FILE, encoding="utf-8") as f:
            data = json.load(f)
    days = (today - datetime.strptime(data["적용시작"], "%Y%m%d").date()).days
    data["지난환율"] = days >= 7   # 일주일이 지났으면 화면에 알리기
    return data
