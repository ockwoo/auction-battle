# 2. 시뮬레이션 테스트 (API 없이 로컬 전체 테스트)

**Anthropic API 키 없이** 혼자서 전체 게임 흐름을 테스트할 수 있습니다.
규칙 기반 봇 9개가 자동으로 입찰합니다.

## 실행 방법

**1) 패키지 설치 (최초 1회)**
```bash
pip install flask flask-cors requests
```

**2) 한번에 실행 (서버 + 봇 9개)**
```bash
python run_local_test.py
```

**3) 대시보드 접속**
```
http://localhost:5001
```

## 진행 순서

1. `python run_local_test.py` 실행
2. `http://localhost:5001` 접속 → **서버 연결됨** 확인
3. **[추첨/초기화]** → 팀컬러 추첨 → **[경매 시작]**
4. **[Phase 1 시작]**
5. **[다음 매물]** 클릭 → 봇들이 자동 입찰 (터미널에 로그 찍힘)
6. **[입찰 마감]** → 낙찰 처리
7. 반복 → 12개 완료 → **[Phase 종료]** → 다음 Phase
8. 5 Phase 완료 → 최종 결과

## 파일 구성

```
2_시뮬레이션테스트/
├── run_local_test.py      ← 서버 + 봇 9개 한번에 실행
├── team_bot_no_api.py     ← 규칙 기반 봇 (API 없음)
├── judge_server.py        ← 심판 서버
├── auction_dashboard.html ← 대시보드
├── apt60.json             ← 매물 데이터
└── requirements.txt
```
