# 1. 심판 서버 (스텝 전용)

행사 당일 **스텝 노트북**에서 실행합니다.
대시보드 화면도 이 서버에서 함께 서빙됩니다.

## 실행 방법

**1) 패키지 설치 (최초 1회)**
```bash
pip install flask flask-cors requests
```

**2) 서버 실행**
```bash
python judge_server.py
```

**3) 대시보드 접속**
```
http://localhost:5001
```

## 진행 순서 (스텝)

1. `python judge_server.py` 실행
2. 브라우저에서 `http://localhost:5001` 접속
3. **[추첨/초기화]** → 9팀 팀컬러 추첨 → **[경매 시작]**
4. **[Phase 1 시작]**
5. 각 팀이 봇 실행하면 자동 입찰됨
6. **[입찰 마감]** → 낙찰 처리 → 리스크 카드 확인
7. **[다음 매물]** 반복
8. 12개 완료 → **[Phase 종료]** → 다음 Phase 시작
9. 5 Phase 완료 → 최종 결과 화면

## 네트워크

- 서버 포트: **5001**
- 팀 노트북에서 접속: `http://[스텝IP]:5001`
- 같은 Wi-Fi 필요 / `api.anthropic.com` 접속 가능해야 함

## 파일 구성

```
1_심판서버/
├── judge_server.py        ← 메인 서버
├── apt60.json             ← 실물 경매 매물 60개
├── auction_dashboard.html ← 스크린용 대시보드
└── requirements.txt
```
