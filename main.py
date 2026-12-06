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
    
    # ================= 精华 (Essences) =================
    "essence-of-the-abyss": "精华深渊",
    "essence-of-the-breach": "精华裂隙",
    "perfect-essence-of-enhancement": "完美强化精华",
    "perfect-essence-of-opulence": "完美丰裕精华",
    "perfect-essence-of-grounding": "完美接地精华",
    "essence-of-horror": "极恐精华",
    "greater-essence-of-opulence": "强效丰裕精华",
    "perfect-essence-of-battle": "完美激战精华",
    "perfect-essence-of-haste": "完美急速精华",
    "perfect-essence-of-the-infinite": "完美永恒精华",
    "essence-of-hysteria": "浮夸精华",
    "greater-essence-of-abrasion": "强效磨蚀精华",
    "greater-essence-of-command": "强效命令精华",
    "greater-essence-of-insulation": "强效绝缘精华",
    "perfect-essence-of-alacrity": "完美迅捷精华",
    "greater-essence-of-enhancement": "强效增强精华",
    "greater-essence-of-grounding": "强效接地精华",
    "perfect-essence-of-electricity": "完美电光精华",
    "greater-essence-of-seeking": "强效寻觅精华",
    "greater-essence-of-thawing": "强效熔解精华",
    "greater-essence-of-the-infinite": "强效永恒精华",
    "essence-of-delirium": "谵妄精华",
    "greater-essence-of-ruin": "强效摧灭精华",
    "perfect-essence-of-abrasion": "完美磨蚀精华",
    "essence-of-abrasion": "磨蚀精华",
    "greater-essence-of-haste": "强效急速精华",
    "perfect-essence-of-sorcery": "完美魔法精华",
    "greater-essence-of-sorcery": "强效魔法精华",
    "greater-essence-of-the-body": "强效身躯精华",
    "perfect-essence-of-the-mind": "完美心灵精华",
    "greater-essence-of-alacrity": "强效迅捷精华",
    "perfect-essence-of-command": "完美命令精华",
    "perfect-essence-of-ruin": "完美摧灭精华",
    "perfect-essence-of-the-body": "完美身躯精华",
    "essence-of-electricity": "电光精华",
    "essence-of-enhancement": "强化精华",
    "lesser-essence-of-alacrity": "次级迅捷精华",
    "essence-of-command": "精华命令",
    "essence-of-grounding": "接地精华",
    "essence-of-haste": "急速精华",
    "essence-of-insanity": "错乱精华",
    "essence-of-insulation": "绝缘精华",
    "essence-of-seeking": "寻觅精华",
    "essence-of-sorcery": "魔法精华",
    "essence-of-thawing": "熔解精华",
    "greater-essence-of-flames": "强效火焰精华",
    "greater-essence-of-ice": "强效冰霜精华",
    "greater-essence-of-electricity": "强效电光精华",
    "lesser-essence-of-abrasion": "次级磨蚀精华",
    "lesser-essence-of-electricity": "次级电光精华",
    "lesser-essence-of-enhancement": "次级强化精华",
    "lesser-essence-of-haste": "次级急速精华",
    "lesser-essence-of-ice": "次级冰霜精华",
    "lesser-essence-of-insulation": "次级绝缘精华",
    "lesser-essence-of-seeking": "次级寻觅精华",
    "lesser-essence-of-sorcery": "次级魔法精华",
    "lesser-essence-of-thawing": "次级熔解精华",
    "lesser-essence-of-the-body": "次级身躯精华",
    "perfect-essence-of-flames": "完美烈焰精华",
    "perfect-essence-of-ice": "完美冰霜精华",
    "perfect-essence-of-insulation": "完美绝缘精华",
    "perfect-essence-of-seeking": "完美寻觅精华",
    "perfect-essence-of-thawing": "完美熔解精华",
    "essence-of-ice": "冰霜精华",


    # ================= 血脉辅助宝石 (LineageSupportGems) =================
    "rakiatas-flow": "拉其塔之流",
    "diallas-desire": "达拉的渴望",
    "khatals-rejuvenation": "卡哈塔的复苏",
    "ailiths-chimes": "艾利丝钟琴",
    "atziris-communion": "阿兹里的圣礼",
    "garukhans-resolve": "格鲁坎的决心",
    "uruks-smelting": "厄罗克的熔炼术",
    "voranas-siege": "沃拉娜的围城",
    "ahns-citadel": "汉恩的城塞",
    "ataluis-bloodletting": "阿图鲁伊的放血术",
    "siones-temper": "西奥妮的怒火",
    "amanamus-tithe": "阿曼娜姆的奉纳",
    "rigwalds-ferocity": "瑞佛的凶猛",
    "her-declaration": "她的宣言",
    "kaoms-madness": "冈姆的疯狂",
    "uhtreds-augury": "乌崔德的占卜",
    "uhtreds-omen": "乌崔德的预兆",
    "breachlords-amalgam": "裂隙领主的融合体",
    "brutus-brain": "布鲁特斯之脑",
    "dominus-grasp": "神主之握",
    "kurgals-leash": "古加尔的缰绳",
    "olroths-conviction": "欧罗什的信念",
    "tecrods-revenge": "特克罗的复仇",
    "uhtreds-constellation": "乌崔德的星图",
    "breachlords-rift": "裂隙领主的分歧",
    "cathas-brilliance": "卡莎的光辉",
    "arbiters-ignition": "仲裁官的点燃",
    "medveds-felling": "梅德维德的砍伐",
    "oisins-oath": "奥辛之誓",
    "romiras-requital": "罗米拉的报复",
    "tangmazus-thurible": "唐玛祖的香炉",
    "vilentas-propulsion": "薇伦塔之推进",
    "uul-netols-embrace": "乌尔尼多的拥抱",
    "xophs-pyre": "索伏的燃焰蓝玉戒指",
    "zerphis-infamy": "泽佛伊的恶名",
    "doedres-undoing": "德瑞的毁灭",
    "eshs-radiance": "艾许的光辉",
    "helbryms-hide": "赫尔布林的隐瞒",
    "mórrigans-insight": "莫丽根的洞察",
    "arbiters-reach": "执政官之握",
    "arjuns-medal": "阿尔琼的勋章",
    "atziris-impatience": "阿兹里的焦躁",
    "arakaalis-lust": "阿拉卡力的欲望",
    "bhatairs-vengeance": "巴蒂尔的复仇",
    "daressos-passion": "德瑞索的热情",
    "eshs-prowess": "艾许的骁勇",
    "guatelitzis-ablation": "瓜铁雷兹的消融",
    "kalisas-crescendo": "卡莉莎的强音",
    "morganas-tempest": "莫甘娜的暴风",
    "paquates-pact": "帕夸特的契约",
    "rathas-assault": "拉莎的突袭",
    "tasalios-rhythm": "塔萨里奥的律动",
    "tuls-avalanche": "托沃的雪崩",
    "varashtas-blessing": "瓦拉煞的祝福",
    "zarokhs-revolt": "扎洛卡的反叛",
    "atziris-allure": "阿兹里的魅惑",
    "ixchels-torment": "伊克切尔的折磨",
    "seraphs-heart": "炽天使之心",
    "uhtreds-exodus": "乌崔德的出走",
    "uhtreds-rite": "乌崔德仪式",
    "einhars-beastrite": "伊恩哈尔的魔物仪式",
    "eonyrs-thunder": "伊欧涅的雷霆",
    "kulemaks-dominion": "库勒马克的统治",
    "olroths-hubris": "欧罗什的傲慢",
    "vruuns-aftermath": "弗伦的余波",
    "hayoxis-fulmination": "海幽夏的诛罚",
    "styrns-ferocity": "斯泰恩的凶残",
    "styrns-mountain": "斯泰恩的山岳",
    "tacatis-ire": "塔卡提之怒",
    "tawhoas-tending": "塔赫亚的照料",
    "tricksters-shard": "欺诈者碎片",
    "tuls-stillness": "托沃的寂静",
    "vruuns-inevitability": "弗伦的必然",
    "xibaquas-rending": "夏巴夸亚的撕裂",
    "zarokhs-refrain": "扎洛卡的克制",

    # ================= 雕像 (Idols) =================
    "fox-idol": "狐狸雕像",
    "primate-idol": "狂猿雕像",
    "idol-of-sirrius": "西里乌斯之雕像",
    "rabbit-idol": "狡兔雕像",
    "idol-of-ralakesh": "拉克斯之雕像",
    "idol-of-eeshta": "埃什塔之雕像",
    "idol-of-egrin": "艾格林之雕像",
    "idol-of-eramir": "艾米尔之雕像",
    "hawk-idol": "翔鹰魔偶",
    "snake-idol": "毒蛇雕像",
    "carved-majesty": "雕琢威严",
    "bear-idol": "巨熊形态雕像",
    "stag-idol": "雄鹿雕像",
    "idol-of-grold": "格罗尔德之雕像",
    "idol-of-the-pharisee": "法利赛之雕像",
    "idol-of-thruldana": "舒尔达纳之雕像",
    "carved-mischief": "雕琢祸心",
    "carved-tenacity": "雕琢坚韧",
    "cat-idol": "灵猫雕像",
    "boar-idol": "野猪雕像",
    "idol-of-maxarius": "玛萨留斯之雕像",
    "idol-of-the-martyr": "殉道者之雕像",
    "idol-of-the-sycophant": "谄媚者之雕像",
    "owl-idol": "猫头鹰雕像",
    "stoat-idol": "白鼬魔偶",
    "carved-cunning": "雕琢诡诈",
    "idol-of-greust": "古斯特之雕像",
    "idol-of-oak": "欧克之雕像",
    "idol-of-yeena": "伊娜之雕像",
    "idol-of-alira": "阿莉亚之雕像",
    "idol-of-kraityn": "克雷顿之雕像",
    "idol-of-silk": "流丝之雕像",
    "ox-idol": "公牛雕像",
    "panther-idol": "花豹魔偶",
    "wolf-idol": "恶狼雕像",

    # ================= 灵核与圣典 (Soul Cores & Theses) =================
    "soul-core-of-puhuarte": "灵核普华特之",
    "soul-core-of-topotante": "托钵塔特的灵核",
    "soul-core-of-citaqualotl": "灵核奇塔夸雷特之",
    "soul-core-of-opiloti": "欧佩罗蒂的灵核",
    "soul-core-of-tacati": "灵核塔卡提之",
    "soul-core-of-quipolatl": "奎波拉特尔的灵核",
    "soul-core-of-jiquani": "佳华尼的灵核",
    "hayoxis-soul-core-of-heatproofing": "海幽夏的耐热灵核",
    "atziris-soul-core-of-devotion": "阿兹里的奉献灵核",
    "raven-touched-shard": "渡鸦之触碎片",
    "quipolatls-soul-core-of-flow": "奎波拉特尔的波流灵核",
    "soul-core-of-azcapa": "阿兹卡帕的灵核",
    "atmohuas-soul-core-of-retreat": "阿特莫瓦的退却灵核",
    "atziris-soul-core-of-vitality": "阿兹里的活力灵核",
    "jiquanis-soul-core-of-abundance": "佳华尼的丰饶灵核",
    "jiquanis-soul-core-of-munitions": "佳华尼的弹药灵核",
    "xipocados-soul-core-of-dominion": "夏波卡多的统御灵核",
    "soul-core-of-cholotl": "查罗特的灵核",
    "soul-core-of-xopec": "肖佩克的灵核",
    "soul-core-of-zalatl": "扎拉迪的灵核",
    "tzamotos-soul-core-of-ferocity": "提扎墨脱的狂暴灵核",
    "atziris-soul-core-of-alacrity": "阿兹里的敏捷灵核",
    "jiquanis-soul-core-of-quaking": "佳华尼的震颤灵核",
    "soul-core-of-ticaba": "提卡巴的灵核",
    "soul-core-of-zantipi": "赞提佩的灵核",
    "topotantes-soul-core-of-dampening": "托钵塔特的抑制灵核",
    "xopecs-soul-core-of-power": "肖佩克的力量灵核",
    "atziris-soul-core-of-inoculation": "阿兹里的免疫灵核",
    "cholotls-soul-core-of-war": "查罗特的战争灵核",
    "citaqualotls-thesis": "奇塔夸雷特的圣典",
    "guatelitzis-soul-core-of-endurance": "瓜铁雷兹的耐力灵核",
    "jiquanis-soul-core-of-malediction": "佳华尼的诅咒灵核",
    "estazuntis-soul-core-of-convalescence": "埃斯塔祖提的康复灵核",
    "jiquanis-soul-core-of-radiance": "佳华尼的辐照灵核",
    "jiquanis-soul-core-of-rippling": "佳华尼的涟漪灵核",
    "jiquanis-soul-core-of-severing": "佳华尼的切断灵核",
    "jiquanis-soul-core-of-squalls": "佳华尼的暴风灵核",
    "jiquanis-soul-core-of-thundering": "佳华尼的雷鸣灵核",
    "jiquanis-thesis": "佳华尼的圣典",
    "opilotis-soul-core-of-assault": "欧佩罗蒂的突袭灵核",
    "quipolatls-thesis": "奎波拉特尔的圣典",
    "soul-core-of-atmohua": "阿特莫瓦的灵核",
    "soul-core-of-tzamoto": "提扎墨脱的灵核",
    "tacatis-soul-core-of-affliction": "塔卡提的折磨灵核",
    "zalatls-soul-core-of-insulation": "扎拉迪的绝缘灵核",
    "jiquanis-soul-core-of-automation": "佳华尼的自动灵核",
    "jiquanis-soul-core-of-rallying": "佳华尼的集结灵核",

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
