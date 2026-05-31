# 3. 실전봇 (행사 당일 각 팀 사용)

**Claude API**로 매물을 분석하고 전략적으로 입찰하는 봇입니다.
`claude.md` 파일을 Claude에게 보여주고 봇을 개발하세요!

## 실행 방법

**1) 패키지 설치**
```bash
pip install anthropic requests python-dotenv
```

**2) API 키 설정**
`.env` 파일 생성:
```
ANTHROPIC_API_KEY=sk-ant-여기에붙여넣기
```

**3) 봇 실행** (행사 당일 서버 IP 받아서 입력)
```bash
python team_bot.py --team_id 1 --team_name "1팀" --server http://192.168.x.x:5001
```

## 봇 개발 방법

1. `claude.md` 파일을 Claude에 업로드
2. "이 파일 읽고 우리 팀 전략으로 team_bot.py 만들어줘" 요청
3. `team_bot.py`의 `analyze_building()` 함수 안 프롬프트 수정
4. 테스트 후 행사 당일 실행

## 파일 구성

```
3_실전봇/
├── team_bot.py      ← 수정해서 사용하는 봇
├── claude.md        ← Claude에게 보여줄 게임 가이드
├── requirements.txt
└── .env             ← 직접 만들기 (API 키, git에 올리지 말 것!)
```

## 주의사항

- `.env` 파일은 절대 GitHub에 올리지 마세요!
- API 키는 행사 당일 배포됩니다
- 반드시 입찰해야 합니다 (0원 불가)
- 현금 초과 입찰은 서버에서 거부됩니다
