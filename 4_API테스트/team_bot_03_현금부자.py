# -*- coding: utf-8 -*-
"""
현금부자팀 봇 - 전략: 현금 비축 후 후반 집중 투자
"""
import sys, os
sys.path.insert(0, os.path.dirname(__file__))
from team_bot_base import *

TEAM_ID   = "3"
TEAM_NAME = "현금부자팀"
STRATEGY  = "현금 비축 후 후반 집중 투자"

def get_prompt(apt, my_cash, my_score, phase, item, phase_key, dev_bonus, teams, my_color):
    teams_txt = "\n".join([
        f"  {i+1}위 {t['name']}: 현금{t['cash']:.1f}억 점수{t['score']:.1f}억 {t['props_count']}채"
        for i,(tid,t) in enumerate(sorted(teams.items(), key=lambda x:x[1].get('score',0), reverse=True))
    ])
    return f"""당신은 부동산 경매 전문가입니다.

[전략] 현금 비축 후 후반 집중 투자
Phase 1~2는 현금을 아끼세요. 감정가의 75% 이하로만 입찰하세요.
Phase 3부터 점차 공격적으로, Phase 4~5는 보유 현금의 40~60%를 과감하게 투자하세요.
현금을 많이 가진 팀이 후반에 유리합니다.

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
