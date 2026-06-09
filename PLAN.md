# PLAN — KDHC 공공데이터 AI 도우미 구현 계획

> 기반 문서: [PRD.md](PRD.md), [DESIGN.md](DESIGN.md)
> 작성일: 2026-06-09
> 상태: ✅ Phase 0~5 구현 완료 → 데이터 소스 전환(금융위 주식시세) 완료

## 🔄 데이터 소스 전환 (2026-06-09)

KDHC 상류 API가 상시 무응답(다운)으로 확인되어, 동일 아키텍처에 데이터 소스만
**금융위원회 주식시세정보**(`apis.data.go.kr/1160100/.../getStockPriceInfo`)로 교체. 라이브 검증 통과.
- tool: `get_stock_price` (날짜 계산은 서버가 담당 — 모델 cutoff 날짜 오류 회피용 `recentDays` 도입).
- 프론트: 주식 브랜딩·예시·자동 시계열(종가) 라인차트. 가드레일: 시세 전용 + 투자자문 금지.
- 상세: [PRD.md](PRD.md), [api_notes.md](api_notes.md). (아래 KDHC 기록은 이력으로 보존)

---

## ✅ 구현 결과 요약

| Phase | 결과 |
|---|---|
| 0. API 디스커버리 | 완료 — 실엔드포인트·파라미터(YYYYMM)·XML 구조 확정. [api_notes.md](api_notes.md) |
| 1. 모델 선정 | 완료 — **gpt-4o-mini** (function calling 정확·한국어 양호·1.4s; gpt-4o는 프로젝트 권한 없음) |
| 2. 5개 tool | 완료 — `server.py`에 5개 tool + 일반 XML 파서 |
| 3. 백엔드 | 완료 — `http.server` `/chat`·`/reset`·정적 서빙·메모리·가드레일 3종 |
| 4. 프론트 | 완료 — `index.html` 동적 채팅 + 마크다운 표 + 자동 차트 |
| 5. 통합 테스트 | 완료 — 표/차트 렌더, 맥락 유지, 범위 거절, 라이브 오류 보고 모두 확인 |

**주요 발견/이탈**:
- KDHC API 파라미터는 `startDate`/`endDate` = **YYYYMM 6자리**, 응답은 **XML 고정**(가이드북 확인).
- **상류 KDHC 백엔드가 현재 무응답**(전 엔드포인트 500 "Unexpected errors"; 직접 호출은 연결 종료). 엔드포인트·키·파라미터는 정상. → 가드레일대로 정직히 오류 안내.
- 상류 다운 중 데모용 **샘플 폴백**(`USE_SAMPLE_DATA=1` 또는 `.use_sample` 파일, 기본 OFF). 데이터는 공식 가이드북 예시이며 "샘플(미응답 시)"로 명시.

**실행법**: `python3 server.py` → http://127.0.0.1:8000  (데모: `USE_SAMPLE_DATA=1 python3 server.py`)

---

## 현재 상태 (Gap Analysis)

| 항목 | 상태 |
|---|---|
| `code.html` | ✅ 정적 목업 완성 (glassmorphism, 하드코딩 대화·표·차트, CDN: Tailwind/Chart.js/폰트) |
| 동적 렌더링 JS | ❌ 없음 — 입력창 auto-resize만 동작, 전송→응답 로직 없음 |
| `server.py` | ❌ 없음 |
| `index.html` (동작본) | ❌ 없음 (목업을 동적화 필요) |
| `memory.json` | ❌ 런타임 생성 예정 |
| `requirements.txt` | ❌ 없음 |
| `.env` | ✅ `GPT_API_KEY`, `KDHC_API_KEY` 채워짐 |
| API 파라미터/응답 구조 | ⚠️ 미확인 — 샘플 호출로 확정 필요 |
| OpenAI 모델 | ⚠️ 미확정 — 테스트 후 선정 |

## 확정된 설계 결정

- **D1. 표/차트 렌더링**: AI는 한국어 + **마크다운 표**로만 답한다. 프론트가 표를 파싱해 행 수가 임계값(기본 3행 이상 + 숫자 컬럼 존재) 이상이면 **Chart.js 차트를 자동 생성**한다. → 모델 부담 최소, 차트 로직 결정적.
- **D2. 프론트 파일 전략**: `code.html`을 베이스로 `index.html`을 만든다. `code.html`은 디자인 레퍼런스로 보존.
- **D3. `/chat` 응답 포맷**: 백엔드는 `{ "reply": "<마크다운>", "tool_calls": ["get_heat_sell", ...] }` JSON 반환. 표/차트 판단은 프론트가 담당.

---

## Phase 0 — API 디스커버리 ⭐ 선행 필수

> 가장 큰 리스크. 5개 API의 실제 구조가 풀리지 않으면 이후 단계가 전부 추측이 된다. 1번으로 검증한다.

- [ ] `.env` 로더 작성 (표준 라이브러리만; `os` + 수동 파싱 또는 간단 유틸)
- [ ] 5개 엔드포인트(`https://apis.data.go.kr/B550373/` 하위)를 `urllib`로 샘플 호출
  - [ ] `kdhcHeatSell` (난방열 판매)
  - [ ] `kdhcPowerSell` (전력 판매)
  - [ ] `kdhcEnergy` (에너지)
  - [ ] `kdhcHeatProd` (열 생산)
  - [ ] `kdhcFuel` (연료)
- [ ] 인증키 **Encoding/Decoding** 형태 확정 (data.go.kr 키 2종 중 동작하는 것 선택)
- [ ] 각 API의 **요청 파라미터** 정리 (연도/월/지역/페이지/numOfRows 등)
- [ ] 각 API의 **응답 포맷**(JSON/XML) 및 **필드명** 정리
- [ ] 산출물 `api_notes.md` 작성 (엔드포인트별 파라미터·필드 표)

**완료 기준**: 5개 API 모두 샘플 호출 200 + 실데이터 확인, 필드 구조 문서화.

## Phase 1 — OpenAI 모델 선정

- [ ] `GPT_API_KEY`로 후보 모델 비교 (예: `gpt-4o`, `gpt-4o-mini`)
- [ ] 동일 질문 + 동일 tools로 호출해 비교
  - [ ] function calling 정확도 (올바른 tool·파라미터 선택)
  - [ ] 한국어 응답 품질
  - [ ] 응답 속도
- [ ] 모델 1개 확정 후 `server.py` 상수로 고정

**완료 기준**: 선정 모델 + 선정 사유 1~2줄 기록.

## Phase 2 — 5개 Tool 구현

> Phase 0 결과에 맞춰 작성. API당 1개씩, 총 5개.

- [ ] `get_heat_sell` / `get_power_sell` / `get_energy` / `get_heat_prod` / `get_fuel` 호출 함수 (`urllib`)
- [ ] 각 함수의 OpenAI **tool 스키마**(JSON Schema) 정의 — 파라미터는 Phase 0 분석대로
- [ ] 응답 정규화: KDHC API 결과 → AI에 넘길 간결한 구조로 변환
- [ ] 오류/빈 결과 처리: 지어내지 않고 "데이터 없음/API 오류"를 그대로 반환 (가드레일)

**완료 기준**: 각 tool을 단독 호출해 실데이터 반환 확인.

## Phase 3 — 백엔드 `server.py`

> 프레임워크 없이 `http.server` 단일 파일. 외부 의존성은 `openai`만.

- [ ] 정적 파일 서빙 (`/` → `index.html`)
- [ ] `POST /chat`: 메시지 수신 → `memory.json` 이력 로드 → 시스템 프롬프트 결합 → OpenAI(tools) 호출
- [ ] **tool 호출 루프**: tool 필요 시 실행 → 결과 반환 → 재호출, 불필요 시 바로 응답
- [ ] 최종 답변 + 호출된 tool 목록을 `{reply, tool_calls}` JSON으로 반환
- [ ] `memory.json` 읽기/쓰기 (서버 재시작 후 맥락 유지, 단일 스레드)
- [ ] **시스템 프롬프트 가드레일 3종**:
  - [ ] 공사 데이터 전용 — 5개 API 범위 밖 질문은 "제공 범위 아님" 안내
  - [ ] 추측 금지 — 결과 없음/오류 시 솔직히 안내
  - [ ] 응답 언어 한국어 고정

**완료 기준**: `curl`로 `/chat`에 질문 → tool 호출 → 한국어 답변 + 이력 저장 확인.

## Phase 4 — 프론트엔드 동적화 (`code.html` → `index.html`)

- [ ] `code.html` 복제 → `index.html`
- [ ] 하드코딩 메시지/표/차트 제거, **JS 렌더 함수**로 추출
  - [ ] `renderUserBubble(text)`
  - [ ] `renderAiBubble(markdown)` — 마크다운 표 포함 렌더
  - [ ] tool chip을 "Querying: …" **로딩 상태**로 재활용
- [ ] 입력 → `fetch('/chat')` → 응답 버블 렌더 + 스크롤
- [ ] 마크다운 렌더 (경량 파서 또는 marked CDN) — 표 스타일은 DESIGN.md 데이터 테이블 규칙 적용 (zebra, 헤더 틴트)
- [ ] **D1 자동 차트**: 렌더된 표 파싱 → 행 수 임계값 초과 + 숫자 컬럼이면 Chart.js 차트 자동 추가 (데이터 도메인별 named color: heat/power/fuel)
- [ ] 로딩/에러 상태 UI

**완료 기준**: 브라우저에서 질문 → AI 답변 표/차트 렌더, 디자인 시스템 일치.

## Phase 5 — 통합 테스트

- [ ] 샘플 질문 → 올바른 tool 호출 확인
- [ ] 표 + 자동 차트 렌더 확인
- [ ] **후속 질문 맥락 유지** 확인 (메모리)
- [ ] **범위 밖 질문 거절** 확인 (가드레일)
- [ ] 서버 재시작 후 이력 유지 확인
- [ ] `requirements.txt` 작성 (`openai`), `.gitignore`에 `.env`·`memory.json` 추가

**완료 기준**: PRD 9절 처리 흐름 전 구간 E2E 통과.

---

## 최종 파일 구조 (PRD 10절 기준)

```
session13/
├─ .env                # (커밋 제외)
├─ PRD.md / DESIGN.md / PLAN.md
├─ code.html           # 디자인 레퍼런스 (보존)
├─ index.html          # 동작 채팅 UI
├─ server.py           # http.server + /chat + 5 tools
├─ api_notes.md        # Phase 0 산출물
├─ memory.json         # 런타임 생성
└─ requirements.txt
```

## 리스크 & 메모

- **최대 리스크 = Phase 0**. data.go.kr 키 Encoding/Decoding, 응답 XML/JSON 여부가 불확실 → 가장 먼저 실호출로 확정.
- 외부 의존성 최소화: KDHC 호출은 표준 `urllib`, OpenAI만 패키지 사용.
- 범위 밖(Out of Scope): 다중 사용자·로그인, 외부 배포, 공사 데이터 외 일반지식, DB 파이프라인.
