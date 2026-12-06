import csv
import os
import time
import re
from datetime import datetime, timedelta
from curl_cffi import requests as curl_requests

# ================= 配置区 =================
LEAGUE_NAME = "Forbidden Rites" 
BASE_URL = "https://poe.ninja/poe2/api/economy"

# 所有分类统一走 exchange 端点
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

# 📖 PoE2 物品翻译字典 (完全基于你提供的 API 名称)
NAME_MAPPING = {
    # 基础/完整英文名称
    "Exalted Orb": "崇高石",
    "Chaos Orb": "混沌石",
    "Divine Orb": "神圣石",
    
    # API 返回的简写或连字符名称
    "vaal": "瓦尔宝珠",
    "scrap": "护甲片",
    "alch": "点金石",
    "greater-chaos-orb": "高级混沌石",
    "annul": "剥离石",
    "aug": "增幅石",
    "gcp": "宝石匠的棱镜",
    "wisdom": "知识卷轴",
    "greater-exalted-orb": "高级崇高法球",
    "etcher": "奥术师的铭刻",
    "transmute": "蜕变石",
    "perfect-orb-of-augmentation": "完美增幅石",
    "greater-orb-of-transmutation": "高级蜕变石",
    "regal": "富豪石",
    "greater-orb-of-augmentation": "高级增幅石",
    "whetstone": "磨刀石",
    "chance": "机会石",
    "perfect-jewellers-orb": "完美工匠石",
    "perfect-orb-of-transmutation": "完美蜕变石",
    "perfect-exalted-orb": "完美崇高法球",
    "artificers": "巧匠石",
    "perfect-chaos-orb": "完美混沌石",
    "fracturing-orb": "破溃宝珠",
    "perfect-regal-orb": "完美富豪法球",
    "vaal-armourers-infuser": "瓦尔护甲师注能装置",
    "bauble": "玻璃弹珠",
    "greater-regal-orb": "高级富豪法球",
    "architects-orb": "建筑师宝珠",
    "greater-jewellers-orb": "高等工匠石",
    "cryptic-key": "神秘的钥匙",
    "vaal-blacksmiths-infuser": "瓦尔铁匠注能装置",
    "vaal-cultivation-orb": "瓦尔培育宝珠",
    "crystallised-corruption": "结晶腐化",
    "vaal-catalysing-infuser": "瓦尔催化注能装置",
    "core-destabiliser": "核心失稳装置",
    "vaal-arcanists-infuser": "瓦尔秘术师注能装置",
    "ancient-infuser": "远古注能装置",
    "lesser-jewellers-orb": "低等工匠石",
    "orb-of-extraction": "萃取石",
    "hinekoras-lock": "辛格拉的发辫",
    "vaal-siphoner": "瓦尔虹吸者",
    "mirror": "卡兰德的魔镜",
    "yaomacs-orb-of-sacrifice": "约马克之献祭宝珠",
    "kopecs-orb-of-sacrifice": "科佩克之献祭宝珠",
    "yuguls-orb-of-sacrifice": "尤格尔之献祭宝珠",
    "chance-shard": "机会石碎片",
    "artificers-shard": "巧匠石碎片",
    "kamasas-orb-of-sacrifice": "卡马萨之献祭宝珠",

    # ================= 碎片 (Fragments) =================
    "simulacrum-splinter": "梦魇拟像裂片",
    "call-of-the-shadows": "灵唤影域",
    "ravens-reflection": "渡鸦之映",
    "simulacrum": "梦魇拟像",
    "kulemaks-invitation": "库勒马克之邀",
    "ancient-crisis-fragment": "远古危机碎片",
    "weathered-crisis-fragment": "风蚀危机碎片",
    "cowardly-fate": "懦弱的命运",
    "victorious-fate": "胜利的命运",
    "deadly-fate": "危难的命运",
    "faded-crisis-fragment": "褪色危机碎片",
    "twilight-reliquary-key": "暮光圣物厅钥匙",
    "origin-spark": "起源火花",
    "origin-cradle": "起源摇篮",
    "breachlord-sac": "裂隙领主圣器",
    "origin-core": "起源核心",
    "the-triskelion-reforged": "再铸三曲",
    "shattered-triskelion": "破碎三曲",
    "azmeri-reliquary-key": "阿兹莫里圣物厅钥匙",
    "tangmazus-reliquary-key": "唐玛祖的圣物厅钥匙",
    "ritualistic-reliquary-key": "仪式的圣物厅钥匙",
    "the-arbiters-reliquary-key": "仲裁官的圣物厅钥匙",
    "the-trialmasters-reliquary-key": "试炼使者的圣物厅钥匙",
    "xeshts-reliquary-key": "薛斯的圣物厅钥匙",
    "olroths-reliquary-key": "欧罗什的圣物厅钥匙",

    # ================= 深渊骨骸 (Abyssal Bones) =================
    "ancient-collarbone": "远古锁骨",
    "preserved-collarbone": "遗存锁骨",
    "ancient-jawbone": "远古颚骨",
    "preserved-jawbone": "遗存颚骨",
    "preserved-cranium": "遗存头骨",
    "ancient-rib": "远古肋骨",
    "preserved-rib": "遗存肋骨",
    "altered-collarbone": "变形锁骨",
    "tecrods-gaze": "特克罗的凝视",
    "gnawed-jawbone": "啃噬颚骨",
    "gnawed-rib": "啃噬肋骨",
    "amanamus-gaze": "埃曼纳姆的凝视",
    "kurgals-gaze": "古加尔的凝视",
    "gnawed-collarbone": "啃噬锁骨",
    "ulamans-gaze": "乌拉曼的凝视",

    # ================= 未切割宝石 (UncutGems) =================
    # Uncut Skill Gem（未切割的技能宝石）
    "uncut-skill-gem-1": "未切割的技能宝石（等级 1）",
    "uncut-skill-gem-2": "未切割的技能宝石（等级 2）",
    "uncut-skill-gem-3": "未切割的技能宝石（等级 3）",
    "uncut-skill-gem-4": "未切割的技能宝石（等级 4）",
    "uncut-skill-gem-5": "未切割的技能宝石（等级 5）",
    "uncut-skill-gem-6": "未切割的技能宝石（等级 6）",
    "uncut-skill-gem-7": "未切割的技能宝石（等级 7）",
    "uncut-skill-gem-8": "未切割的技能宝石（等级 8）",
    "uncut-skill-gem-9": "未切割的技能宝石（等级 9）",
    "uncut-skill-gem-10": "未切割的技能宝石（等级 10）",
    "uncut-skill-gem-11": "未切割的技能宝石（等级 11）",
    "uncut-skill-gem-12": "未切割的技能宝石（等级 12）",
    "uncut-skill-gem-13": "未切割的技能宝石（等级 13）",
    "uncut-skill-gem-14": "未切割的技能宝石（等级 14）",
    "uncut-skill-gem-15": "未切割的技能宝石（等级 15）",
    "uncut-skill-gem-16": "未切割的技能宝石（等级 16）",
    "uncut-skill-gem-17": "未切割的技能宝石（等级 17）",
    "uncut-skill-gem-18": "未切割的技能宝石（等级 18）",
    "uncut-skill-gem-19": "未切割的技能宝石（等级 19）",
    "uncut-skill-gem-20": "未切割的技能宝石（等级 20）",

    # Uncut Spirit Gem（未切割的精魂宝石）
    "uncut-spirit-gem-1": "未切割的精魂宝石（等级 1）",
    "uncut-spirit-gem-2": "未切割的精魂宝石（等级 2）",
    "uncut-spirit-gem-3": "未切割的精魂宝石（等级 3）",
    "uncut-spirit-gem-4": "未切割的精魂宝石（等级 4）",
    "uncut-spirit-gem-5": "未切割的精魂宝石（等级 5）",
    "uncut-spirit-gem-6": "未切割的精魂宝石（等级 6）",
    "uncut-spirit-gem-7": "未切割的精魂宝石（等级 7）",
    "uncut-spirit-gem-8": "未切割的精魂宝石（等级 8）",
    "uncut-spirit-gem-9": "未切割的精魂宝石（等级 9）",
    "uncut-spirit-gem-10": "未切割的精魂宝石（等级 10）",
    "uncut-spirit-gem-11": "未切割的精魂宝石（等级 11）",
    "uncut-spirit-gem-12": "未切割的精魂宝石（等级 12）",
    "uncut-spirit-gem-13": "未切割的精魂宝石（等级 13）",
    "uncut-spirit-gem-14": "未切割的精魂宝石（等级 14）",
    "uncut-spirit-gem-15": "未切割的精魂宝石（等级 15）",
    "uncut-spirit-gem-16": "未切割的精魂宝石（等级 16）",
    "uncut-spirit-gem-17": "未切割的精魂宝石（等级 17）",
    "uncut-spirit-gem-18": "未切割的精魂宝石（等级 18）",
    "uncut-spirit-gem-19": "未切割的精魂宝石（等级 19）",
    "uncut-spirit-gem-20": "未切割的精魂宝石（等级 20）",

    # Uncut Support Gem（未切割的辅助宝石）
    "uncut-support-gem-1": "未切割的辅助宝石（等级 1）",
    "uncut-support-gem-2": "未切割的辅助宝石（等级 2）",
    "uncut-support-gem-3": "未切割的辅助宝石（等级 3）",
    "uncut-support-gem-4": "未切割的辅助宝石（等级 4）",
    "uncut-support-gem-5": "未切割的辅助宝石（等级 5）",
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
        # 💡 核心逻辑：获取原始名称并翻译
        raw_name = id_to_name.get(item_id) or line.get("name") or line.get("currencyTypeName") or item_id
        if not raw_name: continue
            
        # 翻译（如果没有匹配到，就保留原名）
        en_name = NAME_MAPPING.get(raw_name, raw_name)
            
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
        
    # 写入历史记录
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
