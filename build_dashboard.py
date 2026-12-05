import csv
import json
import os
from collections import defaultdict

def build():
    history_file = "data/历史数据.csv"
    if not os.path.exists(history_file):
        print("暂无历史数据，跳过生成。")
        return

    raw_data = defaultdict(lambda: defaultdict(lambda: {
        "time": [], "price_div": [], "price_primary": [], "primary_currency": "", "est_trades": []
    }))
    
    with open(history_file, "r", encoding="utf-8-sig") as f:
        reader = csv.DictReader(f)
        for row in reader:
            cat = row["category"]
            name = row["name"]
            time_str = row["timestamp"]
            
            price_div = float(row.get("price_div") or row.get("price") or 0)
            price_primary = float(row.get("price_primary") or price_div) # 兼容老数据
            primary_currency = row.get("primary_currency") or "Divine Orb"
            est_trades = float(row.get("est_trades", 0))
            
            raw_data[cat][name]["time"].append(time_str)
            raw_data[cat][name]["price_div"].append(price_div)
            raw_data[cat][name]["price_primary"].append(price_primary)
            raw_data[cat][name]["primary_currency"] = primary_currency
            raw_data[cat][name]["est_trades"].append(est_trades)

    final_data = {}
    for cat, items in raw_data.items():
        items_list = []
        for name, hist in items.items():
            if not hist["price_div"]: continue
            items_list.append({
                "name": name,
                "latest_price_div": hist["price_div"][-1],
                "latest_price_primary": hist["price_primary"][-1],
                "primary_currency": hist["primary_currency"],
                "latest_trades": hist["est_trades"][-1],
                "history": hist
            })
        final_data[cat] = items_list

    os.makedirs("docs", exist_ok=True)
    with open("docs/index.html", "w", encoding="utf-8") as f:
        f.write(generate_html(final_data))
    print(f"Dashboard HTML 生成成功！")

def generate_html(final_data):
    html = """<!DOCTYPE html>
    <html style="height: 100%; margin: 0; padding: 0;">
    <head>
        <meta charset="utf-8">
        <title>PoE2 经济看板</title>
        <script src="https://cdn.jsdelivr.net/npm/echarts@5.4.3/dist/echarts.min.js"></script>
        <style>
            body { font-family: Arial, sans-serif; background-color: #1a1a1a; color: #ddd; height: 100%; display: flex; flex-direction: column; box-sizing: border-box; padding: 15px; margin: 0; overflow: hidden; }
            h2 { margin: 0 0 10px 0; font-size: 20px; }
            .tabs { margin-bottom: 15px; flex-shrink: 0; }
            .tab-btn { padding: 8px 16px; margin-right: 5px; background: #333; color: white; border: none; cursor: pointer; border-radius: 5px; font-size: 14px;}
            .tab-btn.active { background: #0078D7; }
            .table-wrapper { flex: 1; overflow-y: auto; border: 1px solid #444; margin-bottom: 15px; }
            table { width: 100%; border-collapse: collapse; }
            th, td { padding: 10px; border: 1px solid #444; text-align: left; }
            th { background-color: #222; font-weight: bold; cursor: pointer; user-select: none; position: sticky; top: 0; z-index: 10; }
            th:hover { background-color: #333; }
            tr:hover { background-color: #333; cursor: pointer; }
            #chart-container { height: 350px; background: #fff; border-radius: 8px; padding: 10px; box-sizing: border-box; flex-shrink: 0; }
        </style>
    </head>
    <body>
        <h2>PoE2 经济看板 (自动汇率与主要货币计价)</h2>
        <div class="tabs" id="tabs"></div>
        
        <div class="table-wrapper">
            <table>
                <thead>
                    <tr>
                        <th>物品名称</th>
                        <th onclick="changeSort('latest_price_div')">单价 (主要货币) <span id="sort-icon-price"></span></th>
                        <th onclick="changeSort('latest_trades')">每小时估算成交件数 <span id="sort-icon-trades"></span></th>
                    </tr>
                </thead>
                <tbody id="table-body"></tbody>
            </table>
        </div>
        
        <div id="chart-container"></div>

        <script>
            const dashboardData = {DATA};
            let currentCategory = Object.keys(dashboardData)[0] || "";
            let currentChart = null;
            let sortColumn = 'latest_trades';
            let sortAscending = false;

            // 💡 辅助函数：把英文货币名变成短后缀
            function getCurrencySuffix(currency) {
                if (currency === "Divine Orb") return '<span style="color:#d4af37;font-size:12px;">D</span>';
                if (currency === "Exalted Orb") return '<span style="color:#f0e68c;font-size:12px;">E</span>';
                if (currency === "Chaos Orb") return '<span style="color:#cd7f32;font-size:12px;">C</span>';
                return currency;
            }

            function changeSort(col) {
                if (sortColumn === col) { sortAscending = !sortAscending; } 
                else { sortColumn = col; sortAscending = false; }
                renderTable();
            }

            function updateSortIcons() {
                document.getElementById('sort-icon-price').innerText = '';
                document.getElementById('sort-icon-trades').innerText = '';
                let icon = sortAscending ? '▲' : '▼';
                if (sortColumn === 'latest_price_div') document.getElementById('sort-icon-price').innerText = icon;
                if (sortColumn === 'latest_trades') document.getElementById('sort-icon-trades').innerText = icon;
            }

            function renderTabs() {
                const tabsDiv = document.getElementById('tabs');
                tabsDiv.innerHTML = '';
                Object.keys(dashboardData).forEach(cat => {
                    const btn = document.createElement('button');
                    btn.className = 'tab-btn' + (cat === currentCategory ? ' active' : '');
                    btn.innerText = cat;
                    btn.onclick = () => { currentCategory = cat; renderTabs(); renderTable(); };
                    tabsDiv.appendChild(btn);
                });
            }

            function renderTable() {
                const tbody = document.getElementById('table-body');
                tbody.innerHTML = '';
                let catData = [...(dashboardData[currentCategory] || [])];
                if (catData.length === 0) return;
                
                // 排序
                catData.sort((a, b) => {
                    let valA = a[sortColumn];
                    let valB = b[sortColumn];
                    return sortAscending ? valA - valB : valB - valA;
                });

                updateSortIcons();

                catData.forEach((item, index) => {
                    const tr = document.createElement('tr');
                    const suffix = getCurrencySuffix(item.primary_currency);
                    tr.innerHTML = `
                        <td>${item.name}</td>
                        <td>${item.latest_price_primary.toFixed(2)} ${suffix}</td>
                        <td>${item.latest_trades.toFixed(0)}</td>
                    `;
                    tr.onclick = () => renderChart(item);
                    if (index === 0) { setTimeout(() => renderChart(item), 100); }
                    tbody.appendChild(tr);
                });
            }

            function renderChart(item) {
                const chartDom = document.getElementById('chart-container');
                if (!currentChart) { currentChart = echarts.init(chartDom); }
                const hist = item.history;
                
                const suffix = getCurrencySuffix(item.primary_currency);
                const suffixPlain = item.primary_currency === "Divine Orb" ? "D" : (item.primary_currency === "Exalted Orb" ? "E" : "C");

                const option = {
                    title: { text: item.name + ' 历史走势', left: 'center', top: 0, textStyle: {fontSize: 16} },
                    tooltip: { 
                        trigger: 'axis',
                        formatter: function(params) {
                            let res = params[0].name + '<br/>';
                            params.forEach(p => {
                                if (p.seriesName === '单价') {
                                    // 提示框里同时显示 D 和该物品的主要交易货币
                                    res += `${p.marker} 单价: ${p.value.toFixed(4)} D (约 ${item.latest_price_primary.toFixed(2)} ${suffixPlain})<br/>`;
                                } else {
                                    res += `${p.marker} ${p.seriesName}: ${p.value.toFixed(0)}<br/>`;
                                }
                            });
                            return res;
                        }
                    },
                    legend: { data: ['单价', '估算成交件数'], top: 25 },
                    grid: { top: 70, bottom: 30, left: 50, right: 50 },
                    xAxis: { type: 'category', data: hist.time },
                    yAxis: [
                        { type: 'value', name: '单价(D)', scale: true },
                        { type: 'value', name: '件数', scale: true }
                    ],
                    series: [
                        { name: '单价', type: 'line', data: hist.price_div, yAxisIndex: 0, smooth: true, itemStyle: {color: '#ff7f50'} },
                        { name: '估算成交件数', type: 'line', data: hist.est_trades, yAxisIndex: 1, smooth: true, itemStyle: {color: '#00bfff'} }
                    ]
                };
                currentChart.setOption(option);
            }

            renderTabs();
            renderTable();
            window.addEventListener('resize', () => { if(currentChart) currentChart.resize(); });
        </script>
    </body>
    </html>"""
    return html.replace("{DATA}", json.dumps(final_data, ensure_ascii=False))

if __name__ == "__main__":
    build()
