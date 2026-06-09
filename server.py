#!/usr/bin/env python3
"""금융위원회 주식시세 AI 도우미 — http.server 백엔드.

역할:
  - 정적 파일 서빙 (index.html 등)
  - POST /chat : 사용자 메시지 → OpenAI(tools) → 필요 시 주식시세 API 호출 → 최종 답변
  - POST /reset: 대화 이력 초기화
  - 대화 이력 JSON 영속화 (memory.json)

데이터 소스: 금융위원회_주식시세정보 (data.go.kr, provider 1160100)
  GET https://apis.data.go.kr/1160100/service/GetStockSecuritiesInfoService/getStockPriceInfo
외부 의존성은 openai 패키지뿐. API 호출은 표준 urllib (응답은 JSON).
"""

import datetime
import json
import os
import ssl
import urllib.parse
import urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

from openai import OpenAI

# ──────────────────────────────────────────────────────────────────────────
# 설정
# ──────────────────────────────────────────────────────────────────────────
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
MEMORY_FILE = os.path.join(BASE_DIR, "memory.json")

MODEL = "gpt-4o-mini"  # function calling 정확·한국어 양호·빠름 (gpt-4o는 프로젝트 권한 없음)
STOCK_URL = ("https://apis.data.go.kr/1160100/service/"
             "GetStockSecuritiesInfoService/getStockPriceInfo")
MAX_TOOL_ROUNDS = 5

# 라이브 API 미응답 시 데모용 샘플 폴백 (기본 OFF).
USE_SAMPLE_DATA = (os.environ.get("USE_SAMPLE_DATA", "0") == "1"
                   or os.path.exists(os.path.join(BASE_DIR, ".use_sample")))


def load_env(path=os.path.join(BASE_DIR, ".env")):
    env = {}
    if os.path.exists(path):
        for line in open(path, encoding="utf-8"):
            line = line.strip()
            if line and not line.startswith("#") and "=" in line:
                k, v = line.split("=", 1)
                env[k.strip()] = v.strip()
    return env


ENV = load_env()
GPT_API_KEY = ENV.get("GPT_API_KEY") or os.environ.get("GPT_API_KEY", "")
# 인증키: 과거 KDHC용 변수명을 그대로 재사용 (data.go.kr 공통 인증키)
DATA_API_KEY = (ENV.get("DATA_API_KEY") or ENV.get("KDHC_API_KEY")
                or os.environ.get("DATA_API_KEY", ""))
client = OpenAI(api_key=GPT_API_KEY)

_SSL = ssl.create_default_context()
_SSL.check_hostname = False
_SSL.verify_mode = ssl.CERT_NONE

# 응답 필드 한글 사전 (시스템 프롬프트/문서에서 공유)
FIELD_LABELS = {
    "basDt": "기준일자", "srtnCd": "단축코드", "isinCd": "ISIN코드", "itmsNm": "종목명",
    "mrktCtg": "시장구분", "clpr": "종가", "vs": "대비", "fltRt": "등락률(%)",
    "mkp": "시가", "hipr": "고가", "lopr": "저가", "trqu": "거래량",
    "trPrc": "거래대금", "lstgStCnt": "상장주식수", "mrktTotAmt": "시가총액",
}

# 샘플 폴백(USE_SAMPLE_DATA=1 전용, 출처 명시) — 실제 응답 구조 예시
SAMPLE_ITEMS = [
    {"basDt": "20260604", "itmsNm": "삼성전자", "mrktCtg": "KOSPI", "clpr": "315000",
     "vs": "2000", "fltRt": "0.64", "trqu": "12450000", "mrktTotAmt": "1841000000000000"},
    {"basDt": "20260605", "itmsNm": "삼성전자", "mrktCtg": "KOSPI", "clpr": "329000",
     "vs": "14000", "fltRt": "4.44", "trqu": "20110000", "mrktTotAmt": "1923000000000000"},
    {"basDt": "20260608", "itmsNm": "삼성전자", "mrktCtg": "KOSPI", "clpr": "295500",
     "vs": "-33500", "fltRt": "-10.18", "trqu": "38929682", "mrktTotAmt": "1727575328664000"},
]


# ──────────────────────────────────────────────────────────────────────────
# 주식시세 API 호출 (JSON)
# ──────────────────────────────────────────────────────────────────────────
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
    """주식시세 엔드포인트 실호출. 성공/오류를 dict로 반환 (날조 없음).

    날짜 계산은 전적으로 서버가 담당한다(모델은 현재 날짜를 잘못 알 수 있음).
    - 절대 날짜(basDt/begin/end)가 오면 그대로 사용.
    - 아니면 recentDays(상대 기간) 또는 기본 14일 범위를 오늘 기준으로 산출.
    """
    if not (basDt or beginBasDt or endBasDt):
        win = int(recentDays) if recentDays else 14
        _today = datetime.date.today()
        endBasDt = _today.strftime("%Y%m%d")
        beginBasDt = (_today - datetime.timedelta(days=win)).strftime("%Y%m%d")
        if recentDays:  # 거래일 수 < 달력일 수 → 넉넉히
            numOfRows = max(int(numOfRows), win + 2)
    params = {
        "serviceKey": DATA_API_KEY,
        "resultType": "json",
        "numOfRows": str(numOfRows),
        "pageNo": str(pageNo),
    }
    if itmsNm:
        params["likeItmsNm"] = itmsNm   # 부분일치 허용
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
        if not raw.lstrip().startswith("{"):  # 게이트웨이 XML 오류 등
            return _maybe_sample(f"비정상 응답: {raw.strip()[:120]}")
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
        return _maybe_sample(f"상류 API 호출 실패: {type(e).__name__} {str(e)[:120]}")


def _maybe_sample(error_msg):
    if USE_SAMPLE_DATA:
        return {"ok": True, "sample": True,
                "note": "실시간 API 미응답 → 샘플 데이터(출처 명시)",
                "count": len(SAMPLE_ITEMS), "field_labels": FIELD_LABELS,
                "items": SAMPLE_ITEMS}
    return {"ok": False, "error": error_msg}


def run_tool(tool_name, args):
    if tool_name != "get_stock_price":
        return {"ok": False, "error": f"알 수 없는 tool: {tool_name}"}
    return stock_call(
        itmsNm=args.get("itmsNm"),
        basDt=args.get("basDt"),
        beginBasDt=args.get("beginBasDt"),
        endBasDt=args.get("endBasDt"),
        recentDays=args.get("recentDays"),
        numOfRows=args.get("numOfRows", 10),
        pageNo=args.get("pageNo", 1),
    )


# ──────────────────────────────────────────────────────────────────────────
# OpenAI tool 스키마 + 시스템 프롬프트
# ──────────────────────────────────────────────────────────────────────────
TOOLS = [{
    "type": "function",
    "function": {
        "name": "get_stock_price",
        "description": (
            "금융위원회 주식시세정보 — KRX 상장 종목의 일별 시세(종가/등락률/거래량/시가총액 등)를 조회한다. "
            "하루 조회는 basDt, 기간/추이 조회는 beginBasDt+endBasDt 를 사용한다. 날짜는 YYYYMMDD 8자리."),
        "parameters": {
            "type": "object",
            "properties": {
                "itmsNm": {"type": "string", "description": "종목명 (예: 삼성전자, 카카오). 부분일치 허용."},
                "basDt": {"type": "string", "description": "특정 기준일 YYYYMMDD. 사용자가 '명시한 절대 날짜'일 때만 사용."},
                "beginBasDt": {"type": "string", "description": "기간 시작일 YYYYMMDD. 사용자가 '명시한 절대 기간'일 때만 사용."},
                "endBasDt": {"type": "string", "description": "기간 종료일 YYYYMMDD. 사용자가 '명시한 절대 기간'일 때만 사용."},
                "recentDays": {"type": "integer", "description": "'최근 N일/주/개월 추이' 같은 상대 기간일 때 사용 (7=1주, 14=2주, 30=1개월). 이 값을 쓰면 날짜 파라미터는 비워둔다 — 서버가 오늘 기준으로 범위를 계산한다."},
                "numOfRows": {"type": "integer", "description": "가져올 행 수 (기본 10, 기간 조회 시 30~100 권장)"},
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
1. 범위 전용(범위 거절): 주식 시세(금융위 주식시세정보 API) 범위 밖 질문(일반 상식, 날씨, 환율, 코인,
   기업 뉴스/재무제표 등)은 tool을 호출하지 말고 정확히 이렇게 안내하세요:
   "죄송합니다. 금융위원회 주식 시세 데이터(상장 종목의 일별 가격·거래량·시가총액)만 답변할 수 있습니다."
   또한 매수/매도 추천, 투자 자문, 미래 가격 예측은 하지 말고 '사실 데이터'만 제시하세요.
2. 추측 금지(오류/무결과 보고): 질문이 범위 안이라 tool을 호출했는데 결과가 ok=false(오류)이거나 0건이면,
   데이터를 지어내지 말고 — 범위 거절 문구도 쓰지 말고 — 사실대로 안내하세요. 종목명 철자나 날짜(주말/공휴일 휴장)를
   확인하도록 제안하세요. tool이 sample=true를 반환하면 "※ 실시간 API 미응답으로 샘플 데이터를 표시합니다."를 명시하세요.
3. 한국어로만 답합니다.

[데이터 필드(영문→한글)]
basDt=기준일자, itmsNm=종목명, srtnCd=단축코드, mrktCtg=시장구분, clpr=종가, vs=대비, fltRt=등락률(%),
mkp=시가, hipr=고가, lopr=저가, trqu=거래량, trPrc=거래대금, lstgStCnt=상장주식수, mrktTotAmt=시가총액.

[형식]
- 【절대 규칙】 tool이 돌려준 items의 값(특히 basDt 기준일자)은 한 글자도 바꾸지 말고 그대로 표에 옮기세요.
  연도를 당신 기억으로 고쳐 쓰지 마세요(예: tool이 20260608을 주면 2026-06-08로 표기, 2023으로 바꾸지 말 것).
- 수치 데이터는 반드시 마크다운 표로 제시하고, 컬럼 머리글은 위 한글명을 쓰세요.
- 숫자는 천단위 콤마. 시가총액·거래대금처럼 큰 값은 '조/억 원' 단위로 환산해 가독성 있게 보여주세요(원자료 값도 함께 가능).
- 사용자가 '추이/기간/변화'를 물으면 beginBasDt+endBasDt로 조회하고 표를 날짜 오름차순으로 정리하세요(차트가 자동 생성됩니다).
- 【매우 중요 — 날짜 처리】 당신은 현재 날짜를 잘못 알 수 있으므로, '상대적' 날짜를 직접 계산해 넣지 마세요.
  · '최근/현재/오늘/요즘' 단일 시세 → 모든 날짜 파라미터를 비워서 호출(서버가 최신 거래일 적용).
  · '최근 N주/N일/N개월 추이' 같은 상대 기간 → recentDays 만 채우고(7=1주,14=2주,30=1개월) 날짜는 비워둠.
  · 사용자가 '명시한 절대 날짜/기간'(예: 2025년 3월, 2024-01-02)일 때만 basDt 또는 beginBasDt+endBasDt 를 YYYYMMDD로 넣으세요.
  답변 도입부에서 임의의 연도를 단정하지 말고, 표의 기준일자를 근거로 말하세요.
- 데이터 출처가 금융위원회 공공데이터임을 자연스럽게 드러냅니다."""


# ──────────────────────────────────────────────────────────────────────────
# 메모리 (대화 이력)
# ──────────────────────────────────────────────────────────────────────────
def load_history():
    if os.path.exists(MEMORY_FILE):
        try:
            return json.load(open(MEMORY_FILE, encoding="utf-8"))
        except Exception:  # noqa: BLE001
            return []
    return []


def save_history(history):
    json.dump(history, open(MEMORY_FILE, "w", encoding="utf-8"),
              ensure_ascii=False, indent=2)


# ──────────────────────────────────────────────────────────────────────────
# 채팅 처리 (tool 호출 루프)
# ──────────────────────────────────────────────────────────────────────────
def chat(user_message):
    history = load_history()
    messages = [{"role": "system", "content": system_prompt()}] + history + [
        {"role": "user", "content": user_message}
    ]
    tools_used = []

    for _ in range(MAX_TOOL_ROUNDS):
        resp = client.chat.completions.create(
            model=MODEL, messages=messages, tools=TOOLS, tool_choice="auto",
        )
        m = resp.choices[0].message
        if m.tool_calls:
            messages.append({
                "role": "assistant",
                "content": m.content or "",
                "tool_calls": [{
                    "id": tc.id, "type": "function",
                    "function": {"name": tc.function.name, "arguments": tc.function.arguments},
                } for tc in m.tool_calls],
            })
            for tc in m.tool_calls:
                try:
                    args = json.loads(tc.function.arguments or "{}")
                except json.JSONDecodeError:
                    args = {}
                result = run_tool(tc.function.name, args)
                tools_used.append(tc.function.name)
                messages.append({
                    "role": "tool", "tool_call_id": tc.id,
                    "content": json.dumps(result, ensure_ascii=False),
                })
            continue
        reply = m.content or ""
        history.append({"role": "user", "content": user_message})
        history.append({"role": "assistant", "content": reply})
        save_history(history)
        return {"reply": reply, "tool_calls": tools_used}

    reply = "죄송합니다. 데이터 조회가 반복되어 처리를 완료하지 못했습니다. 질문을 좀 더 구체화해 주세요."
    history.append({"role": "user", "content": user_message})
    history.append({"role": "assistant", "content": reply})
    save_history(history)
    return {"reply": reply, "tool_calls": tools_used}


# ──────────────────────────────────────────────────────────────────────────
# HTTP 서버
# ──────────────────────────────────────────────────────────────────────────
SAFE_EXT = {".html": "text/html", ".css": "text/css", ".js": "application/javascript",
            ".png": "image/png", ".svg": "image/svg+xml", ".ico": "image/x-icon"}


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *a):  # 조용히
        pass

    def _send(self, code, body, ctype="application/json"):
        if isinstance(body, (dict, list)):
            body = json.dumps(body, ensure_ascii=False)
        data = body.encode("utf-8") if isinstance(body, str) else body
        self.send_response(code)
        self.send_header("Content-Type", ctype + ("; charset=utf-8" if "image" not in ctype else ""))
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def do_GET(self):
        path = urllib.parse.urlparse(self.path).path
        if path == "/":
            path = "/index.html"
        fname = os.path.normpath(os.path.join(BASE_DIR, path.lstrip("/")))
        ext = os.path.splitext(fname)[1]
        if (fname.startswith(BASE_DIR) and os.path.isfile(fname) and ext in SAFE_EXT):
            with open(fname, "rb") as f:
                self._send(200, f.read(), SAFE_EXT[ext])
        else:
            self._send(404, {"error": "not found"})

    def do_POST(self):
        path = urllib.parse.urlparse(self.path).path
        if path == "/reset":
            try:
                if os.path.exists(MEMORY_FILE):
                    os.remove(MEMORY_FILE)
            except OSError:
                pass
            self._send(200, {"ok": True})
            return
        if path not in ("/chat", "/api/chat"):
            self._send(404, {"error": "not found"})
            return
        length = int(self.headers.get("Content-Length", 0))
        raw = self.rfile.read(length).decode("utf-8") if length else "{}"
        try:
            payload = json.loads(raw)
            user_message = (payload.get("message") or "").strip()
            history = payload.get("history")
        except (json.JSONDecodeError, AttributeError):
            self._send(400, {"error": "잘못된 요청"})
            return
        if not user_message:
            self._send(400, {"error": "메시지가 비어 있습니다."})
            return
        try:
            if path == "/api/chat":
                # Vercel과 동일 경로 — 무상태(클라이언트 history 사용)
                from api.chat import generate_reply
                self._send(200, generate_reply(user_message, history or []))
            else:
                self._send(200, chat(user_message))  # 레거시: 파일 메모리
        except Exception as e:  # noqa: BLE001
            self._send(500, {"reply": f"서버 오류가 발생했습니다: {type(e).__name__}", "tool_calls": []})


def main():
    port = int(os.environ.get("PORT", "8000"))
    server = ThreadingHTTPServer(("127.0.0.1", port), Handler)
    print(f"주식시세 AI 도우미 → http://127.0.0.1:{port}  (모델: {MODEL}, 샘플폴백: {USE_SAMPLE_DATA})")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\n종료")


if __name__ == "__main__":
    main()
