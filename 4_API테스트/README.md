# 4. API 테스트 (Claude 봇 9개 실전 테스트)

Anthropic API 키 하나로 **서로 다른 전략의 봇 9개**를 동시에 실행합니다.
실제 해커톤과 동일한 환경으로 테스트할 수 있습니다.

## 봇 전략 목록

| 봇 | 팀명 | 전략 |
|----|------|------|
| team_bot_01 | 강남불패팀 | 강남/서초/송파 집중 공략 |
| team_bot_02 | 신축러버팀 | 2015년 이후 신축 아파트 집중 |
| team_bot_03 | 현금부자팀 | 현금 비축 후 후반 집중 투자 |
| team_bot_04 | 월세부자팀 | 월세 수익률 최우선, 채수 극대화 |
| team_bot_05 | 재건축왕팀 | 구축 재건축 아파트 집중 |
| team_bot_06 | 역세권팀 | 경기도 GTX/교통호재 집중 |
| team_bot_07 | 학군팀 | 학군 최상 지역 집중 |
| team_bot_08 | 균형팀 | 균형 잡힌 포트폴리오 |
| team_bot_09 | 가성비킹팀 | 낮은 가격에 최대한 많이 낙찰 |

## 실행 방법

**1) 패키지 설치**
```bash
pip install flask flask-cors anthropic requests python-dotenv
```

**2) API 키 설정**
`.env.example` 파일을 `.env`로 복사하고 API 키 입력:
```bash
cp .env.example .env
# .env 파일 열어서 API 키 입력
```

**3) 한번에 실행**
```bash
python run_api_test.py
```

**4) 대시보드 접속**
```
http://localhost:5001
```

## 파일 구성

```
4_API테스트/
├── run_api_test.py           ← 서버 + 봇 9개 한번에 실행
├── team_bot_base.py          ← 공통 베이스 코드
├── team_bot_01_강남불패.py   ← 봇 1
├── team_bot_02_신축러버.py   ← 봇 2
├── team_bot_03_현금부자.py   ← 봇 3
├── team_bot_04_월세부자.py   ← 봇 4
├── team_bot_05_재건축왕.py   ← 봇 5
├── team_bot_06_역세권.py     ← 봇 6
├── team_bot_07_학군.py       ← 봇 7
├── team_bot_08_균형.py       ← 봇 8
├── team_bot_09_가성비.py     ← 봇 9
├── judge_server.py
├── apt60.json
├── auction_dashboard.html
├── requirements.txt
├── .env.example              ← .env로 복사해서 API 키 입력
└── .gitignore
```

## 비용 예상

```
봇 9개 × 60매물 × claude-haiku = 540회 호출
540회 × ~$0.001 ≈ $0.5 미만
```
