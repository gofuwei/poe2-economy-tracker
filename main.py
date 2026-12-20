import csv
import os
import time
import re
from datetime import datetime, timedelta
from curl_cffi import requests as curl_requests

# ================= 配置区 =================
LEAGUE_NAME = "Conquerors of Wraeclast" 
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
    # 新增分类
    "锻造印记与鲜血印记": {"type": "Forgemarks"},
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
       
    # ================= 符文 (Runes) =================
    "masterwork-rune": "匠作的符文",
    "greater-iron-rune": "高级钢铁符文",
    "greater-inspiration-rune": "高级启迪符文",
    "astrids-creativity": "阿斯特丽德的创造",
    "perfect-iron-rune": "完美钢铁符文",
    "cadigans-epiphany": "卡迪甘的顿悟",
    "greater-storm-rune": "高级风暴符文",
    "greater-glacial-rune": "高级冰川符文",
    "greater-body-rune": "高级身躯符文",
    "farruls-rune-of-the-hunt": "法瑞尔的狩猎符文",
    "farruls-rune-of-the-chase": "法瑞尔的追逐符文",
    "greater-desert-rune": "高级沙漠符文",
    "kolrs-hunt": "克尔的狩猎",
    "hedgewitch-assandras-rune-of-wisdom": "女巫阿桑德拉的智慧符文",
    "greater-stone-rune": "高级磐石符文",
    "greater-adept-rune": "高级行家符文",
    "saqawals-rune-of-the-sky": "萨奇沃的苍空符文",
    "serles-triumph": "瑟尔的凯旋",
    "countess-seskes-rune-of-archery": "塞丝克伯爵夫人的箭术符文",
    "greater-robust-rune": "高级健壮符文",
    "uhtreds-sidereus": "乌崔德的星辰",
    "greater-rebirth-rune": "高级重生符文",
    "greater-ward-rune": "高级结界符文",
    "lesser-storm-rune": "次级风暴符文",
    "perfect-robust-rune": "完美健壮符文",
    "aldurs-legacy": "奥杜尔的遗产",
    "greater-rune-of-leadership": "高级领袖符文",
    "perfect-glacial-rune": "完美冰川符文",
    "perfect-storm-rune": "完美风暴符文",
    "rune-of-foundations": "根基符文",
    "warding-rune-of-reinforcement": "巩固之结界符文",
    "craiceanns-rune-of-warding": "克林斯昂的守护符文",
    "iron-rune": "锻铁奇术",
    "perfect-vision-rune": "完美幻象符文",
    "greater-mind-rune": "高级心灵符文",
    "greater-rune-of-tithing": "高级奉纳符文",
    "the-greatwolfs-rune-of-claws": "巨狼之利爪符文",
    "breath-of-aldur": "奥杜尔之呼吸",
    "courtesan-mannans-rune-of-cruelty": "交际花曼南的残酷符文",
    "craiceanns-rune-of-recovery": "克林斯昂的回复符文",
    "fenumus-rune-of-agony": "费努姆斯的痛苦符文",
    "fenumus-rune-of-draining": "费努姆斯的流失符文",
    "fenumus-rune-of-spinning": "费努姆斯的飞旋符文",
    "greater-resolve-rune": "高级坚毅符文",
    "greater-vision-rune": "高级幻象符文",
    "perfect-desert-rune": "完美沙漠符文",
    "rune-of-acrobatics": "杂技符文",
    "rune-of-the-blossom": "绽放符文",
    "warding-rune-of-heart": "心脏之结界符文",
    "perfect-body-rune": "完美身躯符文",
    "perfect-inspiration-rune": "完美启迪符文",
    "perfect-mind-rune": "完美心灵符文",
    "storm-rune": "风暴奇术",
    "thane-girts-rune-of-wildness": "吉尔特领主的荒野符文",
    "the-greatwolfs-rune-of-willpower": "巨狼之意志符文",
    "greater-rune-of-alacrity": "高级迅捷符文",
    "lesser-body-rune": "次级身躯符文",
    "lesser-iron-rune": "次级钢铁符文",
    "perfect-rebirth-rune": "完美重生符文",
    "rune-of-accumulation": "积累符文",
    "adept-rune": "行家符文",
    "ancient-rune-of-control": "远古奇术操控",
    "ancient-rune-of-decay": "腐朽之远古符文",
    "ancient-rune-of-detonation": "引爆之远古符文",
    "ancient-rune-of-shattering": "碎离之远古符文",
    "ancient-rune-of-splinters": "碎片之远古符文",
    "ancient-rune-of-the-horde": "部落之远古符文",
    "betrayal-of-aldur": "奥杜尔之背叛",
    "body-rune": "身躯符文",
    "ancient-rune-of-dueling": "决斗之远古符文",
    "lesser-resolve-rune": "次级坚毅符文",
    "medveds-tending": "梅德维德的照料",
    "rune-of-consistency": "连贯符文",
    "saqawals-rune-of-erosion": "萨奇沃的碎砾符文",
    "thane-grannells-rune-of-mastery": "格兰内尔领主的掌控符文",
    "thruds-might": "斯鲁德的神力",
    "warding-rune-of-equinox": "分点之结界符文",
    "warding-rune-of-hollowing": "虚化之结界符文",
    "desert-rune": "沙漠符文",
    "ancient-rune-of-discovery": "披露之远古符文",
    "emergent-possibility": "新生可能",
    "perfect-stone-rune": "完美磐石符文",
    "resolve-rune": "坚毅奇术",
    "robust-rune": "健硕的符文",
    "thane-lelds-rune-of-spring": "雷尔德领主的春光符文",
    "voranas-carnage": "沃拉娜的屠戮",
    "emergent-instinct": "新生本能",
    "emergent-protection": "新生防护",
    "emergent-vigour": "新生活力",
    "ancient-rune-of-witchcraft": "巫术之远古符文",
    "glacial-rune": "冰川符文",
    "lesser-desert-rune": "次级沙漠符文",
    "lesser-ward-rune": "次级结界符文",
    "farruls-rune-of-grace": "法瑞尔的优雅符文",
    "greater-charging-rune": "高级充能符文",
    "ire-of-aldur": "奥杜尔之忿怒",
    "katlas-gloom": "卡塔拉的阴霾",
    "lady-hestras-rune-of-winter": "赫丝特拉女士的寒冬符文",
    "lesser-glacial-rune": "次级冰川符文",
    "lesser-robust-rune": "次级健壮符文",
    "passion-of-aldur": "奥杜尔之热情",
    "perfect-adept-rune": "完美行家符文",
    "perfect-resolve-rune": "完美坚毅符文",
    "perfect-ward-rune": "完美结界符文",
    "rune-of-culmination": "巅峰符文",
    "rune-of-reach": "奇术目光",
    "rune-of-renown": "符文声望之",
    "rune-of-the-hunt": "符文狩猎之",
    "rune-of-the-prism": "奇术棱镜",
    "rune-of-vitality": "活力符文",
    "saqawals-rune-of-memory": "萨奇沃的回忆符文",
    "warding-rune-of-annihilation": "湮灭之结界符文",
    "warding-rune-of-armature": "电枢之结界符文",
    "warding-rune-of-disintegration": "瓦解之结界符文",
    "warding-rune-of-glancing": "瞥视之结界符文",
    "warding-rune-of-nourishment": "滋养之结界符文",
    "warding-rune-of-protection": "保护之结界符文",
    "warding-rune-of-salvaging": "回收之结界符文",
    "warding-rune-of-symbiosis": "共生之结界符文",

    # ================= 预兆 (Omens) =================
    "omen-of-bartering": "互换预兆",
    "omen-of-chaotic-quantity": "混沌数量预兆",
    "omen-of-chaotic-rarity": "混沌稀有预兆",
    "omen-of-light": "预兆光明之",
    "omen-of-abyssal-echoes": "深渊回响预兆",
    "omen-of-chaotic-effectiveness": "混沌效能预兆",
    "omen-of-whittling": "消减预兆",
    "omen-of-chaotic-monsters": "混沌怪物预兆",
    "sacred-bloom": "神圣的繁花",
    "omen-of-amelioration": "进步预兆",
    "omen-of-sinistral-crystallisation": "左旋结晶预兆",
    "omen-of-gambling": "强运预兆",
    "head-of-the-king": "君王之颅",
    "omen-of-catalysing-exaltation": "催化崇高预兆",
    "omen-of-greater-exaltation": "强效崇高预兆",
    "omen-of-sinistral-exaltation": "左旋崇高预兆",
    "omen-of-dextral-annulment": "右旋剥离预兆",
    "omen-of-resurgence": "复苏预兆",
    "omen-of-dextral-erasure": "右旋消抹预兆",
    "omen-of-sinistral-erasure": "左旋消抹预兆",
    "omen-of-the-ancients": "远古预兆",
    "omen-of-dextral-crystallisation": "右旋结晶预兆",
    "omen-of-sinistral-annulment": "左旋剥离预兆",
    "omen-of-dextral-necromancy": "右旋死灵预兆",
    "an-audience-with-the-king": "谒王之约",
    "omen-of-dextral-exaltation": "右旋崇高预兆",
    "omen-of-putrefaction": "腐烂预兆",
    "omen-of-sinistral-necromancy": "左旋死灵预兆",
    "omen-of-sanctification": "神圣预兆",
    "omen-of-the-blessed": "祝福预兆",
    "omen-of-reinforcements": "增援预兆",
    "omen-of-the-liege": "领主预兆",
    "omen-of-refreshment": "恢复预兆",
    "omen-of-answered-prayers": "有求必应预兆",
    "omen-of-secret-compartments": "秘密暗格预兆",
    "omen-of-the-hunt": "预兆狩猎之",
    "omen-of-chance": "机遇预兆",
    "omen-of-the-blackblooded": "黑血预兆",
    "omen-of-the-sovereign": "至高预兆",

    # ================= 先祖秘藏与溶剂 (Expedition) =================
    "expedition-logbook": "先祖秘藏日志",
    "medveds-saga": "梅德维德之传说",
    "uhtreds-saga": "乌崔德之传说",
    "blazing-flux": "炽焰溶剂",
    "olroths-saga": "欧罗什之传说",
    "voranas-saga": "沃拉娜之传说",
    "perfect-flux": "完美溶剂",
    "crackling-flux": "雷霆溶剂",
    "void-flux": "虚空溶剂",
    "chilling-flux": "冰寒溶剂",
    "thaumaturgic-flux-13": "秘术溶剂（等级13）",
    "thaumaturgic-flux-15": "秘术溶剂（等级15）",
    "thaumaturgic-flux-16": "秘术溶剂（等级16）",
    "thaumaturgic-flux-17": "秘术溶剂（等级17）",
    "thaumaturgic-flux-18": "秘术溶剂（等级18）",
    "thaumaturgic-flux-19": "秘术溶剂（等级19）",
    "thaumaturgic-flux-20": "秘术溶剂（等级20）",
   
    # ================= 液化情感 (Liquid Emotions) =================
    "potent-liquid-contempt": "强效的液化轻蔑",
    "potent-liquid-ferocity": "强效的液化凶残",
    "concentrated-liquid-isolation": "浓缩的液化孤独",
    "concentrated-liquid-suffering": "浓缩的液化痛苦",
    "ancient-potent-liquid-ferocity": "远古强效的液化凶残",
    "ancient-liquid-despair": "远古液化绝望",
    "ancient-concentrated-liquid-suffering": "远古浓缩的液化痛苦",
    "potent-liquid-melancholy": "强效的液化悲哀",
    "concentrated-liquid-fear": "浓缩的液化恐惧",
    "ancient-concentrated-liquid-fear": "远古浓缩的液化恐惧",
    "ancient-potent-liquid-melancholy": "远古强效的液化悲哀",
    "ancient-liquid-disgust": "远古液化憎恶",
    "ancient-liquid-envy": "远古液化嫉妒",
    "liquid-despair": "液化绝望",
    "diluted-liquid-greed": "稀释的液化贪婪",
    "liquid-paranoia": "液化偏执",
    "ancient-concentrated-liquid-isolation": "远古浓缩的液化孤独",
    "diluted-liquid-guilt": "稀释的液化内疚",
    "liquid-disgust": "液化憎恶",
    "ancient-liquid-paranoia": "远古液化偏执",
    "ancient-diluted-liquid-ire": "远古稀释的液化愤怒",
    "ancient-diluted-liquid-guilt": "远古稀释的液化内疚",
    "diluted-liquid-ire": "稀释的液化愤怒",
    "ancient-diluted-liquid-greed": "远古稀释的液化贪婪",
    "liquid-envy": "液化嫉妒",
    "ancient-potent-liquid-contempt": "远古强效的液化轻蔑",

    # ================= 催化剂与裂隙 (Catalysts & Breach) =================
    "refined-sibilant-catalyst": "精炼嘶语催化剂",
    "refined-reaver-catalyst": "精炼袭击催化剂",
    "breachstone": "裂隙石",
    "refined-necrotic-catalyst": "精炼腐化催化剂",
    "refined-eshs-catalyst": "精炼艾许催化剂",
    "sibilant-catalyst": "嘶语催化剂",
    "reaver-catalyst": "袭击催化剂",
    "refined-xophs-catalyst": "精炼索伏催化剂",
    "refined-carapace-catalyst": "精炼甲壳催化剂",
    "refined-skittering-catalyst": "精炼飞掠催化剂",
    "chayulas-catalyst": "夏乌拉催化剂",
    "refined-tuls-catalyst": "精炼托沃催化剂",
    "refined-chayulas-catalyst": "精炼夏乌拉催化剂",
    "refined-uul-netols-catalyst": "精炼乌尔尼多催化剂",
    "refined-neural-catalyst": "精炼神经催化剂",
    "refined-adaptive-catalyst": "精炼应变催化剂",
    "xophs-catalyst": "索伏催化剂",
    "refined-flesh-catalyst": "精炼血肉催化剂",
    "uul-netols-catalyst": "乌尔尼多催化剂",
    "eshs-catalyst": "艾许催化剂",
    "tuls-catalyst": "托沃催化剂",
    "skittering-catalyst": "飞掠催化剂",
    "adaptive-catalyst": "应变催化剂",
    "necrotic-catalyst": "腐化催化剂",
    "carapace-catalyst": "甲壳催化剂",
    "flesh-catalyst": "血肉催化剂",
    "neural-catalyst": "神经催化剂",
    "breach-splinter": "裂隙碎片",

    # ================= 维金、合金与矿石 (Verisium & Alloys) =================
    "olroths-crest-of-the-sun": "欧罗什的太阳徽记",
    "celestial-alloy": "天界合金",
    "the-runebinders-alloy": "符文缚者的合金",
    "transcendent-alloy": "超凡合金",
    "warding-starlit-ore": "守护星辉矿石",
    "revered-starlit-ore": "尊崇星辉矿石",
    "sovereign-alloy": "君王合金",
    "adaptive-alloy": "适性合金",
    "mystic-alloy": "神秘合金",
    "expansive-alloy": "扩展合金",
    "uhtreds-crest-of-the-chalice": "乌崔德的圣杯徽记",
    "prismatic-alloy": "棱镜合金",
    "venerable-starlit-ore": "庄严星辉矿石",
    "veridical-starlit-ore": "真实星辉矿石",
    "liquid-verisium": "液态维金",
    "cyclonic-alloy": "飓风合金",
    "protective-alloy": "防护合金",
    "swift-alloy": "迅捷合金",
    "runic-alloy": "符文合金",
    "exceptional-verisium": "卓越维金",
    "medveds-crest-of-the-circle": "梅德维德的圆环徽记",
    "voranas-crest-of-the-scythe": "沃拉娜的镰刀徽记",
    "verisium": "维金",

    # ================= 锻造印记与鲜血印记 (Forgemarks) =================
    # --- 13 种 Forgemarks ---
    "crimson-iron": "腥红铁锭（锻造印记）",
    "sanguine-iron": "绯红铁锭（高阶锻造印记）",
    "sovereign-iron": "君王铁锭（完美锻造印记）",
    "crimson-copper": "腥红铜锭（升级锻造印记）",
    "scarlet-hide": "鲜红皮革（锻造印记）",
    "incurable-hide": "无救皮革（高阶锻造印记）",
    "undying-hide": "不死皮革（完美锻造印记）",
    "crimson-leather": "腥红皮革（升级锻造印记）",
    "vermilion-gold": "朱红金锭（锻造印记）",
    "auric-gold": "灿烂金锭（高阶锻造印记）",
    "eternal-gold": "永恒金锭（完美锻造印记）",
    "crimson-silver": "腥红银锭（升级锻造印记）",
    "raw-bloodstone": "粗劣血石",

    # --- 5 种 Bloodmarks / Bloodvials ---
    "bloodvial-of-komaki": "科马凯的血瓶（鲜血印记）",
    "bloodvial-of-eldra": "艾尔德拉的血瓶（鲜血印记）",
    "bloodvial-of-rithva": "瑞瑟瓦的血瓶（鲜血印记）",
    "bloodvial-of-sevira": "瑟薇拉的血瓶（鲜血印记）",
    "bloodstone-of-sevira": "瑟薇拉的血石（鲜血印记）",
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
