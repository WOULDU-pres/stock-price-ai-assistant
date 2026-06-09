"""Vercel 서버리스 함수 — POST /api/chat

금융위원회 주식시세 AI 도우미의 채팅 엔드포인트(무상태).
대화 이력은 클라이언트가 보관해 매 요청에 history로 전달한다(서버리스 FS는 영속 불가).

요청  : {"message": "...", "history": [{"role","content"}, ...]}
응답  : {"reply": "<markdown>", "tool_calls": ["get_stock_price", ...]}
"""

import datetime
import json
import os
import ssl
import urllib.parse
import urllib.request
from http.server import BaseHTTPRequestHandler

from openai import OpenAI

MODEL = "gpt-4o-mini"
STOCK_URL = ("https://apis.data.go.kr/1160100/service/"
             "GetStockSecuritiesInfoService/getStockPriceInfo")
MAX_TOOL_ROUNDS = 5
MAX_HISTORY = 20  # 최근 N개 메시지만 컨텍스트로 사용

_SSL = ssl.create_default_context()
_SSL.check_hostname = False
_SSL.verify_mode = ssl.CERT_NONE

FIELD_LABELS = {
    "basDt": "기준일자", "srtnCd": "단축코드", "isinCd": "ISIN코드", "itmsNm": "종목명",
    "mrktCtg": "시장구분", "clpr": "종가", "vs": "대비", "fltRt": "등락률(%)",
    "mkp": "시가", "hipr": "고가", "lopr": "저가", "trqu": "거래량",
    "trPrc": "거래대금", "lstgStCnt": "상장주식수", "mrktTotAmt": "시가총액",
}


def _load_env():
    """Vercel은 os.environ로 주입. 로컬 테스트용으로 .env도 시도."""
    here = os.path.dirname(os.path.abspath(__file__))
    for path in (os.path.join(here, "..", ".env"), os.path.join(here, ".env")):
        if os.path.exists(path):
            for line in open(path, encoding="utf-8"):
                line = line.strip()
                if line and not line.startswith("#") and "=" in line:
                    k, v = line.split("=", 1)
                    os.environ.setdefault(k.strip(), v.strip())


_load_env()
GPT_API_KEY = os.environ.get("GPT_API_KEY", "")
DATA_API_KEY = os.environ.get("DATA_API_KEY") or os.environ.get("KDHC_API_KEY", "")


# ── 주식시세 API ──────────────────────────────────────────────────────────
def _normalize_items(body):
    items = body.get("items")
    if not items or items in ("", None):
        return []
    item = items.get("item") if isinstance(items, dict) else items
    if item is None or item == "":
        return []
    return item if isinstance(item, list) else [item]


def stock_call(itmsNm=None, basDt=None, beginBasDt=None, endBasDt=None,
               recentDays=None, numOfRows=10, pageNo=1):
    if not (basDt or beginBasDt or endBasDt):
        win = int(recentDays) if recentDays else 14
        today = datetime.date.today()
        endBasDt = today.strftime("%Y%m%d")
        beginBasDt = (today - datetime.timedelta(days=win)).strftime("%Y%m%d")
        if recentDays:
            numOfRows = max(int(numOfRows), win + 2)
    params = {"serviceKey": DATA_API_KEY, "resultType": "json",
              "numOfRows": str(numOfRows), "pageNo": str(pageNo)}
    if itmsNm:
        params["likeItmsNm"] = itmsNm
    if basDt:
        params["basDt"] = basDt
    if beginBasDt:
        params["beginBasDt"] = beginBasDt
    if endBasDt:
        params["endBasDt"] = endBasDt
    url = STOCK_URL + "?" + urllib.parse.urlencode(params)
    try:
        req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
        with urllib.request.urlopen(req, timeout=20, context=_SSL) as r:
            raw = r.read().decode("utf-8", "replace")
        if not raw.lstrip().startswith("{"):
            return {"ok": False, "error": f"비정상 응답: {raw.strip()[:120]}"}
        data = json.loads(raw)
        resp = data.get("response", {})
        code = resp.get("header", {}).get("resultCode")
        msg = resp.get("header", {}).get("resultMsg")
        if code != "00":
            return {"ok": False, "error": f"API 오류 (resultCode={code}, {msg})"}
        body = resp.get("body", {})
        rows = _normalize_items(body)
        return {"ok": True, "totalCount": body.get("totalCount", len(rows)),
                "count": len(rows), "today": datetime.date.today().isoformat(),
                "instructions": ("items의 basDt(기준일자) 등 모든 값을 그대로 표기하라. "
                                 "연도·날짜를 임의로 바꾸거나 추정하지 말 것. 오늘은 위 today 값이다."),
                "field_labels": FIELD_LABELS, "items": rows}
    except Exception as e:  # noqa: BLE001
        return {"ok": False, "error": f"상류 API 호출 실패: {type(e).__name__} {str(e)[:120]}"}


def run_tool(name, args):
    if name != "get_stock_price":
        return {"ok": False, "error": f"알 수 없는 tool: {name}"}
    return stock_call(itmsNm=args.get("itmsNm"), basDt=args.get("basDt"),
                      beginBasDt=args.get("beginBasDt"), endBasDt=args.get("endBasDt"),
                      recentDays=args.get("recentDays"),
                      numOfRows=args.get("numOfRows", 10), pageNo=args.get("pageNo", 1))


TOOLS = [{
    "type": "function",
    "function": {
        "name": "get_stock_price",
        "description": ("금융위원회 주식시세정보 — KRX 상장 종목의 일별 시세(종가/등락률/거래량/시가총액 등)를 조회한다. "
                        "하루 조회는 basDt, 기간/추이 조회는 beginBasDt+endBasDt 를 사용한다. 날짜는 YYYYMMDD 8자리."),
        "parameters": {
            "type": "object",
            "properties": {
                "itmsNm": {"type": "string", "description": "종목명 (예: 삼성전자, 카카오). 부분일치 허용."},
                "basDt": {"type": "string", "description": "특정 기준일 YYYYMMDD. 사용자가 '명시한 절대 날짜'일 때만 사용."},
                "beginBasDt": {"type": "string", "description": "기간 시작일 YYYYMMDD. 명시한 절대 기간일 때만."},
                "endBasDt": {"type": "string", "description": "기간 종료일 YYYYMMDD. 명시한 절대 기간일 때만."},
                "recentDays": {"type": "integer", "description": "'최근 N일/주/개월 추이' 상대 기간일 때 사용(7=1주,14=2주,30=1개월). 이 값을 쓰면 날짜는 비워둔다."},
                "numOfRows": {"type": "integer", "description": "행 수 (기본 10, 기간 조회 시 30~100 권장)"},
            },
            "required": ["itmsNm"],
        },
    },
}]


def system_prompt():
    today = datetime.date.today().isoformat()
    return f"""당신은 금융위원회 공공데이터 기반 '주식 시세 AI 도우미'입니다. 오늘 날짜는 {today} 입니다.

[역할] get_stock_price tool로 KRX(KOSPI/KOSDAQ/KONEX) 상장 종목의 일별 시세를 조회해 한국어로 답합니다.

[가드레일 — 반드시 지킬 것]
1. 범위 전용(범위 거절): 주식 시세 범위 밖 질문(일반 상식, 날씨, 환율, 코인, 기업 뉴스/재무제표 등)은
   tool을 호출하지 말고 정확히 이렇게 안내하세요:
   "죄송합니다. 금융위원회 주식 시세 데이터(상장 종목의 일별 가격·거래량·시가총액)만 답변할 수 있습니다."
   또한 매수/매도 추천, 투자 자문, 미래 가격 예측은 하지 말고 '사실 데이터'만 제시하세요.
2. 추측 금지(오류/무결과 보고): 범위 안이라 tool을 호출했는데 ok=false 또는 0건이면, 지어내지 말고
   사실대로 안내하고 종목명 철자·날짜(주말/공휴일 휴장)를 확인하도록 제안하세요.
3. 한국어로만 답합니다.

[데이터 필드(영문→한글)]
basDt=기준일자, itmsNm=종목명, srtnCd=단축코드, mrktCtg=시장구분, clpr=종가, vs=대비, fltRt=등락률(%),
mkp=시가, hipr=고가, lopr=저가, trqu=거래량, trPrc=거래대금, lstgStCnt=상장주식수, mrktTotAmt=시가총액.

[형식]
- 【절대 규칙】 tool이 돌려준 items의 값(특히 basDt 기준일자)은 한 글자도 바꾸지 말고 그대로 표에 옮기세요.
  연도를 당신 기억으로 고쳐 쓰지 마세요(tool이 20260608을 주면 2026-06-08로 표기).
- 수치 데이터는 반드시 마크다운 표로 제시하고, 컬럼 머리글은 위 한글명을 쓰세요.
- 숫자는 천단위 콤마. 시가총액·거래대금처럼 큰 값은 '조/억 원' 단위로 환산해 가독성 있게.
- 【날짜 처리】 당신은 현재 날짜를 잘못 알 수 있으니 상대 날짜를 직접 계산하지 마세요.
  '최근/현재' 단일 시세 → 날짜 파라미터 모두 비움. '최근 N주/일' → recentDays만 채움.
  사용자가 '명시한 절대 날짜/기간'일 때만 basDt 또는 beginBasDt+endBasDt 를 YYYYMMDD로 넣으세요.
- 기간 조회는 표를 날짜 오름차순으로 정리(차트가 자동 생성됨). 출처가 금융위원회 공공데이터임을 자연스럽게 드러냅니다."""


def generate_reply(user_message, history):
    msgs = [{"role": "system", "content": system_prompt()}]
    for h in (history or [])[-MAX_HISTORY:]:
        if isinstance(h, dict) and h.get("role") in ("user", "assistant") and h.get("content"):
            msgs.append({"role": h["role"], "content": h["content"]})
    msgs.append({"role": "user", "content": user_message})

    client = OpenAI(api_key=GPT_API_KEY)
    tools_used = []
    for _ in range(MAX_TOOL_ROUNDS):
        resp = client.chat.completions.create(model=MODEL, messages=msgs, tools=TOOLS, tool_choice="auto")
        m = resp.choices[0].message
        if m.tool_calls:
            msgs.append({"role": "assistant", "content": m.content or "",
                         "tool_calls": [{"id": tc.id, "type": "function",
                                         "function": {"name": tc.function.name, "arguments": tc.function.arguments}}
                                        for tc in m.tool_calls]})
            for tc in m.tool_calls:
                try:
                    args = json.loads(tc.function.arguments or "{}")
                except json.JSONDecodeError:
                    args = {}
                result = run_tool(tc.function.name, args)
                tools_used.append(tc.function.name)
                msgs.append({"role": "tool", "tool_call_id": tc.id,
                             "content": json.dumps(result, ensure_ascii=False)})
            continue
        return {"reply": m.content or "", "tool_calls": tools_used}
    return {"reply": "죄송합니다. 데이터 조회가 반복되어 처리를 완료하지 못했습니다. 질문을 더 구체화해 주세요.",
            "tool_calls": tools_used}


class handler(BaseHTTPRequestHandler):
    def _send(self, code, obj):
        data = json.dumps(obj, ensure_ascii=False).encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def do_POST(self):
        try:
            length = int(self.headers.get("Content-Length", 0))
            payload = json.loads(self.rfile.read(length).decode("utf-8") or "{}")
            user_message = (payload.get("message") or "").strip()
            history = payload.get("history") or []
        except (ValueError, AttributeError):
            self._send(400, {"error": "잘못된 요청"})
            return
        if not user_message:
            self._send(400, {"error": "메시지가 비어 있습니다."})
            return
        try:
            self._send(200, generate_reply(user_message, history))
        except Exception as e:  # noqa: BLE001
            self._send(500, {"reply": f"서버 오류가 발생했습니다: {type(e).__name__}", "tool_calls": []})
