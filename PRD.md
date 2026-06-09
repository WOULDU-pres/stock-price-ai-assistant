# PRD — 금융위원회 주식 시세 AI 도우미

> 작성일: 2026-06-09 (KDHC 에너지 → 금융위 주식시세로 데이터 소스 전환)
> 상태: 구현 완료 · 라이브 검증 통과

## 0. 변경 이력

- 초안: 한국지역난방공사(KDHC) 공공데이터 5종 기반.
- **전환(2026-06-09)**: KDHC API 백엔드가 상시 무응답(500)으로 확인되어, 데이터 소스를
  **금융위원회 주식시세정보**(data.go.kr, provider `1160100`)로 변경. 대화/메모리/툴 구조는 그대로 유지.

## 1. 개요 / 목적

금융위원회가 공공데이터포털(data.go.kr)에 공개한 **KRX 상장 종목 일별 시세** 데이터를,
사용자가 자연어로 질문하면 AI가 **필요한 API를 직접 조회해 답해 주는** 대화형 도우미.

- AI가 대화를 **기억**해 맥락을 이어 간다.
- AI가 **함수(tool) 호출**로 시세 API를 직접 불러와 실데이터 기반으로 답한다.
- 답변 범위는 **주식 시세 데이터 전용**으로 제한한다. (투자 자문·예측은 제공하지 않음)

## 2. 대상 사용자 / 범위

- **단일 사용자** (나 / 한 세션) 기준. 다중 사용자 로그인·인증은 범위 밖.
- 메모리는 단일 사용자의 **대화 맥락**만 유지.

## 3. 데이터 소스 (금융위원회 주식시세정보)

- 베이스: `https://apis.data.go.kr/1160100/service/`
- 사용 엔드포인트: **`GetStockSecuritiesInfoService/getStockPriceInfo`** (응답 JSON)
- 공통 인증키: data.go.kr 일반 인증키 (`.env`의 `KDHC_API_KEY` 변수를 그대로 재사용)

> **참고(미사용)**: 사용자가 함께 제시한 `GetDiscInfoService_V2` 는 게이트웨이에서 404
> (존재하지 않는 서비스명)로 확인되어 현재 미연동. 정확한 서비스명/operation 확인 시 tool 추가 가능.

### 요청 파라미터 (getStockPriceInfo)

| 파라미터 | 설명 |
|---|---|
| `serviceKey` | 인증키 |
| `resultType` | `json` |
| `numOfRows` / `pageNo` | 페이지네이션 |
| `likeItmsNm` | 종목명 부분일치 (예: 삼성전자) |
| `basDt` | 특정 기준일 (YYYYMMDD) |
| `beginBasDt` / `endBasDt` | 기간 조회 (YYYYMMDD) |

### 응답 필드 (item)

`basDt`(기준일자) · `srtnCd`(단축코드) · `isinCd`(ISIN) · `itmsNm`(종목명) · `mrktCtg`(시장구분) ·
`clpr`(종가) · `vs`(대비) · `fltRt`(등락률%) · `mkp`(시가) · `hipr`(고가) · `lopr`(저가) ·
`trqu`(거래량) · `trPrc`(거래대금) · `lstgStCnt`(상장주식수) · `mrktTotAmt`(시가총액)

## 4. AI / 모델

- 제공자: **OpenAI** (`GPT_API_KEY`).
- 모델: **`gpt-4o-mini`** — function calling 정확·한국어 양호·빠름. (이 프로젝트는 `gpt-4o` 권한 없음/403)
- 방식: **function calling (tools)**.

## 5. Tool 설계

- **`get_stock_price`** 1개 (getStockPriceInfo 매핑).
- 파라미터: `itmsNm`(필수), `basDt`, `beginBasDt`, `endBasDt`, `recentDays`, `numOfRows`.
- **날짜 처리는 서버가 담당**(모델이 현재 날짜를 잘못 알 수 있으므로):
  - 날짜 미지정/‘최근’ → 서버가 최신 14일 범위 자동 적용.
  - ‘최근 N주/일’ 상대 기간 → 모델은 `recentDays`만 전달, 서버가 오늘 기준 범위 계산.
  - 절대 날짜/기간 → 모델이 YYYYMMDD로 변환해 전달.
- API 기본 정렬이 날짜순이 아니므로 위 범위 한정이 **‘최신 시세’ 정확도의 핵심**.

## 6. 메모리 (기억)

- **로컬 파일(JSON, `memory.json`)** 에 user/assistant 최종 텍스트만 저장 → 서버 재시작 후 맥락 유지.
- 단일 사용자 단일 스레드. `/reset` 으로 초기화.

## 7. 아키텍처

### 백엔드 (`server.py`)
- 프레임워크 없이 Python 표준 `http.server`.
- `/` 정적 서빙, `POST /chat`(OpenAI tools 루프 → 시세 API 조회 → 답변), `POST /reset`.
- 외부 의존성: `openai` 만. 시세 API 호출은 표준 `urllib`(JSON 파싱).

### 프론트엔드 (`index.html`)
- 단일 HTML 채팅 UI (glassmorphism, `code.html` 디자인 계승).
- 수치 데이터는 **마크다운 표**, 표 3행↑·숫자 컬럼이면 **Chart.js 차트 자동 생성**:
  종가/주가 컬럼 우선, 기준일자(YYYYMMDD)면 **시계열 line**, 아니면 bar.

### 키 관리
- `.env` 에 `GPT_API_KEY`, `KDHC_API_KEY`(data.go.kr 공통키). `.gitignore`로 제외.

## 8. 답변 정책 (가드레일)

- **주식 시세 전용**: 시세 API 범위 밖 질문(일반 상식, 환율, 코인, 뉴스, 재무제표 등)은 “제공 범위 아님” 안내.
- **투자 자문 금지**: 매수/매도 추천·미래 가격 예측은 하지 않고 **사실 데이터만** 제시.
- **추측 금지**: 결과 없음/오류면 솔직히 안내(종목명·날짜 확인 제안). tool 데이터(특히 basDt)는 변형 없이 그대로 표기.
- **응답 언어**: 한국어 고정.

## 9. 처리 흐름

```
사용자 입력(HTML) → /chat → 이력 로드 + 시스템 프롬프트
  → OpenAI(tools=get_stock_price)
       ├─ tool 호출: 시세 API 실조회(서버가 날짜 범위 계산) → 결과 반환 → 재호출
       └─ tool 불필요: 바로 응답(범위 밖/잡담)
  → 최종 답변(+표) → 이력 저장 → HTML 렌더(표/자동 차트)
```

## 10. 파일 구조

```
session13/
├─ .env                # GPT_API_KEY, KDHC_API_KEY(data.go.kr 공통키)
├─ PRD.md / DESIGN.md / PLAN.md / api_notes.md
├─ server.py           # http.server + /chat + get_stock_price tool
├─ index.html          # 채팅 UI + Chart.js
├─ code.html           # 디자인 레퍼런스(보존)
├─ memory.json         # 대화 이력(런타임)
└─ requirements.txt
```

## 11. 구현/검증 결과

1. ✅ data.go.kr 1160100 실호출로 파라미터·응답 구조 확정 ([api_notes.md](api_notes.md)).
2. ✅ 모델 `gpt-4o-mini` 확정.
3. ✅ `get_stock_price` tool + 서버 주도 날짜 계산.
4. ✅ `http.server` 백엔드(`/chat`·`/reset`·메모리·가드레일).
5. ✅ `index.html` 표 + 자동 시계열 차트.
6. ✅ 통합: 최근 시세·기간 추이(2026 데이터·라인차트)·범위 거절·맥락 유지·오류 보고 확인.

## 12. 범위 밖 (Out of Scope)

- 다중 사용자 / 로그인 / 권한, 외부 배포·호스팅.
- 투자 자문·예측, 시세 외 일반 지식, DB 적재 파이프라인.
- `GetDiscInfoService_V2`(정확한 명칭 확인 전까지 미연동).
