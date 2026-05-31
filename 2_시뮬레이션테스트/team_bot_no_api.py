# -*- coding: utf-8 -*-
import requests, time, re, random, argparse, sys

SERVER    = "http://localhost:5001"
TEAM_ID   = "1"
TEAM_NAME = "1팀"

def parse_price(s):
    s = str(s)
    m1 = re.search(r'([\d,]+)억', s)
    m2 = re.search(r'억.*?([\d,]+)만', s)
    ok = float(m1.group(1).replace(',','')) if m1 else 0
    man = float(m2.group(1).replace(',',''))/10000 if m2 else 0
    result = ok + man
    return result if result > 0 else 10.0

def decide_bid(apt, my_cash, my_score, phase, item, phase_key, dev_bonus, all_teams):
    gamjeong = 0
    for key in ['감정가', 'csv_감정가']:
        v = apt.get(key)
        if v:
            try:
                gamjeong = parse_price(str(v))
                if gamjeong > 0:
                    break
            except:
                pass
    if gamjeong <= 0:
        gamjeong = 10.0

    ratio = random.uniform(0.88, 1.08)

    if phase_key:
        name = phase_key.get('name','')
        if '인하' in name:    ratio *= 1.04
        if '인상' in name:    ratio *= 0.93
        if '완화' in name:    ratio *= 1.03
        if '개발호재' in name: ratio *= 1.07
    if dev_bonus:
        ratio *= 1.05

    remaining = (5 - phase) * 12 + (12 - item)
    if remaining <= 12: ratio *= 1.04
    if remaining <= 6:  ratio *= 1.06

    if all_teams:
        sorted_t = sorted(all_teams.values(), key=lambda t: t.get('score',0), reverse=True)
        my_rank  = next((i+1 for i,t in enumerate(sorted_t) if t.get('id')==str(TEAM_ID)), 5)
        if my_rank > 5: ratio *= 1.06
        if my_rank == 1: ratio *= 0.95

    bid = round(gamjeong * ratio, 2)
    bid = min(bid, my_cash * 0.6)
    bid = max(0.01, bid)
    return bid

def run():
    print(f"[{TEAM_NAME}] 봇 시작 (규칙 기반)", flush=True)
    print(f"서버: {SERVER}  팀ID: {TEAM_ID}", flush=True)

    last_bid_item  = -1
    last_bid_phase = -1

    while True:
        try:
            r = requests.get(f"{SERVER}/bot/status", timeout=5)
            s = r.json()
        except Exception as e:
            print(f"서버 대기중... ({e})", flush=True)
            time.sleep(3)
            continue

        status = s.get('status','')
        phase  = s.get('phase', 0)
        item   = s.get('item', 0)
        teams  = s.get('teams', {})
        my_team = teams.get(str(TEAM_ID), {})
        my_cash  = my_team.get('cash', 50.0)
        my_score = my_team.get('score', 0.0)

        if status == 'finished':
            print("게임 종료!", flush=True)
            for t in sorted(teams.values(), key=lambda x: x.get('score',0), reverse=True):
                mark = " <- 나" if t.get('id') == str(TEAM_ID) else ""
                print(f"  {t.get('name')}: {t.get('score',0):.2f}억{mark}", flush=True)
            break

        if status == 'bidding':
            if phase == last_bid_phase and item == last_bid_item:
                time.sleep(0.5)
                continue

            bids = s.get('current_bids', {})
            if str(TEAM_ID) in bids:
                time.sleep(0.5)
                continue

            apt = s.get('current_apt') or {}
            phase_key = s.get('phase_key') or {}
            dev_bonus = s.get('active_dev_bonus', False)

            print(f"P{phase}-{item} 입찰 현금:{my_cash:.1f}억", flush=True)

            bid = decide_bid(apt, my_cash, my_score, phase, item, phase_key, dev_bonus, teams)

            try:
                res = requests.post(f"{SERVER}/put_bid",
                    json={"team_id": str(TEAM_ID), "price": bid},
                    timeout=5).json()
                if res.get('ok'):
                    print(f"  입찰: {bid}억", flush=True)
                    last_bid_phase = phase
                    last_bid_item  = item
                else:
                    print(f"  실패: {res.get('msg')}", flush=True)
            except Exception as e:
                print(f"  오류: {e}", flush=True)

        time.sleep(0.5)

if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--team_id",   default=TEAM_ID)
    parser.add_argument("--team_name", default=TEAM_NAME)
    args, _ = parser.parse_known_args()
    TEAM_ID   = args.team_id
    TEAM_NAME = args.team_name
    run()
