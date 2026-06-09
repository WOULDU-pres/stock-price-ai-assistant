# api_notes.md — API 디스커버리

> 갱신: 2026-06-09 · 데이터 소스 전환(KDHC → 금융위원회)

## 현재 사용 API — 금융위원회 주식시세정보 (provider 1160100)

- **엔드포인트**: `https://apis.data.go.kr/1160100/service/GetStockSecuritiesInfoService/getStockPriceInfo`
- **메서드**: GET · **응답**: JSON(`resultType=json`)
- **인증**: data.go.kr 일반 인증키 (`.env`의 `KDHC_API_KEY`)
- **라이브 상태(2026-06-09)**: ✅ 정상(200, `resultCode:00`). 실데이터 확인 완료.

### 요청 파라미터

| 파라미터 | 설명 |
|---|---|
| `serviceKey` | 인증키 |
| `resultType` | `json` |
| `numOfRows`, `pageNo` | 페이지네이션 |
| `likeItmsNm` | 종목명 부분일치 (예: 삼성전자) |
| `basDt` | 특정 기준일 YYYYMMDD |
| `beginBasDt` / `endBasDt` | 기간 YYYYMMDD |

> ⚠️ **정렬 주의**: 날짜 파라미터 없이 호출하면 기본 정렬이 날짜순이 아니라 과거 데이터가 섞여 나온다.
> 서버(`stock_call`)가 ‘최신/최근’ 요청에 대해 자동으로 최근 14일(또는 `recentDays`) 범위를 적용한다.

### 응답 구조 (실측, 삼성전자 예)

```json
{"response":{"header":{"resultCode":"00","resultMsg":"NORMAL SERVICE."},
 "body":{"numOfRows":..,"pageNo":1,"totalCount":3154,
   "items":{"item":[ { ...아래 필드... } ]}}}}
```

| 필드 | 한글 | 예시 |
|---|---|---|
| basDt | 기준일자 | 20260608 |
| srtnCd | 단축코드 | 005930 |
| isinCd | ISIN | KR7005930003 |
| itmsNm | 종목명 | 삼성전자 |
| mrktCtg | 시장구분 | KOSPI |
| clpr | 종가 | 295500 |
| vs | 대비 | -33500 |
| fltRt | 등락률(%) | -10.18 |
| mkp / hipr / lopr | 시가/고가/저가 | 293000 / 315500 / 292500 |
| trqu | 거래량 | 38929682 |
| trPrc | 거래대금 | 11802483835807 |
| lstgStCnt | 상장주식수 | 5846278608 |
| mrktTotAmt | 시가총액 | 1727575328664000 |

- `totalCount=0`이면 `items`가 빈 문자열 → 0건으로 처리(파서가 일반화).

## 미연동 — GetDiscInfoService_V2

- 사용자 제시 엔드포인트 `https://apis.data.go.kr/1160100/service/GetDiscInfoService_V2`.
- 검증: 서비스 root·여러 operation 모두 **404 "API not found"** (존재하지 않는 서비스 control과 동일).
- 결론: 현재 명칭으로는 게이트웨이에 매핑되지 않음(오타/명칭 상이 가능). **정확한 서비스명·operation 확인 시 tool 추가 가능.**

## 진단 기록 (참고)

- 403/404 구분으로 키 승인·경로 유효성 판별:
  - `getStockPriceInfo` 키 미승인 시 **403 Forbidden**(경로 유효) → 활용신청 후 **200**.
  - 잘못된 operation/service → **404 "API not found"**.
- (이전) KDHC `apis.data.go.kr/B550373/*` 는 백엔드 무응답으로 전 엔드포인트 500 "Unexpected errors" → 사용 중단.
