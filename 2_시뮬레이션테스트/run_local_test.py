# -*- coding: utf-8 -*-
import subprocess, sys, time, os, signal, threading, requests

SERVER_URL = "http://localhost:5001"
TEAMS = [
    ("1","1팀"),("2","2팀"),("3","3팀"),
    ("4","4팀"),("5","5팀"),("6","6팀"),
    ("7","7팀"),("8","8팀"),("9","9팀"),
]
procs = []

def stream(name, proc):
    try:
        while True:
            line = proc.stdout.readline()
            if not line:
                break
            line = line.rstrip()
            if line:
                print(f"[{name}] {line}", flush=True)
    except Exception:
        pass

def wait_server():
    print("서버 시작 대기중", end="", flush=True)
    for _ in range(30):
        try:
            requests.get(f"{SERVER_URL}/", timeout=2)
            print(" OK")
            return True
        except:
            print(".", end="", flush=True)
            time.sleep(1)
    print(" FAIL")
    return False

def shutdown(sig=None, frame=None):
    print("\n종료 중...")
    for _, proc in procs:
        if proc.poll() is None:
            proc.terminate()
    sys.exit(0)

signal.signal(signal.SIGINT, shutdown)

print("=" * 50)
print("  부동산 AI 경매 배틀 - 로컬 테스트")
print("=" * 50)

# 1. 심판 서버 실행
print("\n[1] 심판 서버 시작...")
env = os.environ.copy()
env["PYTHONIOENCODING"] = "utf-8"

srv = subprocess.Popen(
    [sys.executable, "-u", "judge_server.py"],
    stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
    encoding="utf-8", errors="replace", bufsize=0, env=env
)
procs.append(("서버", srv))
threading.Thread(target=stream, args=("서버", srv), daemon=True).start()

if not wait_server():
    print("서버 시작 실패! judge_server.py 직접 실행해서 오류 확인하세요.")
    shutdown()

# 2. 봇 9개 실행
print(f"\n[2] 봇 {len(TEAMS)}개 시작...")
for i, (tid, name) in enumerate(TEAMS):
    proc = subprocess.Popen(
        [sys.executable, "-u", "team_bot_no_api.py",
         "--team_id", tid, "--team_name", name],
        stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
        encoding="utf-8", errors="replace", bufsize=0, env=env
    )
    procs.append((name, proc))
    threading.Thread(target=stream, args=(name, proc), daemon=True).start()
    print(f"   {name} 시작")
    time.sleep(0.1)

print(f"""
{'─'*50}
준비 완료!

[3] 브라우저에서: http://localhost:5001

순서:
  1. 추첨/초기화 버튼 클릭
  2. 추첨 완료 후 경매 시작 클릭
  3. Phase 1 시작 클릭
  4. 다음 매물 클릭 -> 봇 자동 입찰
  5. 입찰 마감 클릭 -> 낙찰 처리

종료: Ctrl+C
{'─'*50}
""", flush=True)

while True:
    time.sleep(1)
