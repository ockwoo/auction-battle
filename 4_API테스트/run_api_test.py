# -*- coding: utf-8 -*-
"""
run_api_test.py - API 키로 실제 Claude 봇 9개 테스트
실행: python run_api_test.py
"""
import subprocess, sys, time, os, signal, threading, requests

SERVER_URL = "http://localhost:5001"
TEAMS = [
    ("1", "강남불패팀"),
    ("2", "신축러버팀"),
    ("3", "현금부자팀"),
    ("4", "월세부자팀"),
    ("5", "재건축왕팀"),
    ("6", "역세권팀"),
    ("7", "학군프리팀"),
    ("8", "균형투자팀"),
    ("9", "가성비킹팀"),
]
procs = []

def stream(name, proc):
    try:
        while True:
            line = proc.stdout.readline()
            if not line: break
            line = line.rstrip()
            if line: print(f"[{name}] {line}", flush=True)
    except: pass

def wait_server():
    print("서버 시작 대기중", end="", flush=True)
    for _ in range(30):
        try:
            requests.get(f"{SERVER_URL}/", timeout=2)
            print(" OK\n"); return True
        except:
            print(".", end="", flush=True); time.sleep(1)
    print(" FAIL\n"); return False

def shutdown(sig=None, frame=None):
    print("\n종료 중...")
    for _, proc in procs:
        if proc.poll() is None: proc.terminate()
    sys.exit(0)

signal.signal(signal.SIGINT, shutdown)

# API 키 확인
api_key = os.environ.get("ANTHROPIC_API_KEY") or ""
if not api_key:
    env_file = os.path.join(os.path.dirname(__file__), ".env")
    if os.path.exists(env_file):
        for line in open(env_file):
            if line.startswith("ANTHROPIC_API_KEY"):
                api_key = line.split("=", 1)[1].strip()
if not api_key:
    print("ERROR: ANTHROPIC_API_KEY 가 없습니다!")
    print(".env 파일을 만들고 ANTHROPIC_API_KEY=sk-ant-... 를 입력하세요.")
    sys.exit(1)

print("=" * 55)
print("  부동산 AI 경매 배틀 - API 테스트 (Claude 봇 9개)")
print("=" * 55)

env = os.environ.copy()
env["PYTHONIOENCODING"] = "utf-8"
env["ANTHROPIC_API_KEY"] = api_key

# 1. 심판 서버
print("\n[1] 심판 서버 시작...")
srv = subprocess.Popen(
    [sys.executable, "-u", "judge_server.py"],
    stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
    encoding="utf-8", errors="replace", bufsize=0, env=env
)
procs.append(("서버", srv))
threading.Thread(target=stream, args=("서버", srv), daemon=True).start()

if not wait_server():
    print("서버 시작 실패!")
    shutdown()

# 2. 봇 9개
print(f"[2] Claude 봇 {len(TEAMS)}개 시작...")
for i, (tid, name) in enumerate(TEAMS):
    bot_file = f"team_bot_{tid:02d}_{name.replace('팀','')}.py"
    if not os.path.exists(bot_file):
        bot_file = "team_bot_base.py"
    proc = subprocess.Popen(
        [sys.executable, "-u", bot_file,
         "--team_id", tid, "--team_name", name, "--server", SERVER_URL],
        stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
        encoding="utf-8", errors="replace", bufsize=0, env=env
    )
    procs.append((name, proc))
    threading.Thread(target=stream, args=(name, proc), daemon=True).start()
    print(f"   {name} 시작")
    time.sleep(0.3)

print(f"""
{'─'*55}
준비 완료!

브라우저에서: http://localhost:5001

순서:
  1. 추첨/초기화
  2. 경매 시작
  3. Phase 1 시작
  4. 다음 매물 -> Claude 봇들이 자동 입찰
  5. 입찰 마감

종료: Ctrl+C
{'─'*55}
""", flush=True)

while True:
    time.sleep(1)
