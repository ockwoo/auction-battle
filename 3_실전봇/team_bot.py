#!/usr/bin/env python3
# ============================================================
#  team_bot.py — 부동산 경매 배틀 팀봇 템플릿
#  실행: python team_bot.py
#  수정: analyze_building() 함수 안의 프롬프트만 바꾸세요!
# ============================================================

import anthropic
import requests
import time
import json
import os
from dotenv import load_dotenv

load_dotenv()

# ── 설정 ──────────────────────────────────────────────────
SERVER   = "http://localhost:5001"   # 심판 서버 주소
TEAM_ID  = "1"                       # ← 팀 번호 (1~9)
TEAM_NAME= "1팀"                     # ← 팀 이름

client = anthropic.Anthropic()

# ══════════════════════════════════════════════════════════
#  여기만 수정하세요! 프롬프트를 바꿔서 전략을 짜세요.
# ══════════════════════════════════════════════════════════
def analyze_building(apt_info: dict, my_cash: float, my_score: float,
                     phase: int, item: int, phase_key: dict,
                     active_dev_bonus: bool,
                     all_teams: dict = None) -> float:
    """
    매물을 분석하고 입찰가(억원)를 반환하는 함수.
    Claude API를 호출하여 전략적 판단을 내립니다.
    """

    prompt = f"""
당신은 부동산 경매 전문가입니다. 아래 매물과 상황을 분석하여 최적의 입찰가를 결정하세요.
필요하다면 인터넷에서 해당 아파트 정보를 검색하여 현재 시세를 파악하세요.

[현재 상황]
- Phase: {phase}/5  |  이번 매물: {item}/12
- 내 현금: {my_cash}억원
- 내 현재 가치점수: {my_score}억
- 황금열쇠 효과: {phase_key.get('name','없음')} — {phase_key.get('desc','없음')}
- 개발호재 누적 보너스: {'ON (+10%)' if active_dev_bonus else 'OFF'}

[이번 매물 정보 (법원 경매)]
- 위치: {apt_info.get('위치', apt_info.get('loc',''))}
- 건물면적: {apt_info.get('건물면적', apt_info.get('area_sqm',''))}
- 토지면적: {apt_info.get('토지면적', '')}
- 아파트년식: {apt_info.get('아파트년식', apt_info.get('year',''))}
- 감정가: {apt_info.get('감정가', str(apt_info.get('감정가',''))+'억원')}

[전략 가이드]
- 최종 가치 = 실제낙찰가 × Phase계수 × 팀컬러계수 + 누적월세
- 현금을 너무 많이 쓰면 후반 좋은 매물을 못 살 수 있음
- 반드시 입찰해야 함 (0원 입찰 불가)
- 감정가 대비 합리적인 금액을 제시하되 경쟁을 고려하세요

[전체 팀 현황] (상대팀 전략 분석용)
{teams_summary}

반드시 JSON 형식으로만 답하세요 (다른 텍스트 없이):
{{"bid": 입찰가(숫자, 억원 단위), "reason": "한줄이유"}}

제약: bid는 0.01 이상, {my_cash} 이하여야 합니다.
"""

    # 전체 팀 현황 요약 생성
    teams_summary = "정보 없음"
    if all_teams:
        lines = []
        sorted_teams = sorted(all_teams.items(), key=lambda x: x[1].get('score',0), reverse=True)
        for i, (tid, t) in enumerate(sorted_teams):
            mark = "← 나" if tid == TEAM_ID else ""
            lines.append(f"  {i+1}위 {t['name']}: 현금{t['cash']:.1f}억 점수{t['score']:.1f}억 {t['props_count']}채 {mark}")
        teams_summary = "\n".join(lines)

    try:
        response = client.messages.create(
            model="claude-opus-4-5",
            max_tokens=200,
            messages=[{"role": "user", "content": prompt}]
        )
        text = response.content[0].text.strip()
        # JSON 파싱
        text = text.replace("```json","").replace("```","").strip()
        data = json.loads(text)
        bid = float(data.get("bid", 0))
        reason = data.get("reason", "")
        print(f"  💭 Claude 판단: {bid}억 — {reason}")
        return bid
    except Exception as e:
        print(f"  ⚠️  Claude 오류: {e} → 감정가 80% 기본 입찰")
        return round(apt_info.get("감정가", 5) * 0.8, 2)

# ══════════════════════════════════════════════════════════
#  아래는 수정하지 마세요 (심판 서버 통신 코드)
# ══════════════════════════════════════════════════════════

# ── 심판 서버 API 함수 ────────────────────────────────────

def get_all_status() -> dict:
    """전체 게임 현황 (모든 팀 공개정보) — 상대팀 분석용"""
    r = requests.get(f"{SERVER}/bot/status", timeout=10)
    return r.json()

def get_my_status() -> dict:
    """내 팀 상세 현황 (점수, 보유아파트, 계수 등)"""
    r = requests.get(f"{SERVER}/bot/my_status/{TEAM_ID}", timeout=10)
    return r.json()

def get_building() -> dict:
    """다음 매물 정보 요청 (CSV 원본 데이터)"""
    r = requests.get(f"{SERVER}/get_building", timeout=10)
    return r.json()

def put_bid(price: float) -> dict:
    """입찰가 제출. price: 억원 단위"""
    r = requests.post(f"{SERVER}/put_bid",
        json={"team_id": TEAM_ID, "price": price}, timeout=10)
    return r.json()

def run():
    print(f"\n🤖 [{TEAM_NAME}] 봇 시작!")
    print(f"   서버: {SERVER}")
    print(f"   팀ID: {TEAM_ID}\n")

    last_item = 0
    last_phase = 0

    while True:
        try:
            status = get_status()
        except Exception as e:
            print(f"  서버 연결 대기 중... ({e})")
            time.sleep(3)
            continue

        game_status = status.get("status", "")
        phase = status.get("phase", 0)
        item  = status.get("item", 0)

        # 게임 종료
        if game_status == "finished":
            print("\n🏁 게임 종료!")
            teams = status.get("teams", {})
            ranking = sorted(teams.values(), key=lambda t: t.get("score",0), reverse=True)
            for i, t in enumerate(ranking):
                print(f"  {'🏆' if i==0 else f'{i+1}위'} {t['name']}: {t['score']:.2f}억")
            break

        # 입찰 가능한 상태인지 확인
        if game_status == "bidding":
            my_team = status.get("teams", {}).get(TEAM_ID, {})
            my_cash = my_team.get("cash", 0)
            my_score = my_team.get("score", 0)
            current_apt = status.get("current_apt", {})
            phase_key = status.get("phase_key", {})
            dev_bonus = status.get("active_dev_bonus", False)
            current_bids = status.get("current_bids", {})

            # 이미 입찰했으면 스킵
            if TEAM_ID in current_bids:
                time.sleep(1)
                continue

            # 새 매물이면 입찰
            if current_apt and (phase != last_phase or item != last_item):
                last_phase = phase
                last_item  = item

                print(f"\n📍 P{phase}-{item} | {current_apt.get('name','?')}")
                print(f"   감정가: {current_apt.get('감정가','?')}억 | 내 현금: {my_cash}억")
                if phase_key:
                    print(f"   황금열쇠: {phase_key.get('emoji','')} {phase_key.get('name','')}")

                # Claude 판단
                # 전체 팀 현황 가져오기
                all_teams_data = {}
                try:
                    status_resp = get_all_status()
                    all_teams_data = status_resp.get("teams", {})
                except:
                    pass

                bid = analyze_building(
                    current_apt, my_cash, my_score,
                    phase, item, phase_key, dev_bonus,
                    all_teams=all_teams_data
                )

                # 범위 보정
                bid = max(0.01, min(bid, my_cash))
                bid = round(bid, 2)

                # 입찰 제출
                result = put_bid(bid)
                if result.get("ok"):
                    print(f"  ✅ 입찰 완료: {bid}억")
                else:
                    print(f"  ❌ 입찰 실패: {result.get('msg')}")

        time.sleep(1)

if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser()
    parser.add_argument("--team_id",   default=TEAM_ID)
    parser.add_argument("--team_name", default=TEAM_NAME)
    args, _ = parser.parse_known_args()
    TEAM_ID   = args.team_id
    TEAM_NAME = args.team_name
    run()
