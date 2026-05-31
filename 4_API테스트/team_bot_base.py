# -*- coding: utf-8 -*-
"""
팀봇 베이스 템플릿 - 모든 봇의 공통 코드
각 팀봇은 STRATEGY 변수와 get_prompt() 함수만 다릅니다
"""
import anthropic, requests, time, json, re, argparse, os, sys
from dotenv import load_dotenv
load_dotenv()

SERVER    = "http://localhost:5001"
TEAM_ID   = "1"
TEAM_NAME = "1팀"
STRATEGY  = "균형 투자"  # 각 봇마다 다름

client = anthropic.Anthropic()

def get_prompt(apt, my_cash, my_score, phase, item, phase_key, dev_bonus, teams, my_color):
    """전략별 프롬프트 - 각 봇파일에서 오버라이드"""
    teams_txt = "\n".join([
        f"  {i+1}위 {t['name']}: 현금{t['cash']:.1f}억 점수{t['score']:.1f}억 {t['props_count']}채"
        for i,(tid,t) in enumerate(sorted(teams.items(), key=lambda x:x[1].get('score',0), reverse=True))
    ])
    return f"""당신은 부동산 경매 전문가입니다. 전략: {STRATEGY}

[상황] Phase:{phase}/5 매물:{item}/12 현금:{my_cash}억 점수:{my_score}억
[팀컬러] {my_color}
[황금열쇠] {phase_key.get('name','없음')}: {phase_key.get('desc','')}
[개발호재] {'ON(+10%)' if dev_bonus else 'OFF'}

[매물]
위치: {apt.get('위치', apt.get('loc',''))}
면적: {apt.get('건물면적', '')} / 토지: {apt.get('토지면적','')}
년식: {apt.get('아파트년식', '')}
감정가: {apt.get('감정가','')}

[경쟁현황]
{teams_txt}

JSON으로만 답하세요: {{"bid": 숫자(억), "reason": "한줄"}}
제약: 0.01 이상, {my_cash} 이하"""

def run():
    print(f"[{TEAM_NAME}] 봇 시작 | 전략: {STRATEGY}", flush=True)
    last_phase, last_item = -1, -1

    while True:
        try:
            s = requests.get(f"{SERVER}/bot/status", timeout=5).json()
        except Exception as e:
            print(f"서버 대기... ({e})", flush=True); time.sleep(3); continue

        status = s.get("status","")
        phase  = s.get("phase", 0)
        item   = s.get("item", 0)
        teams  = s.get("teams", {})

        if status == "finished":
            print("게임 종료!", flush=True)
            for t in sorted(teams.values(), key=lambda x:x.get("score",0), reverse=True):
                mark = " <- 나" if t.get("id")==str(TEAM_ID) else ""
                print(f"  {t['name']}: {t.get('score',0):.1f}억{mark}", flush=True)
            break

        if status == "bidding":
            if phase==last_phase and item==last_item: time.sleep(0.5); continue
            if str(TEAM_ID) in s.get("current_bids",{}): time.sleep(0.5); continue

            last_phase, last_item = phase, item
            my_team   = teams.get(str(TEAM_ID), {})
            my_cash   = my_team.get("cash", 50.0)
            my_score  = my_team.get("score", 0.0)
            apt       = s.get("current_apt", {})
            phase_key = s.get("phase_key", {})
            dev_bonus = s.get("active_dev_bonus", False)

            # 내 팀컬러
            try:
                me = requests.get(f"{SERVER}/bot/my_status/{TEAM_ID}", timeout=5).json()
                color = me.get("color", {})
                my_color = f"{color.get('emoji','')} {color.get('name','')} - {color.get('desc','')}"
            except:
                my_color = "정보없음"

            print(f"P{phase}-{item} 분석중... 현금:{my_cash:.1f}억", flush=True)

            try:
                prompt = get_prompt(apt, my_cash, my_score, phase, item, phase_key, dev_bonus, teams, my_color)
                resp = client.messages.create(
                    model="claude-haiku-4-5-20251001",
                    max_tokens=150,
                    messages=[{"role":"user","content":prompt}]
                )
                text = resp.content[0].text.strip().replace("```json","").replace("```","").strip()
                data = json.loads(text)
                bid  = float(data.get("bid", 0))
                reason = data.get("reason","")
                print(f"  -> {bid}억 | {reason}", flush=True)
            except Exception as e:
                print(f"  Claude 오류: {e}", flush=True)
                m = re.search(r'([\d,]+)억', str(apt.get('감정가','10억')))
                감정가 = float(m.group(1).replace(',','')) if m else 10.0
                bid = round(감정가 * 0.85, 2)

            bid = max(0.01, min(round(bid, 2), my_cash))
            res = requests.post(f"{SERVER}/put_bid",
                json={"team_id":str(TEAM_ID),"price":bid}, timeout=5).json()
            if res.get("ok"):
                print(f"  입찰완료: {bid}억", flush=True)
            else:
                print(f"  실패: {res.get('msg')}", flush=True)

        time.sleep(0.5)

if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--team_id",   default=TEAM_ID)
    parser.add_argument("--team_name", default=TEAM_NAME)
    parser.add_argument("--server",    default=SERVER)
    args, _ = parser.parse_known_args()
    TEAM_ID = args.team_id; TEAM_NAME = args.team_name; SERVER = args.server
    run()
