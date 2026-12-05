import csv
import os
import time
import re
from datetime import datetime, timedelta
from curl_cffi import requests as curl_requests

# ================= 配置区 =================
LEAGUE_NAME = "Forbidden Rites" 
BASE_URL = "https://poe.ninja/poe2/api/economy"

# 所有分类统一走 exchange 端点，参数名已修正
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
    """获取核心货币的换算汇率（以神圣石为基准 1.0）"""
    url = f"{BASE_URL}/exchange/current/overview?league={league_id}&type=Currency"
    rates = {"Divine Orb": 1.0, "Chaos Orb": 0.08, "Exalted Orb": 0.002} # 兜底默认值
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
    
    # 💡 根据你的截图1，重写表头
    header = [
        "时间", "物品ID", "物品名称", "分类", 
        "价格(神圣石)", "价格(混沌石)", "成交量(标准/神圣石)", 
        "主要交易货币", "主要货币->神圣石折算", "每小时估算成交件数"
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
        
        if not en_name: 
            continue
            
        # API 返回的 primaryValue 默认是以神圣石 (Divine) 为基准
        price_div = line.get("primaryValue", 0) or line.get("chaosValue") or 0
        vol_div = line.get("volumePrimaryValue", 0) or line.get("count") or line.get("volume") or 0
        
        if price_div > 0:
            # 1. 换算为混沌石单价
            price_chaos = price_div / chaos_rate if chaos_rate > 0 else 0
            
            # 2. 判断主要交易货币 (如果价格小于 1 神圣石，且大于 10 混沌石，大概率是混沌石交易。否则是神圣石)
            primary_currency = "Divine Orb"
            if price_div < 1 and price_chaos > 10:
                primary_currency = "Chaos Orb"
            elif price_div < 0.05: # 极其便宜的可能用崇高石
                primary_currency = "Exalted Orb"
                
            # 3. 主要货币 -> 神圣石折算
            if primary_currency == "Divine Orb":
                conversion_rate = 1.0
            elif primary_currency == "Chaos Orb":
                conversion_rate = chaos_rate
            else:
                conversion_rate = exalted_rate
                
            # 4. 计算件数
            est_trades = int(vol_div / price_div)
            
            rows.append([
                timestamp, item_id, en_name, category_name,
                round(price_div, 4), round(price_chaos, 2), round(vol_div, 2),
                primary_currency, round(conversion_rate, 4), est_trades
            ])

    if not rows: return

    # 按成交量降序排序
    rows.sort(key=lambda x: x[9], reverse=True)
    
    # 写入最新快照
    with open(latest_file, "w", newline="", encoding="utf-8-sig") as f:
        writer = csv.writer(f)
        writer.writerow(header)
        writer.writerows(rows)
        
    # 写入历史记录 (隐藏掉一些不必要的列，保留核心用于看板)
    history_header = ["timestamp", "category", "id", "name", "price_div", "volume_div", "est_trades"]
    file_exists = os.path.exists(history_file)
    with open(history_file, "a", newline="", encoding="utf-8-sig") as f:
        writer = csv.writer(f)
        if not file_exists:
            writer.writerow(history_header)
        for r in rows:
            writer.writerow([r[0], r[3], r[1], r[2], r[4], r[6], r[9]])
            
    print(f"  └─> {category_name} 生成成功，共 {len(rows)} 条数据。")

def main():
    # 💡 获取北京时间
    timestamp = (datetime.utcnow() + timedelta(hours=8)).strftime("%Y-%m-%d %H:%M:%S")
    
    league_id = get_league_id(LEAGUE_NAME)
    print(f"当前 PoE2 赛季 [{league_id}]")
    
    # 获取最新核心货币汇率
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
