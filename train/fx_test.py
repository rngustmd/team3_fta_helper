import os
from datetime import date
from urllib.parse import quote, unquote
from urllib.request import urlopen
from xml.etree import ElementTree
from dotenv import load_dotenv

load_dotenv()
key = quote(unquote(os.environ["DATA_GO_KR_KEY"]), safe="")   # Encoding, Decoding 키 모두 가능
today = date.today().strftime("%Y%m%d")
url = ("https://apis.data.go.kr/1220000/retrieveTrifFxrtInfo/getRetrieveTrifFxrtInfo"
       f"?serviceKey={key}&aplyBgnDt={today}&weekFxrtTpcd=2")   # 2 = 수입

try:
    text = urlopen(url, timeout=10).read().decode("utf-8")
except Exception as e:
    raise SystemExit(f"접속 실패: {type(e).__name__} {getattr(e, 'code', '')}")

items = ElementTree.fromstring(text).findall(".//item")
if not items:
    print("환율이 없어요. 서버 답:", text[:500])
for item in items:
    if item.findtext("currSgn") in ["CNY", "VND", "USD", "EUR", "JPY", "INR"]:
        print(item.findtext("currSgn"), item.findtext("fxrt"), "적용 시작:", item.findtext("aplyBgnDt"))