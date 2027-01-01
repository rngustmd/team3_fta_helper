import { useEffect, useState } from "react";
import "./App.css";

// 나라와 그 나라의 통화
const CURRENCY = { 중국: "위안", 베트남: "동", 미국: "달러", EU: "유로", 일본: "엔", 인도: "루피" };
const COUNTRIES = Object.keys(CURRENCY);
// 인보이스의 가격 조건: 금액에 이미 들어 있는 비용은 다시 더하지 않는다
const TERMS = {
  FOB: { label: "상품값만 (FOB)", freight: false, insurance: false },
  CFR: { label: "운임 포함 (CFR)", freight: true, insurance: false },
  CIF: { label: "운임·보험료 포함 (CIF)", freight: true, insurance: true },
};
const API = "http://127.0.0.1:8000/api";

// 화면 표시용 함수 (비용과 세율은 서버가 계산한 값만 쓴다)
const won = (n) => `${n.toLocaleString("ko-KR")}원`;
const hsCode = (hs) => `${hs.slice(0, 4)}.${hs.slice(4, 6)}-${hs.slice(6)}`;
const fxDate = (d) => `${Number(d.slice(4, 6))}월 ${Number(d.slice(6))}일`;
const gap = (n) => (n > 0 ? `최대 ${won(n)} 차이` : "차이 없음");

export default function App() {
  // 1) 입력값, 결과, 오류, 기다리는 중인지 저장하는 곳
  const [form, setForm] = useState({
    name: "", country: "중국", terms: "FOB", goods: "", freight: "", insurance: "", fx: "",
  });
  const [data, setData] = useState(null);
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(false);
  const [rates, setRates] = useState(null);   // 관세청 주간환율

  // 화면이 열리면 환율을 받아서 빈 환율 칸 채우기
  useEffect(() => {
    fetch(`${API}/fx`)
      .then((res) => (res.ok ? res.json() : Promise.reject()))
      .then((fx) => {
        setRates(fx);
        setForm((f) => (f.fx === "" ? { ...f, fx: String(fx["환율"][f.country]) } : f));
      })
      .catch(() => {});   // 못 받으면 직접 입력
  }, []);

  // 2) 칸에 글자를 쓸 때마다 저장
  const change = (e) => setForm({ ...form, [e.target.name]: e.target.value });
  // 나라를 바꾸면 그 나라 환율로 바꾸기 (환율을 못 받았으면 비우기)
  const changeCountry = (e) => {
    const country = e.target.value;
    setForm({ ...form, country, fx: rates ? String(rates["환율"][country]) : "" });
  };
  const money = CURRENCY[form.country];
  const included = TERMS[form.terms];   // 금액에 이미 포함된 비용

  // 3) 버튼을 누르면 서버에 보내기
  async function submit(e) {
    e.preventDefault();
    const name = form.name.trim();
    setLoading(true);
    setError("");
    setData(null);
    try {
      const res = await fetch(`${API}/recommend`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          name,
          country: form.country,
          goods: Number(form.goods),
          freight: included.freight ? 0 : Number(form.freight),
          insurance: included.insurance ? 0 : Number(form.insurance),
          fx: Number(form.fx),
        }),
      });
      if (res.status === 422) throw new Error("입력값을 다시 확인해 주세요.");
      if (!res.ok) throw new Error("서버에서 오류가 났어요.");
      setData({ ...(await res.json()), name, country: form.country });
    } catch (err) {
      // 서버가 꺼져 있으면 TypeError가 난다
      setError(err instanceof TypeError ? "서버에 연결하지 못했어요. 서버가 켜져 있는지 확인해 주세요." : err.message);
    } finally {
      setLoading(false);
    }
  }

  return (
    <main>
      <header>
        <h1>수입 초보를 위한 FTA 관세 비교 AI 도우미</h1>
        <p>상품 이름을 넣으면 HS코드 후보 3개와 총 수입비용을 비교해 드려요.</p>
      </header>

      <form className="box" onSubmit={submit}>
        <h2>수입 정보 입력</h2>
        <label className="name">상품 이름
          <input name="name" value={form.name} onChange={change} placeholder="예: 스테인리스 진공 텀블러" maxLength={200} required />
        </label>
        <label className="wide">수입할 나라
          <select name="country" value={form.country} onChange={changeCountry}>
            {COUNTRIES.map((c) => <option key={c}>{c}</option>)}
          </select>
        </label>
        <label className="wide">가격 조건
          <select name="terms" value={form.terms} onChange={change}>
            {Object.entries(TERMS).map(([code, t]) => <option key={code} value={code}>{t.label}</option>)}
          </select>
        </label>
        <NumberInput label="인보이스 금액" unit={money} name="goods" min="0.01" value={form.goods} onChange={change} />
        <NumberInput label="운임" unit={money} name="freight" min="0" value={form.freight} onChange={change} included={included.freight} />
        <NumberInput label="보험료" unit={money} name="insurance" min="0" value={form.insurance} onChange={change} included={included.insurance} />
        <NumberInput label="환율" unit={`1${money}당 원`} name="fx" min="0.0001" value={form.fx} onChange={change} />
        <button disabled={loading}>{loading ? "찾는 중…" : "관세 비교하기"}</button>
        <ul className="hints">
          <li>상품 이름에 재질과 용도를 함께 쓰면 더 정확하게 찾을 수 있어요.</li>
          <li>가격 조건은 인보이스 금액에 운임과 보험료가 들어 있는지를 뜻해요. 인보이스에서 확인하세요. EXW, DDP 등 다른 조건은 계산이 다를 수 있어요.</li>
          {rates && <li>환율은 관세청 주간환율({fxDate(rates["적용시작"])}부터 적용){rates["지난환율"] ? " 중 마지막으로 받은 값이에요. 최신 환율인지 확인하세요." : "이에요. 직접 고칠 수도 있어요."}</li>}
          {!rates && ["일본", "베트남"].includes(form.country) && <li>은행 환율이 100{money} 기준이면 100으로 나눠서 넣으세요.</li>}
          <li>다른 통화로 결제한다면 금액과 환율을 모두 그 통화 기준으로 넣으세요. 개인정보와 회사 비밀은 넣지 마세요.</li>
        </ul>
      </form>

      <div aria-live="polite">
        {loading && <p className="box wait">AI가 HS코드를 찾고 있어요. 잠시만 기다려 주세요.</p>}
        {error && <p className="box error">{error}</p>}
        {data && <Result data={data} />}
      </div>

      <section className="box notice">
        <h2>수입 전에 확인하세요</h2>
        <ul>
          <li>2026년 2월 세율 자료 기준이에요.</li>
          <li>실제 관세는 수입신고를 하는 날의 관세청 환율로 계산돼요.</li>
          <li>FTA 세율을 적용받으려면 원산지증명서가 필요해요.</li>
          <li>AI 추천은 틀릴 수 있어요. 최종 HS코드는 관세사나 관세청에 확인하세요.</li>
        </ul>
      </section>
    </main>
  );
}

function NumberInput({ label, unit, included = false, value, ...props }) {
  return (
    <label>
      <span>{label} <i>({unit})</i></span>
      <input type="number" step="any" required {...props}
        value={included ? "" : value} disabled={included} placeholder={included ? "입력 불필요" : ""} />
    </label>
  );
}

// 4) 결과 요약과 후보 카드
function Result({ data }) {
  const red = data.signal === "빨강";
  const hasFta = data.items.some((item) => item.FTA);
  // 세금(관세+부가세)이 가장 큰 값을 막대 길이 100%로 쓰기
  const tax = (c) => (c ? c["관세"] + c["부가세"] : 0);
  const maxTax = Math.max(...data.items.flatMap((item) => [tax(item["일반"]), tax(item.FTA)]));

  return (
    <>
      {data["방식"] === "SVM" && (
        <p className="box warn">지금은 Gemini가 응답하지 않아 머신러닝(SVM)만으로 골랐어요. 정확도가 낮으니 잠시 뒤에 다시 해보세요.</p>
      )}
      {data["경고"] && (
        <p className="box warn"><b>1순위 추천이 틀릴 수 있어요.</b> 머신러닝(SVM)과 Gemini의 판단이 달라요. 후보 3개를 모두 비교하고, 관세사나 관세청에 꼭 확인하세요.</p>
      )}

      <section className="summary">
        <div>
          <p>결과 요약 · {data.name} · {data.country}</p>
          <h2><span className={red ? "dot red" : "dot green"} />{red ? "코드에 따라 비용이 달라져요" : "어느 후보든 비용이 같아요"}</h2>
          {!red && <p>비용이 같다는 뜻이지, 코드가 맞다는 뜻은 아니에요.</p>}
        </div>
        <dl>
          <dt>일반 세율</dt>
          <dd className={data.diff["일반"] > 0 ? "bad" : "good"}>{gap(data.diff["일반"])}</dd>
        </dl>
        <dl>
          <dt>FTA 적용</dt>
          {hasFta
            ? <dd className={data.diff.FTA > 0 ? "bad" : "good"}>{gap(data.diff.FTA)}</dd>
            : <dd>더 낮은 세율 없음</dd>}
        </dl>
      </section>

      <div className="list-title">
        <h2>HS코드 후보 {data.items.length}개</h2>
        <span className="legend">막대는 내는 세금이에요 <i className="key duty" />관세 <i className="key vat" />부가세</span>
      </div>
      <div className="cards">
        {data.items.map((item, i) => <Card key={item.hs} item={item} rank={i + 1} maxTax={maxTax} />)}
      </div>
    </>
  );
}

// 5) 세금 막대: 관세와 부가세를 이어 붙여 후보끼리 길이로 비교
function TaxBar({ cost, max }) {
  const width = (n) => ({ width: `${max > 0 ? (n / max) * 100 : 0}%` });
  const text = `관세 ${won(cost["관세"])} + 부가세 ${won(cost["부가세"])}`;
  return (
    <div className="tax" title={text}>
      <div className="bar" aria-hidden="true">
        {cost["관세"] > 0 && <i className="duty" style={width(cost["관세"])} />}
        <i className="vat" style={width(cost["부가세"])} />
      </div>
      <small>{text}</small>
    </div>
  );
}

function Card({ item, rank, maxTax }) {
  // 이름에서 반복되는 말을 빼고, 가장 자세한 이름을 제목으로 쓰기
  const parts = [...new Set(item["이름"].split(" > "))];
  const last = parts.at(-1);
  const plain = parts.map((x) => x.replace(/[([].*?[)\]]/g, "").trim());   // 괄호 설명 빼기
  const upper = plain.slice(0, -1).findLast((x) => x !== "기타");
  const title = last === "기타" && upper ? `${upper.slice(0, 40)} 중 기타` : last;
  const group = parts.slice(0, -1).join(" > ");

  return (
    <article className="box">
      <h3><span className={rank === 1 ? "rank first" : "rank"}>{rank}순위</span>{hsCode(item.hs)}</h3>
      <p className="item-name">{title}</p>
      <p className="group" title={group}>{group}</p>

      <div className="price">
        <span>일반 <b>{item["일반세율"]}%</b></span>
        <strong>{won(item["일반"]["총비용"])}</strong>
        <TaxBar cost={item["일반"]} max={maxTax} />
      </div>
      {item.FTA ? (
        <div className="price fta">
          <span>{item["협정"].replace(/^RCEP_.*/, "RCEP").replace("_", " ")} <b>{item["FTA세율"]}%</b></span>
          <strong>{won(item.FTA["총비용"])}</strong>
          <TaxBar cost={item.FTA} max={maxTax} />
          <p className="save">일반 세율보다 {won(item["일반"]["총비용"] - item.FTA["총비용"])} 절약</p>
        </div>
      ) : (
        <div className="price none">일반 세율보다 낮은 FTA 세율이 없어요.</div>
      )}

      {item["주의"].map((text) => <p className="caution" key={text}>⚠️ {text.replace(".0%", "%")}</p>)}
      <p className="reason"><b>이유</b> {item["이유"]}</p>
    </article>
  );
}
