import csv
import json
import os
from collections import defaultdict

def build():
    history_file = "data/历史数据.csv"
    if not os.path.exists(history_file):
        print("暂无历史数据，跳过生成。")
        return

    raw_data = defaultdict(lambda: defaultdict(lambda: {"time": [], "price": [], "est_trades": []}))
    with open(history_file, "r", encoding="utf-8-sig") as f:
        reader = csv.DictReader(f)
        for row in reader:
            cat = row["category"]
            name = row["name"]
            time_str = row["timestamp"]
            
            # 💡 核心修复：将 row["price"] 改为 row["price_div"]
            price = float(row["price_div"])
            est_trades = float(row.get("est_trades", 0))
            
            raw_data[cat][name]["time"].append(time_str)
            raw_data[cat][name]["price"].append(price)
            raw_data[cat][name]["est_trades"].append(est_trades)

    final_data = {}
    for cat, items in raw_data.items():
        items_list = []
        for name, hist in items.items():
            if not hist["price"]: continue
            items_list.append({
                "name": name,
                "latest_price": hist["price"][-1],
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
        <title>PoE2 经济看板 (测试版)</title>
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
        <h2>PoE2 经济看板 (暂未汉化)</h2>
        <div class="tabs" id="tabs"></div>
        
        <div class="table-wrapper">
            <table>
                <thead>
                    <tr>
                        <th>物品名称 (English)</th>
                        <th onclick="changeSort('latest_price')">单价 (神圣石) <span id="sort-icon-price"></span></th>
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

            function changeSort(col) {
                if (sortColumn === col) { sortAscending = !sortAscending; } 
                else { sortColumn = col; sortAscending = false; }
                renderTable();
            }

            function updateSortIcons() {
                document.getElementById('sort-icon-price').innerText = '';
                document.getElementById('sort-icon-trades').innerText = '';
                let icon = sortAscending ? '▲' : '▼';
                if (sortColumn === 'latest_price') document.getElementById('sort-icon-price').innerText = icon;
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
                
                catData.sort((a, b) => {
                    let valA = a[sortColumn];
                    let valB = b[sortColumn];
                    return sortAscending ? valA - valB : valB - valA;
                });

                updateSortIcons();

                catData.forEach((item, index) => {
                    const tr = document.createElement('tr');
                    tr.innerHTML = `
                        <td>${item.name}</td>
                        <td>${item.latest_price.toFixed(4)} <span style="color:#d4af37;font-size:12px;">Div</span></td>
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
                
                const option = {
                    title: { text: item.name + ' 历史走势', left: 'center', top: 0, textStyle: {fontSize: 16} },
                    tooltip: { 
                        trigger: 'axis',
                        formatter: function(params) {
                            let res = params[0].name + '<br/>';
                            params.forEach(p => {
                                if (p.seriesName === '单价') {
                                    res += `${p.marker} ${p.seriesName}: ${p.value.toFixed(4)} 神圣石<br/>`;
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
                        { type: 'value', name: '单价(Div)', scale: true },
                        { type: 'value', name: '件数', scale: true }
                    ],
                    series: [
                        { name: '单价', type: 'line', data: hist.price, yAxisIndex: 0, smooth: true, itemStyle: {color: '#ff7f50'} },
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
