# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

---

## 프로젝트 개요

SK하이닉스 장비지능화팀 해커톤용 **부동산 AI 경매 배틀** 게임 시스템이다.

- 9팀이 60개 매물(5 Phase × 12개)을 두고 경쟁하는 경매 시뮬레이터
- Flask 기반 심판 서버 + AI 봇(Claude API) 아키텍처
- 시작 자본 50억, 현금은 점수에 미포함 (부동산 가치만 점수)

---

## 디렉토리 구조 및 역할

| 디렉토리 | 역할 |
|----------|------|
| `1_심판서버/` | 행사 당일 스텝 운영용 서버 |
| `2_시뮬레이션테스트/` | Claude API 없이 규칙 기반 봇으로 로컬 테스트 |
| `3_실전봇/` | 행사 당일 각 팀이 사용하는 봇 템플릿 |
| `4_API테스트/` | 9개 Claude 봇 전략 통합 테스트 |

각 디렉토리에는 독립적인 `judge_server.py`, `apt60.json`, `auction_dashboard.html`이 포함되어 있다.

---

## 실행 방법

### 패키지 설치 (최초 1회)
```bash
# 심판 서버만 사용 시
pip install flask flask-cors requests

# Claude API 봇 포함 시
pip install flask flask-cors anthropic requests python-dotenv
```

### 로컬 테스트 (Claude API 불필요)
```bash
cd 2_시뮬레이션테스트
python run_local_test.py
# 대시보드: http://localhost:5001
```

### API 테스트 (Claude 봇 9개)
```bash
cd 4_API테스트
# .env 파일 생성: ANTHROPIC_API_KEY=sk-ant-...
python run_api_test.py
# 대시보드: http://localhost:5001
```

### 심판 서버만 실행 (행사 당일)
```bash
cd 1_심판서버
python judge_server.py
# 대시보드: http://localhost:5001
```

### 팀 봇 실행
```bash
cd 3_실전봇
# .env 파일 생성: ANTHROPIC_API_KEY=sk-ant-...
python team_bot.py --team_id 1 --team_name "1팀" --server http://[서버IP]:5001
```

---

## 아키텍처

### 심판 서버 (`judge_server.py`, Flask port 5001)

게임 상태의 단일 소스. 전역 딕셔너리 `G`에 모든 상태 관리:

```python
G = {
    "phases":       # 매물 리스트 (Phase별 12개씩 셔플)
    "teams":        # 팀별 {cash, props, score, history}
    "current_apt":  # 현재 경매 중인 매물
    "current_bids": # {team_id: bid_price} (매물마다 초기화)
    "status":       # "lobby" | "phase_start" | "bidding" | "item_result" | "phase_end" | "finished"
    "snapshots":    # 상태 변화 시마다 deepcopy 저장 (최대 60개)
}
```

점수 계산:
```
최종점수 = Σ(낙찰가 × phase_coeff × team_coeff) + 누적월세
```
- `phase_coeff()`: 황금열쇠 효과 (매물 속성별 ±2~4%)
- `team_coeff()`: 팀컬러 보너스 (게임 시작 시 랜덤 배정)
- 월세: 낙찰가의 연 5% ÷ 12 (매 매물마다 지급)
- 낙찰 후 리스크 카드 1장 랜덤 적용 (가치 ±0.1~0.2억 또는 ±1%)

매물 분류 플래그 (초기화 시 자동 계산):
- `is_new`: 준공 ≤ 10년, `is_old`: 준공 ≤ 2000년
- `is_large`: ≥ 120㎡, `is_small`: ≤ 59㎡
- `is_gangnam`: 강남/서초/송파, `is_gyeonggi_se`: 성남/수원/용인 등

### 게임 상태 흐름

```
LOBBY
  ↓ POST /init (팀 초기화, 팀컬러 추첨)
PHASE_START
  ↓ GET /get_building (매물 조회)
BIDDING  ←── 각 봇이 POST /put_bid 반복 제출
  ↓ POST /close_bidding (낙찰 처리, 리스크 카드 적용)
ITEM_RESULT
  ↓ GET /get_building (다음 매물) → BIDDING 반복 (12회)
PHASE_END
  ↓ POST /next_phase
PHASE_START (다음 Phase) → 5 Phase 완료 시 FINISHED
```

봇은 `GET /bot/status`를 300~1000ms 간격으로 폴링하여 새 매물을 감지한 후 `/put_bid`로 입찰.

### Claude API 봇 (`4_API테스트/`)

`team_bot_base.py`를 상속하고 `get_prompt()`만 오버라이드:

| 파일 | 전략 |
|------|------|
| `team_bot_01_강남불패.py` | 강남/서초/송파 집중 |
| `team_bot_02_신축러버.py` | 2015년 이후 신축 |
| `team_bot_03_현금부자.py` | 현금 보존 후 후반 공세 |
| `team_bot_04_월세부자.py` | 월세 수익률 최적화 |
| `team_bot_05_재건축왕.py` | 2000년 이전 재건축 후보 |
| `team_bot_06_역세권.py` | 경기 동남부(GTX/교통) |
| `team_bot_07_학군.py` | 학군 우수 지역 |
| `team_bot_08_균형.py` | 균형 포트폴리오 |
| `team_bot_09_가성비킹.py` | 저가 다량 매수 |

비용 효율을 위해 `claude-haiku-4-5` 사용 (60매물 완주 시 약 $0.5).

### 팀 봇 템플릿 (`3_실전봇/team_bot.py`)

참가팀이 `analyze_building()` 함수 내 프롬프트만 수정. `3_실전봇/claude.md`에 게임 전체 규칙이 Claude용으로 정리되어 있음.

---

## API 엔드포인트

### 스텝 운영 API
- `POST /init` — 게임 초기화 (팀 등록, 팀컬러 추첨, 매물 셔플)
- `POST /next_phase` — 다음 Phase 진행 (황금열쇠 선정)
- `POST /close_bidding` — 현재 매물 입찰 마감 (낙찰 처리)

### 봇 사용 API
- `GET /bot/status` — 전체 게임 상태 (모든 팀, 현재 매물, Phase 정보)
- `GET /bot/my_status/{team_id}` — 내 팀 상세 (보유 매물, 팀컬러, 점수)
- `GET /get_building` — 다음 매물 요청 (item 카운터 증가)
- `POST /put_bid` — 입찰 제출: `{"team_id": "1", "price": 15.5}`

### 기타
- `GET /` — `auction_dashboard.html` 서빙
- `GET /health` — 헬스 체크

---

## Windows 환경 주의사항

심판 서버 상단에 Windows 콘솔 한글 인코딩 처리 코드 포함:
```python
if sys.platform == 'win32':
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace')
```

네트워크: 심판 서버와 팀 노트북이 동일 Wi-Fi, `api.anthropic.com` 접속 가능해야 함.
