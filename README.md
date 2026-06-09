# 주식 시세 AI 도우미

금융위원회 공공데이터(주식시세정보, data.go.kr)를 기반으로, 자연어 질문에 대해
AI가 **function calling**으로 시세 API를 직접 조회해 답하는 대화형 도우미.

🔗 **Live**: https://stock-price-ai-assistant.vercel.app

- KRX 상장 종목의 일별 **종가·등락률·거래량·시가총액** 조회
- 수치는 **마크다운 표**, 기간/추이는 **자동 시계열 차트(Chart.js)**
- 가드레일: 시세 데이터 전용 · 투자 자문/예측 금지 · 추측 금지 · 한국어

## 구조

| 파일 | 역할 |
|---|---|
| `index.html` | 채팅 UI (정적, Tailwind + Chart.js) |
| `api/chat.py` | Vercel 서버리스 함수 — OpenAI(tools) + 시세 API |
| `server.py` | 로컬 개발용 `http.server` (`/api/chat` 동일 경로 서빙) |
| `requirements.txt` | `openai` |

대화 이력은 클라이언트가 보관해 매 요청에 전달(서버리스 무상태).

## 환경 변수

| 변수 | 설명 |
|---|---|
| `GPT_API_KEY` | OpenAI API 키 |
| `KDHC_API_KEY` | data.go.kr 공통 인증키 (변수명은 이력상 유지) |

## 로컬 실행

```bash
pip install -r requirements.txt
python3 server.py     # http://127.0.0.1:8000
```

## 배포 (Vercel)

```bash
vercel --prod
# 환경변수: vercel env add GPT_API_KEY / KDHC_API_KEY
```

데이터 출처: 금융위원회 주식시세정보 (공공데이터포털 data.go.kr)
