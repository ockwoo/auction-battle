# -*- coding: utf-8 -*-
import sys, io
if sys.platform == 'win32':
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace')
    sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding='utf-8', errors='replace')

# judge_server.py — 부동산 경매 배틀 심판 서버
# 실행: python judge_server.py
# 접속: http://localhost:5001

from flask import Flask, jsonify, request, Response
from flask_cors import CORS
import json, random, copy, datetime

app = Flask(__name__)
CORS(app, origins="*")

@app.after_request
def add_cors(r):
    r.headers["Access-Control-Allow-Origin"]  = "*"
    r.headers["Access-Control-Allow-Headers"] = "Content-Type"
    r.headers["Access-Control-Allow-Methods"] = "GET,POST,OPTIONS"
    return r

with open('apt60.json', 'r', encoding='utf-8') as f:
    ALL_APTS = json.load(f)

TEAM_COLORS = [
    {"id":1,  "name":"신축lover",      "desc":"10년 이내 물건 +5%",             "emoji":"✨"},
    {"id":2,  "name":"소형lover",      "desc":"59㎡ 이하 +2%",                  "emoji":"🏠"},
    {"id":3,  "name":"반도체셔세권",    "desc":"경기동남부 +2%",                  "emoji":"💻"},
    {"id":4,  "name":"곧죽어도강남",    "desc":"강남/서초/송파 +2%",              "emoji":"👑"},
    {"id":5,  "name":"대형lover",      "desc":"120㎡ 이상 +2%",                 "emoji":"🏰"},
    {"id":6,  "name":"다주택자",       "desc":"낙찰 1개당 +0.22%",              "emoji":"🔑"},
    {"id":7,  "name":"권리분석의달인",  "desc":"2등과 0.5% 이하 차이 시 +2%",    "emoji":"🔍"},
    {"id":8,  "name":"monopoly",      "desc":"같은 구/시 3개 이내 +4%",         "emoji":"🎲"},
    {"id":9,  "name":"대부호",         "desc":"2등과 10% 이상 차이 시 +5%",     "emoji":"💰"},
    {"id":10, "name":"모로가도서울",    "desc":"비강남 서울 +2%",                "emoji":"🗼"},
]

GOLDEN_KEYS = [
    {"id":1,"name":"기준금리 인하",   "desc":"모든 아파트 +2%, 대형 추가 +1%",   "emoji":"📉","color":"eg"},
    {"id":2,"name":"기준금리 인상",   "desc":"모든 아파트 -2%, 대형 추가 -1%",   "emoji":"📈","color":"er"},
    {"id":3,"name":"재건축 규제 완화","desc":"노후아파트(2000년 이전) +4%",       "emoji":"🏗️","color":"ebl"},
    {"id":4,"name":"재건축 규제 강화","desc":"노후아파트(2000년 이전) -4%",       "emoji":"🚫","color":"er"},
    {"id":5,"name":"공급폭탄",       "desc":"경기도 -3%, 서울 0%",              "emoji":"💥","color":"er"},
    {"id":6,"name":"경기침체",       "desc":"소형(59㎡이하) 제외 -1%",          "emoji":"📊","color":"er"},
    {"id":7,"name":"숨은 개발호재",  "desc":"이후 모든 낙찰가치 +10% (누적)",    "emoji":"🌟","color":"eg"},
]

RISK_CARDS = [
    {"id":1,"name":"명도난항",            "desc":"이사 거부 법적 분쟁",      "effect":-0.2, "type":"fixed","emoji":"😤","color":"bad"},
    {"id":2,"name":"체납관리비 발견",      "desc":"전 입주자 관리비 미납",    "effect":-0.1, "type":"fixed","emoji":"📋","color":"bad"},
    {"id":3,"name":"누수하자 발견",        "desc":"입주 후 누수 발견",        "effect":-0.01,"type":"pct",  "emoji":"💧","color":"bad"},
    {"id":4,"name":"빠른 명도",           "desc":"신속 이사 완료",           "effect": 0.1, "type":"fixed","emoji":"🚀","color":"good"},
    {"id":5,"name":"예상보다 높은 임대수요","desc":"임대 수요 높음",           "effect": 0.01,"type":"pct",  "emoji":"📈","color":"good"},
    {"id":6,"name":"권리분석 성공",        "desc":"숨겨진 문제 사전 발견",    "effect": 0.2, "type":"fixed","emoji":"✅","color":"good"},
]

G = {}

def save_to_file():
    try:
        with open("game_state.json","w",encoding="utf-8") as f:
            json.dump({k:v for k,v in G.items() if k!="snapshots"},f,ensure_ascii=False,indent=2)
    except Exception as e:
        print(f"[WARN] 파일저장실패: {e}", flush=True)

def assign_keys():
    keys=[]; dev7=False
    for p in range(5):
        if p==4 and not dev7: keys.append(6)
        else:
            pool=[0,1,2,3,4,5]+([6] if not dev7 else [])
            c=random.choice(pool); keys.append(c)
            if c==6: dev7=True
    return keys

def phase_coeff(apt, key_id, dev_bonus):
    c=1.0
    if   key_id==1: c=1.03 if apt.get("is_large") else 1.02
    elif key_id==2: c=0.97 if apt.get("is_large") else 0.98
    elif key_id==3: c=1.04 if apt.get("is_old")   else 1.0
    elif key_id==4: c=0.96 if apt.get("is_old")   else 1.0
    elif key_id==5: c=0.97 if apt.get("region")=="경기" else 1.0
    elif key_id==6: c=1.0  if apt.get("is_small") else 0.99
    elif key_id==7: c=1.10
    if dev_bonus and key_id!=7: c=round(c*1.10,4)
    return round(c,4)

def team_coeff(team, apt, all_bids, my_bid):
    cid=team["color"]["id"]; c=1.0
    if   cid==1 and apt.get("is_new"):        c=1.05
    elif cid==2 and apt.get("is_small"):       c=1.02
    elif cid==3 and apt.get("is_gyeonggi_se"): c=1.02
    elif cid==4 and apt.get("is_gangnam"):     c=1.02
    elif cid==5 and apt.get("is_large"):       c=1.02
    elif cid==6: c=1.0+len(team.get("props",[]))*0.0022
    elif cid==7:
        vals=sorted([v for v in all_bids.values() if isinstance(v,(int,float))],reverse=True)
        if len(vals)>=2 and vals[0]>0 and abs(vals[0]-vals[1])/vals[0]*100<=0.5: c=1.02
    elif cid==8:
        cnt=sum(1 for p in team.get("props",[]) if p.get("district")==apt.get("district",""))
        if cnt<3: c=1.04
    elif cid==9:
        vals=sorted([v for v in all_bids.values() if isinstance(v,(int,float))],reverse=True)
        if len(vals)>=2 and vals[0]>0 and (vals[0]-vals[1])/vals[0]*100>=10: c=1.05
    elif cid==10 and apt.get("is_seoul") and not apt.get("is_gangnam"): c=1.02
    return round(c,4)

def month_label():
    if not G or G.get("phase",0)==0: return "2026년 6월"
    # Phase1 Item1=7월, Item7=다음해1월(성과금), Item12=다음해6월
    total = (G["phase"]-1)*12 + G["item"]
    month = (6 + total - 1) % 12 + 1
    year  = 2026 + (6 + total - 1) // 12
    return f"{year}년 {month}월"

def snap():
    s=copy.deepcopy({k:v for k,v in G.items() if k!="snapshots"})
    s["_at"]=datetime.datetime.now().isoformat()
    G["snapshots"].append(s)
    if len(G["snapshots"])>80: G["snapshots"]=G["snapshots"][-60:]
    save_to_file()

@app.route("/")
def index():
    import os
    # 실행 위치 기준으로 HTML 찾기
    base = os.path.abspath(os.path.dirname(__file__)) or os.getcwd()
    html_path = os.path.join(base, "auction_dashboard.html")
    if not os.path.exists(html_path):
        html_path = os.path.join(os.getcwd(), "auction_dashboard.html")
    if os.path.exists(html_path):
        with open(html_path, "r", encoding="utf-8") as f:
            return f.read(), 200, {"Content-Type": "text/html; charset=utf-8"}
    return jsonify({"service":"부동산 경매 배틀 심판 서버","status":"running","phase":G.get("phase",0)})

@app.route("/health")
def health():
    return jsonify({"service":"부동산 경매 배틀 심판 서버","status":"running","phase":G.get("phase",0)})

@app.route("/bot/status")
def api_bot_status():
    """
    봇 전용 전체 현황 API
    - 모든 팀의 현금, 보유아파트, 가치점수 공개
    - real_price는 숨김
    - 봇이 상대방 분석 및 전략 수립에 활용
    """
    if not G:
        return jsonify({"ok":False,"msg":"게임 미시작"})

    teams_info = {}
    for tid, t in G["teams"].items():
        teams_info[tid] = {
            "id": tid,
            "name": t["name"],
            "color": t["color"],
            "cash": t["cash"],
            "score": t["score"],
            "props_count": len(t["props"]),
            "props": [{
                "apt_name": p["apt_name"],
                "loc": p["loc"],
                "district": p["district"],
                "bid_price": p["bid_price"],     # 낙찰 입찰가 공개
                "phase": p["phase"],
                "item": p["item"],
                "monthly_rent": p["monthly_rent"],
                "total_rent_earned": p["total_rent_earned"],
                # real_price, score, 계수 등은 숨김
            } for p in t["props"]],
            "last_rent": t.get("last_rent", 0),
        }

    return jsonify({
        "ok": True,
        "phase": G.get("phase", 0),
        "item": G.get("item", 0),
        "current_month": month_label(),
        "status": G.get("status", ""),
        "phase_key": G.get("phase_key"),
        "active_dev_bonus": G.get("active_dev_bonus", False),
        "teams": teams_info,
        "recent_log": G.get("log", [])[-10:],  # 최근 10개 낙찰 기록
    })

@app.route("/bot/my_status/<team_id>")
def api_my_status(team_id):
    """
    봇 전용 내 팀 상세 현황 API
    - 내 팀의 모든 정보 (계수, 점수 포함)
    - 상대팀보다 더 자세한 정보 제공
    """
    if not G:
        return jsonify({"ok":False,"msg":"게임 미시작"})
    t = G["teams"].get(str(team_id))
    if not t:
        return jsonify({"ok":False,"msg":f"팀 {team_id} 없음"})

    return jsonify({
        "ok": True,
        "id": t["id"],
        "name": t["name"],
        "color": t["color"],
        "cash": t["cash"],
        "score": t["score"],
        "last_rent": t.get("last_rent", 0),
        "props": t["props"],  # 내 것은 score, 계수 전부 공개
        "history": t["history"],
        "phase": G.get("phase", 0),
        "item": G.get("item", 0),
        "current_month": month_label(),
        "phase_key": G.get("phase_key"),
        "active_dev_bonus": G.get("active_dev_bonus", False),
    })

@app.route("/status")
def api_status():
    if not G: return jsonify({"status":"lobby","initialized":False})
    teams_pub={}
    for tid,t in G["teams"].items():
        teams_pub[tid]={k:v for k,v in t.items()}
    return jsonify({
        "status":G["status"],"phase":G["phase"],"item":G["item"],
        "current_month":month_label(),
        "current_apt":{k:v for k,v in (G.get("current_apt") or {}).items() if k!="real_price"},
        "current_bids":G.get("current_bids",{}),"phase_key":G.get("phase_key"),
        "active_dev_bonus":G.get("active_dev_bonus",False),
        "teams":teams_pub,"log":G.get("log",[])[-30:],
        "snapshot_count":len(G.get("snapshots",[])),
        "risk_pending":G.get("risk_pending"),
    })

@app.route("/init", methods=["POST"])
def api_init():
    data=request.json or {}
    names=data.get("teams",[f"{i+1}팀" for i in range(9)])
    apts=copy.deepcopy(ALL_APTS); random.shuffle(apts)
    # 매물을 5 phase에 균등 배분 (12개 고정 아닌 실제 수에 맞게)
    per_phase = len(apts) // 5
    phases = []
    for i in range(5):
        start = i * per_phase
        end = start + per_phase if i < 4 else len(apts)
        phases.append(apts[start:end])
    # 각 phase 크기 출력
    print(f"[PHASES] {[len(p) for p in phases]}", flush=True)
    colors=random.sample(TEAM_COLORS,len(names)); keys=assign_keys()
    global G
    G={"status":"lobby","phase":0,"item":0,"phases":phases,"keys":keys,
       "active_dev_bonus":False,"current_apt":None,"current_bids":{},
       "phase_key":None,"risk_pending":None,"log":[],"snapshots":[],
       "teams":{str(i+1):{"id":str(i+1),"name":n,"color":colors[i],
                "cash":50.0,"props":[],"score":0.0,"history":[0.0],"last_rent":0.0}
                for i,n in enumerate(names)}}
    snap()
    print(f"[INIT] {len(names)}팀 초기화")
    return jsonify({"ok":True,"teams":[{"id":str(i+1),"name":n,"color":colors[i]} for i,n in enumerate(names)],"golden_keys":[GOLDEN_KEYS[k] for k in keys]})

@app.route("/next_phase", methods=["POST"])
def api_next_phase():
    if G.get("status") not in ["lobby","phase_end"]: return jsonify({"ok":False,"msg":"진행 중"})
    if G["phase"]>=5: return jsonify({"ok":False,"msg":"완료"})
    G["phase"]+=1; G["item"]=0; G["status"]="phase_start"; G["current_bids"]={}
    ki=G["keys"][G["phase"]-1]; G["phase_key"]=GOLDEN_KEYS[ki]
    if ki==6: G["active_dev_bonus"]=True
    snap()
    print(f"[PHASE] Phase {G['phase']} — {G['phase_key']['name']}", flush=True)
    return jsonify({"ok":True,"phase":G["phase"],"golden_key":G["phase_key"],"active_dev_bonus":G["active_dev_bonus"]})

@app.route("/get_building")
def api_get_building():
    """팀봇이 호출 — 다음 매물 정보 반환 (real_price 제외)"""
    if G.get("status") not in ["phase_start","item_result"]:
        return jsonify({"ok":False,"msg":"매물 공개 불가"})
    G["item"]+=1
    phase_apts = G["phases"][G["phase"]-1]
    phase_size = len(phase_apts)
    if G["item"] > phase_size:
        return jsonify({"ok":False,"msg":"매물 소진"})
    apt = phase_apts[G["item"]-1]
    G["current_apt"]=apt; G["current_bids"]={}; G["risk_pending"]=None; G["status"]="bidding"
    bonus=0.0
    if G["item"]==7:
        bonus=10.0
        for t in G["teams"].values(): t["cash"]=round(t["cash"]+bonus,2)
        print(f"[BONUS] 성과금 +10억", flush=True)
    snap()
    print(f"[ITEM] P{G['phase']}-{G['item']} {apt['name']}", flush=True)
    
    # 봇에게 제공하는 정보: CSV 원본 데이터만 (real_price 제외)
    bot_apt = {
        "id": apt["id"],
        "위치": apt.get("csv_위치", apt.get("loc","")),
        "건물면적": apt.get("csv_건물면적", f"{apt.get('area_sqm',0)}㎡"),
        "토지면적": apt.get("csv_토지면적", ""),
        "아파트년식": apt.get("csv_아파트년식", str(apt.get("year",""))),
        "감정가": apt.get("csv_감정가", f"{apt.get('감정가',0)}억원"),
    }
    
    return jsonify({"ok":True,"phase":G["phase"],"item":G["item"],"current_month":month_label(),
        "apt": bot_apt,
        "phase_key":G["phase_key"],"active_dev_bonus":G["active_dev_bonus"],"bonus":bonus})

@app.route("/put_bid", methods=["POST"])
def api_put_bid():
    """팀봇이 호출 — 입찰가 제출. Body: {"team_id":"1","price":7.5}"""
    if G.get("status")!="bidding": return jsonify({"ok":False,"msg":"입찰 기간 아님"})
    data=request.json or {}
    tid=str(data.get("team_id","")); price=float(data.get("price",0))
    team=G["teams"].get(tid)
    if not team: return jsonify({"ok":False,"msg":f"팀 {tid} 없음"})
    if price<0:  return jsonify({"ok":False,"msg":"0 이상 입력"})
    if price>team["cash"]: return jsonify({"ok":False,"msg":f"자금 부족 (보유:{team['cash']}억)"})
    G["current_bids"][tid]=round(price,3)
    print(f"[BID] {team['name']} {price}억", flush=True)
    return jsonify({"ok":True,"team":team["name"],"bid":price,"cash":team["cash"]})

@app.route("/close_bid", methods=["POST"])
def api_close_bid():
    """입찰 마감 — 낙찰자 결정, 점수 계산, 리스크 카드 적용"""
    if G.get("status")!="bidding": return jsonify({"ok":False,"msg":"입찰 중 아님"})
    bids=G["current_bids"]; apt=G["current_apt"]
    if not bids:
        G["status"]="item_result"
        return jsonify({"ok":True,"winner":None,"result":"유찰"})
    max_bid=max(bids.values())
    win_tid=random.choice([t for t,b in bids.items() if b==max_bid])
    wt=G["teams"][win_tid]; wt["cash"]=round(wt["cash"]-max_bid,3)
    ki=G["keys"][G["phase"]-1]
    pc=phase_coeff(apt,GOLDEN_KEYS[ki]["id"],G["active_dev_bonus"])
    tc=team_coeff(wt,apt,bids,max_bid)
    score=round(apt["real_price"]*pc*tc,3)
    risk=random.choice(RISK_CARDS)
    re=risk["effect"] if risk["type"]=="fixed" else round(max_bid*risk["effect"],3)
    wt["cash"]=round(wt["cash"]+re,3)
    wt["props"].append({"apt_id":apt["id"],"apt_name":apt["name"],"loc":apt["loc"],
        "district":apt.get("district",""),"bid_price":max_bid,"real_price":apt["real_price"],
        "phase":G["phase"],"item":G["item"],"phase_coeff":pc,"team_coeff":tc,
        "score":score,"monthly_rent":apt.get("월세",0),"total_rent_earned":0.0,
        "risk":risk,"risk_effect":re,
        "is_new":apt.get("is_new"),"is_old":apt.get("is_old"),
        "is_large":apt.get("is_large"),"is_small":apt.get("is_small"),
        "is_gangnam":apt.get("is_gangnam"),"is_seoul":apt.get("is_seoul"),
        "is_gyeonggi_se":apt.get("is_gyeonggi_se")})
    for t in G["teams"].values():
        rent=0.0
        for p in t["props"]:
            p["total_rent_earned"]=round(p["total_rent_earned"]+p["monthly_rent"],4)
            rent+=p["monthly_rent"]
        t["last_rent"]=round(rent,3); t["cash"]=round(t["cash"]+rent,3)
        t["score"]=round(sum(p["score"] for p in t["props"])+sum(p["total_rent_earned"] for p in t["props"]),3)
        t["history"].append(t["score"])
    G["log"].append({"phase":G["phase"],"item":G["item"],"month":month_label(),
        "apt":apt["name"],"winner":wt["name"],"bid":max_bid,"real_price":apt["real_price"],
        "score":score,"phase_coeff":pc,"team_coeff":tc,"risk":risk["name"],"risk_effect":re})
    G["status"]="item_result"; snap()
    print(f"[CLOSE] {wt['name']} {max_bid}억 → 점수{score} | {risk['name']} {re:+.2f}억", flush=True)
    return jsonify({"ok":True,"winner_id":win_tid,"winner_name":wt["name"],"bid":max_bid,
        "real_price":apt["real_price"],"phase_coeff":pc,"team_coeff":tc,"score":score,
        "risk":risk,"risk_effect":re,"all_bids":bids})

@app.route("/phase_end", methods=["POST"])
def api_phase_end():
    phase_size = len(G["phases"][G["phase"]-1]) if G.get("phase") and G.get("phases") else 12
    if G.get("item",0) < phase_size:
        return jsonify({"ok":False,"msg":f"매물 {G.get('item',0)}/{phase_size}"})
    G["status"]="phase_end" if G["phase"]<5 else "finished"; snap()
    ranking=sorted(G["teams"].values(),key=lambda t:t["score"],reverse=True)
    print(f"[END] Phase {G['phase']} | 1위:{ranking[0]['name']} {ranking[0]['score']}점", flush=True)
    return jsonify({"ok":True,"phase":G["phase"],"status":G["status"],
        "ranking":[{"rank":i+1,"name":t["name"],"score":t["score"],"cash":t["cash"],"color":t["color"]} for i,t in enumerate(ranking)]})

@app.route("/snapshots")
def api_snapshots():
    return jsonify([{"idx":i,"phase":s.get("phase",0),"item":s.get("item",0),
        "status":s.get("status",""),"saved_at":s.get("_at","")} for i,s in enumerate(G.get("snapshots",[]))])

@app.route("/rollback/<int:idx>", methods=["POST"])
def api_rollback(idx):
    snaps=G.get("snapshots",[])
    if idx<0 or idx>=len(snaps): return jsonify({"ok":False,"msg":"인덱스 오류"})
    s=copy.deepcopy(snaps[idx]); s.pop("_at",None)
    G.update(s); G["snapshots"]=snaps
    print(f"[ROLLBACK] → P{s.get('phase',0, flush=True)}-{s.get('item',0)}")
    return jsonify({"ok":True,"msg":f"P{s.get('phase',0)}-{s.get('item',0)} 복원"})

@app.route("/final_result")
def api_final():
    if not G: return jsonify({"ok":False})
    ranking=sorted(G["teams"].values(),key=lambda t:t["score"],reverse=True)
    return jsonify({"ok":True,"ranking":[{"rank":i+1,"name":t["name"],"color":t["color"],
        "score":t["score"],"cash":t["cash"],"props":t["props"]} for i,t in enumerate(ranking)]})

if __name__=="__main__":
    import os
    os.environ["PYTHONUNBUFFERED"] = "1"
    print("="*50, flush=True)
    print("  [SERVER] 부동산 경매 배틀 심판 서버", flush=True)
    print("  [URL] http://0.0.0.0:5001", flush=True)
    print(f"  [DATA] 매물 {len(ALL_APTS)}개 로드", flush=True)
    print("="*50, flush=True)
    port = int(os.environ.get("PORT", 5001))
    app.run(host="0.0.0.0",port=port,debug=False)
