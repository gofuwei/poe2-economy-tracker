import csv
import os
import time
import re
from datetime import datetime, timedelta
from curl_cffi import requests as curl_requests

# ================= 配置区 =================
LEAGUE_NAME = "Forbidden Rites" 
BASE_URL = "https://poe.ninja/poe2/api/economy"

CATEGORIES = {
    "通货": {"type": "Currency"},
    "碎片": {"type": "Fragments"},          
    "深渊骨骸": {"type": "Abyss"},          
    "未切割宝石": {"type": "UncutGems"},    
    "血脉辅助宝石": {"type": "LineageSupportGems"}, 
    "精华": {"type": "Essences"},           
    "灵核": {"type": "SoulCores"},          
    "雕像": {"type": "Idols"},              
    "符文": {"type": "Runes"},              
    "预兆": {"type": "Ritual"},             
    "先祖秘藏": {"type": "Expedition"},     
    "液化情感": {"type": "Delirium"},       
    "催化剂": {"type": "Breach"},           
    "维金": {"type": "Verisium"}            
}

def get_league_id(target_name):
    url = f"{BASE_URL}/leagues"
    for attempt in range(3):
        try:
            resp = curl_requests.get(url, impersonate="chrome", timeout=30)
            if resp.status_code == 200:
                leagues = resp.json()
                for lg in leagues:
                    if lg.get("name") == target_name:
                        return lg["id"]
                return leagues[0]["id"]
        except Exception:
            time.sleep(3)
    return target_name

def get_rates(league_id):
    url = f"{BASE_URL}/exchange/current/overview?league={league_id}&type=Currency"
    rates = {"Divine Orb": 1.0, "Chaos Orb": 0.08, "Exalted Orb": 0.002}
    try:
        resp = curl_requests.get(url, impersonate="chrome", timeout=30)
        if resp.status_code == 200:
            data = resp.json()
            id_to_name = {item["id"]: item["name"] for item in data.get("core", {}).get("items", [])}
            for line in data.get("lines", []):
                item_id = line.get("id")
                name = id_to_name.get(item_id)
                if name in rates:
                    rates[name] = line.get("primaryValue", rates[name])
    except Exception as e:
        print(f"获取汇率失败: {e}")
    return rates

def fetch_category(league_id, type_name):
    url = f"{BASE_URL}/exchange/current/overview?league={league_id}&type={type_name}"
    print(f"请求地址: {url}")
    for attempt in range(3):
        try:
            time.sleep(1.5)
            resp = curl_requests.get(url, impersonate="chrome", timeout=30)
            if resp.status_code == 200:
                data = resp.json()
                if data and data.get("lines"):
                    print(f"  └─> 抓取成功！")
                    return data
                else:
                    print(f"  └─> 返回 200 但数据为空，跳过。")
                    return None
            else:
                print(f"  └─> 状态码 {resp.status_code}，重试中...")
        except Exception as e:
            print(f"  └─> 异常 {e}，重试中...")
        time.sleep(5)
    return None

def process_and_report(data, category_name, timestamp, rates):
    if not data:
        return
        
    os.makedirs("data", exist_ok=True)
    latest_file = f"data/{category_name}_最新.csv"
    history_file = "data/历史数据.csv"
    
    header = [
        "时间", "物品ID", "物品名称", "分类", 
        "价格(神圣石)", "价格(混沌石)", "价格(主要交易货币)", "成交量(标准/神圣石)", 
        "主要交易货币", "1神圣石折算主要货币数", "每小时估算成交件数"
    ]
    
    rows = []
    lines = data.get("lines", [])
    if not lines:
        return

    id_to_name = {}
    if "core" in data:
        id_to_name = {item["id"]: item["name"] for item in data["core"].get("items", [])}
    
    chaos_rate = rates.get("Chaos Orb", 0.08)
    exalted_rate = rates.get("Exalted Orb", 0.002)
    
    for line in lines:
        item_id = line.get("id")
        en_name = id_to_name.get(item_id) or line.get("name") or line.get("currencyTypeName") or item_id
        if not en_name: continue
            
        price_div = line.get("primaryValue", 0) or line.get("chaosValue") or 0
        vol_div = line.get("volumePrimaryValue", 0) or line.get("count") or line.get("volume") or 0
        
        if price_div > 0:
            price_chaos = price_div / chaos_rate if chaos_rate > 0 else 0
            
            # 判断主要交易货币
            primary_currency = "Divine Orb"
            if price_div < 1 and price_chaos > 10:
                primary_currency = "Chaos Orb"
            elif price_div < 0.05: 
                primary_currency = "Exalted Orb"
                
            # 换算主要交易货币的单价
            if primary_currency == "Divine Orb":
                div_to_primary_rate = 1.0
                price_primary = price_div
            elif primary_currency == "Chaos Orb":
                div_to_primary_rate = 1.0 / chaos_rate if chaos_rate > 0 else 0
                price_primary = price_chaos
            else:
                div_to_primary_rate = 1.0 / exalted_rate if exalted_rate > 0 else 0
                price_primary = price_div * div_to_primary_rate
                
            est_trades = int(vol_div / price_div)
            
            rows.append([
                timestamp, item_id, en_name, category_name,
                round(price_div, 4), round(price_chaos, 2), round(price_primary, 2), round(vol_div, 2),
                primary_currency, round(div_to_primary_rate, 2), est_trades
            ])

    if not rows: return
    rows.sort(key=lambda x: x[10], reverse=True)
    
    # 写入最新快照
    with open(latest_file, "w", newline="", encoding="utf-8-sig") as f:
        writer = csv.writer(f)
        writer.writerow(header)
        writer.writerows(rows)
        
    # 写入历史记录 (追加了 primary_currency 和 price_primary)
    history_header = ["timestamp", "category", "id", "name", "price_div", "price_primary", "primary_currency", "volume_div", "est_trades"]
    file_exists = os.path.exists(history_file)
    with open(history_file, "a", newline="", encoding="utf-8-sig") as f:
        writer = csv.writer(f)
        if not file_exists:
            writer.writerow(history_header)
        for r in rows:
            writer.writerow([r[0], r[3], r[1], r[2], r[4], r[6], r[8], r[7], r[10]])
            
    print(f"  └─> {category_name} 生成成功，共 {len(rows)} 条数据。")

def main():
    timestamp = (datetime.utcnow() + timedelta(hours=8)).strftime("%Y-%m-%d %H:%M:%S")
    league_id = get_league_id(LEAGUE_NAME)
    print(f"当前 PoE2 赛季 [{league_id}]")
    
    rates = get_rates(league_id)
    print(f"当前汇率: 1神圣石 = {1/rates['Chaos Orb']:.2f} 混沌石 = {1/rates['Exalted Orb']:.0f} 崇高石")
    
    has_data = False
    for cat_name, cat_info in CATEGORIES.items():
        print(f"正在抓取: {cat_name}...")
        data = fetch_category(league_id, cat_info["type"])
        if data:
            has_data = True
            process_and_report(data, cat_name, timestamp, rates)
            
    if not has_data:
        raise Exception("Failed to fetch any data.")
    else:
        print("所有任务完成！")

if __name__ == "__main__":
    main()
