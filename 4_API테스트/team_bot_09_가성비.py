# -*- coding: utf-8 -*-
"""
가성비킹팀 봇 - 전략: 낮은 가격에 최대한 많이 낙찰
"""
import sys, os
sys.path.insert(0, os.path.dirname(__file__))
from team_bot_base import *

TEAM_ID   = "9"
TEAM_NAME = "가성비킹팀"
STRATEGY  = "낮은 가격에 최대한 많이 낙찰"

def get_prompt(apt, my_cash, my_score, phase, item, phase_key, dev_bonus, teams, my_color):
    teams_txt = "\n".join([
        f"  {i+1}위 {t['name']}: 현금{t['cash']:.1f}억 점수{t['score']:.1f}억 {t['props_count']}채"
        for i,(tid,t) in enumerate(sorted(teams.items(), key=lambda x:x[1].get('score',0), reverse=True))
    ])
    return f"""당신은 부동산 경매 전문가입니다.

[전략] 낮은 가격에 최대한 많이 낙찰
최대한 많은 매물을 낮은 가격에 낙찰받으세요.
감정가의 80~90% 수준으로 입찰하되, 경쟁이 없는 매물은 더 낮게 입찰하세요.
월세 누적을 극대화하기 위해 채수를 늘리는 것이 목표입니다.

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
