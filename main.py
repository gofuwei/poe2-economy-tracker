import csv
import os
import time
import re
from datetime import datetime, timedelta
from curl_cffi import requests as curl_requests

# ================= 配置区 =================
LEAGUE_NAME = "Forbidden Rites" 
BASE_URL = "https://poe.ninja/poe2/api/economy"

# 区分 exchange 端点和 stash 端点
CATEGORIES = {
    # 通货走 exchange
    "通货": {"endpoint": "exchange/current/overview", "type": "Currency"},
    
    # 其他物品大概率走 stash 端点 (type 名字是根据截图推测的，如果不准它会返回空，但至少地址是对的)
    "碎片": {"endpoint": "stash/current/item/overview", "type": "Fragment"},
    "深渊骨骸": {"endpoint": "stash/current/item/overview", "type": "AbyssalBone"},
    "未切割宝石": {"endpoint": "stash/current/item/overview", "type": "UncutGem"},
    "血脉辅助宝石": {"endpoint": "stash/current/item/overview", "type": "LineageGem"},
    "精华": {"endpoint": "stash/current/item/overview", "type": "Essence"},
    "灵核": {"endpoint": "stash/current/item/overview", "type": "SoulCore"},
    "雕像": {"endpoint": "stash/current/item/overview", "type": "Idol"},
    "符文": {"endpoint": "stash/current/item/overview", "type": "Rune"},
    "预兆": {"endpoint": "stash/current/item/overview", "type": "Omen"},
    "先祖秘藏": {"endpoint": "stash/current/item/overview", "type": "Expedition"},
    "液化情感": {"endpoint": "stash/current/item/overview", "type": "LiquidEmotion"},
    "催化剂": {"endpoint": "stash/current/item/overview", "type": "Catalyst"},
    "维金": {"endpoint": "stash/current/item/overview", "type": "Verisium"}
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

def fetch_category(league_id, cat_info):
    url = f"{BASE_URL}/{cat_info['endpoint']}?league={league_id}&type={cat_info['type']}"
    print(f"请求地址: {url}")
    
    max_retries = 3 # 重试次数改小一点，避免网络抽风时卡太久
    for attempt in range(max_retries):
        try:
            time.sleep(1.5)
            resp = curl_requests.get(url, impersonate="chrome", timeout=30)
            if resp.status_code == 200:
                data = resp.json()
                if data and data.get("lines"):
                    print(f"  └─> 抓取成功！")
                    return data
                else:
                    # 打印返回的前200个字符，方便排查是不是 JSON 结构变了
                    print(f"  └─> 返回 200 但数据为空，响应内容片段: {resp.text[:200]}")
                    return None
            else:
                print(f"  └─> 第 {attempt+1}/{max_retries} 次尝试：状态码 {resp.status_code}，重试中...")
        except Exception as e:
            print(f"  └─> 第 {attempt+1}/{max_retries} 次尝试：异常 {e}，重试中...")
            
        wait_time = 5 * (attempt + 1)
        print(f"  └─> 等待 {wait_time} 秒后重试...")
        time.sleep(wait_time)
        
    print(f"  └─> 严重警告：{cat_info['type']} 抓取失败，跳过该分类！")
    return None

def process_and_report(data, category_name, timestamp):
    if not data:
        return
        
    os.makedirs("data", exist_ok=True)
    latest_file = f"data/{category_name}_最新.csv"
    history_file = "data/历史数据.csv"
    header = ["时间", "物品名称(英文)", "单价(原值)", "标准交易量", "每小时估算成交件数"]
    
    rows = []
    lines = data.get("lines", [])
    if not lines:
        return

    # 获取核心物品名称映射
    id_to_name = {}
    if "core" in data:
        id_to_name = {item["id"]: item["name"] for item in data["core"].get("items", [])}
    
    for line in lines:
        item_id = line.get("id")
        en_name = id_to_name.get(item_id) or line.get("name") or line.get("currencyTypeName") or item_id
        
        if not en_name: 
            continue
            
        # PoE2 的物价可能在 primaryValue 或者 chaosValue
        price = line.get("primaryValue", 0) or line.get("chaosValue") or 0
        volume = line.get("volumePrimaryValue", 0) or line.get("count") or line.get("volume") or 0
        
        if price > 0:
            est_trades = int(volume / price)
            rows.append([timestamp, en_name, round(price, 4), volume, est_trades])

    if not rows: return

    # 1. 最新快照 (覆盖)
    rows.sort(key=lambda x: x[4], reverse=True)
    with open(latest_file, "w", newline="", encoding="utf-8-sig") as f:
        writer = csv.writer(f)
        writer.writerow(header)
        writer.writerows(rows)
        
    # 2. 历史记录 (追加)
    file_exists = os.path.exists(history_file)
    with open(history_file, "a", newline="", encoding="utf-8-sig") as f:
        writer = csv.writer(f)
        if not file_exists:
            writer.writerow(["timestamp", "category", "name", "price", "volume", "est_trades"])
        for r in rows:
            writer.writerow([timestamp, category_name, r[1], r[2], r[3], r[4]])
            
    print(f"  └─> {category_name} 生成成功，共 {len(rows)} 条数据。")

def main():
    timestamp = (datetime.utcnow() + timedelta(hours=8)).strftime("%Y-%m-%d %H:%M:%S")
    
    league_id = get_league_id(LEAGUE_NAME)
    print(f"当前 PoE2 赛季 [{league_id}]")
    
    has_data = False
    
    for cat_name, cat_info in CATEGORIES.items():
        print(f"正在抓取: {cat_name}...")
        data = fetch_category(league_id, cat_info)
        if data:
            has_data = True
            process_and_report(data, cat_name, timestamp)
            
    if not has_data:
        print("致命错误：本次没有抓取到任何数据！")
        raise Exception("Failed to fetch any data.")
    else:
        print("所有任务完成！")

if __name__ == "__main__":
    main()
