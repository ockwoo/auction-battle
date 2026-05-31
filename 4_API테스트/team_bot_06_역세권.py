# -*- coding: utf-8 -*-
"""
역세권팀 봇 - 전략: 경기도 역세권/교통호재 집중
"""
import sys, os
sys.path.insert(0, os.path.dirname(__file__))
from team_bot_base import *

TEAM_ID   = "6"
TEAM_NAME = "역세권팀"
STRATEGY  = "경기도 역세권/교통호재 집중"

def get_prompt(apt, my_cash, my_score, phase, item, phase_key, dev_bonus, teams, my_color):
    teams_txt = "\n".join([
        f"  {i+1}위 {t['name']}: 현금{t['cash']:.1f}억 점수{t['score']:.1f}억 {t['props_count']}채"
        for i,(tid,t) in enumerate(sorted(teams.items(), key=lambda x:x[1].get('score',0), reverse=True))
    ])
    return f"""당신은 부동산 경매 전문가입니다.

[전략] 경기도 역세권/교통호재 집중
경기도 아파트 중 GTX, 신분당선 등 교통 호재가 있는 매물을 공략하세요.
성남시, 수원시, 용인시 등 경기 동남부 아파트를 우선하세요.
서울 아파트는 감정가의 75% 이하에서만 입찰하세요.

[현재 상황]
- Phase: {phase}/5 | 매물: {item}/12
- 내 현금: {my_cash}억 | 점수: {my_score}억
- 팀컬러: {my_color}
- 황금열쇠: {phase_key.get('name','없음')} - {phase_key.get('desc','')}
- 개발호재: {'ON(+10%)' if dev_bonus else 'OFF'}

[매물 정보]
- 위치: {apt.get('위치', apt.get('loc',''))}
- 면적: {apt.get('건물면적', '')} / 토지: {apt.get('토지면적','')}
- 년식: {apt.get('아파트년식', '')}
- 감정가: {apt.get('감정가','')}

[전체 팀 현황]
{teams_txt}

전략에 맞게 최적의 입찰가를 결정하세요.
JSON으로만 답하세요: {"bid": 숫자(억원), "reason": "한줄이유"}
제약: bid는 0.01 이상, {my_cash} 이하"""

if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser()
    parser.add_argument("--team_id",   default=TEAM_ID)
    parser.add_argument("--team_name", default=TEAM_NAME)
    parser.add_argument("--server",    default=SERVER)
    args, _ = parser.parse_known_args()
    TEAM_ID = args.team_id; TEAM_NAME = args.team_name; SERVER = args.server
    run()
