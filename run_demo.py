import os
import json
import matplotlib.pyplot as plt
from matplotlib.path import Path
from generate_mock_data import generate_data
from vrp_solver import DistrictVrpSolver

def calculate_switches(schedules):
    total_switches = 0
    for day_res in schedules:
        shops = day_res["visited_shops"]
        if not shops:
            continue
        switches = 0
        current_district = shops[0]["district"]
        for shop in shops[1:]:
            if shop["district"] != current_district:
                switches += 1
                current_district = shop["district"]
        total_switches += switches
    return total_switches

def plot_routes(data, schedules, title, filename, day_to_plot=None):
    # Change figure size to wide aspect ratio (2:1) to match data layout and eliminate vertical whitespace
    plt.figure(figsize=(9, 4.5))
    
    # Define coordinate mapping to Montreal GPS
    def grid_to_gps(coords):
        x, y = coords
        # Map x [15, 80] -> Longitude [-73.72, -73.50]
        lon = -73.72 + (x - 15) / (80 - 15) * 0.22
        # Map y [25, 65] -> Latitude [45.42, 45.58]
        lat = 45.42 + (y - 25) / (65 - 25) * 0.16
        return [lon, lat]

    # Extract coordinates
    depot_coords = data["depot"]["coords"]
    depot_gps = grid_to_gps(depot_coords)
    shops = data["shops"]
    for s in shops:
        s["gps"] = grid_to_gps(s["coords"])
    
    # Define custom house marker path
    # Centers at (0,0), forms a neat little filled house
    verts = [
        (-0.5, -0.6), # bottom-left
        (0.5, -0.6),  # bottom-right
        (0.5, 0.0),   # right wall
        (0.75, 0.0),  # right eave
        (0.0, 0.75),  # peak of roof
        (-0.75, 0.0), # left eave
        (-0.5, 0.0),  # left wall
        (0.0, 0.0),   # dummy vertex to close
    ]
    codes = [
        Path.MOVETO,
        Path.LINETO,
        Path.LINETO,
        Path.LINETO,
        Path.LINETO,
        Path.LINETO,
        Path.LINETO,
        Path.CLOSEPOLY,
    ]
    house_marker = Path(verts, codes)
    
    # Load and display the Montreal map in the background (semi-transparent, alpha=0.45)
    if os.path.exists("montreal_map.png"):
        img = plt.imread("montreal_map.png")
        plt.imshow(img, extent=[-73.72, -73.50, 45.42, 45.58], aspect='auto', alpha=0.45, zorder=0)

    # 1. Shaded colored zones in background (very soft and subtle, alpha=0.03)
    colors = {"A": "#ff4757", "B": "#2ed573", "C": "#1e90ff"}
    district_centers = {"A": (30.0, 50.0), "B": (48.0, 50.0), "C": (66.0, 50.0)}
    district_radii = {"A": 12.0, "B": 12.0, "C": 11.0}
    
    for dist in ["A", "B", "C"]:
        center_gps = grid_to_gps(district_centers[dist])
        rad_gps = district_radii[dist] / 65.0 * 0.22
        circle = plt.Circle(center_gps, rad_gps, color=colors[dist], alpha=0.03, zorder=1)
        plt.gca().add_patch(circle)
        plt.text(center_gps[0], center_gps[1] - rad_gps * 0.75, f"District {dist}", color=colors[dist], fontsize=9, alpha=0.3, ha="center", fontweight="bold")

    # 2. Plot Depot (Simple black square, enlarged to s=220, no outline)
    plt.scatter(depot_gps[0], depot_gps[1], c="black", marker="s", s=220, zorder=5, label="Home Depot", edgecolors="none")
    
    # 3. Plot Shops colored by District as semi-transparent houses (s=280, alpha=0.75, no outline)
    for dist in ["A", "B", "C"]:
        dist_shops = [s for s in shops if s["district"] == dist]
        
        # Regular shops (no outline)
        regular = [s for s in dist_shops if not s["is_mandatory"]]
        if regular:
            rx = [s["gps"][0] for s in regular]
            ry = [s["gps"][1] for s in regular]
            plt.scatter(rx, ry, c=colors[dist], marker=house_marker, s=280, alpha=0.75, zorder=3, edgecolors="none")
        
        # Highlight mandatory shops with solid gold/orange color, no outline (s=380, alpha=0.95)
        mandatory = [s for s in dist_shops if s["is_mandatory"]]
        if mandatory:
            mx = [s["gps"][0] for s in mandatory]
            my = [s["gps"][1] for s in mandatory]
            plt.scatter(mx, my, c="#ff9f43", marker=house_marker, s=380, alpha=0.95, zorder=4, edgecolors="none")

    # 4. Plot Route lines
    # Use a simple, professional slate gray/dark charcoal color for all route lines to keep it simple and high-contrast
    line_color = "#34495e"
    is_open_route = "optimized" in filename
    
    for day_idx, day_res in enumerate(schedules):
        day_num = day_res["day"]
        if day_to_plot is not None and day_num != day_to_plot:
            continue
            
        visited = day_res["visited_shops"]
        if not visited:
            continue
            
        # Route starts at Depot
        rx_gps = [depot_gps[0]] + [s["gps"][0] for s in visited]
        ry_gps = [depot_gps[1]] + [s["gps"][1] for s in visited]
        
        # Return to depot for baseline
        if not is_open_route:
            rx_gps.append(depot_gps[0])
            ry_gps.append(depot_gps[1])
            
        # Draw path using straight lines with arrowheads
        # Increased shrinkA/B to 13 so arrows stop exactly at the border of the larger circles (lines look shorter and cleaner)
        for i in range(len(rx_gps) - 1):
            plt.annotate("", xy=(rx_gps[i+1], ry_gps[i+1]), xytext=(rx_gps[i], ry_gps[i]),
                         arrowprops=dict(arrowstyle="-|>", color=line_color, lw=2.2, alpha=0.9, 
                                         mutation_scale=12, shrinkA=13, shrinkB=13), zorder=2)

        # 5. Label Depot as "Start" (Dorval/Lachine home)
        plt.text(depot_gps[0], depot_gps[1] - 0.007, "Start", color="black", fontsize=8, fontweight="bold", ha="center", va="center",
                 bbox=dict(boxstyle="round,pad=0.2", fc="white", ec="black", lw=1.0, alpha=0.9), zorder=6)
                 
        # 6. Label visited shops with sequence numbers (1, 2, 3...) to make routing order clear at a glance
        for seq_idx, shop in enumerate(visited):
            shop_gps = shop["gps"]
            # Offset slightly to the top-right of the house icon to avoid blocking it
            offset_y = 0.006
            offset_x = 0.004
            
            is_last = (seq_idx == len(visited) - 1)
            if is_last and is_open_route:
                # Highlight last stop in optimized mode (原地打卡下班)
                plt.text(shop_gps[0] + offset_x, shop_gps[1] + offset_y, f"{seq_idx + 1}\n[Finish]",
                         color="#d63031", fontsize=8, fontweight="bold", ha="center", va="center",
                         bbox=dict(boxstyle="round,pad=0.2", fc="white", ec="#d63031", lw=1.2, alpha=0.95), zorder=6)
            else:
                plt.text(shop_gps[0] + offset_x, shop_gps[1] + offset_y, str(seq_idx + 1),
                         color="#2c3e50", fontsize=7.5, fontweight="bold", ha="center", va="center",
                         bbox=dict(boxstyle="circle,pad=0.15", fc="white", ec="#2c3e50", lw=1.0, alpha=0.9), zorder=6)

    plt.title(title, fontsize=12, fontweight="bold")
    plt.axis("off")
    plt.grid(False)
    
    # Get custom legend handle for the day route line
    if schedules:
        day_num = day_to_plot if day_to_plot is not None else 1
        plt.plot([], [], color=line_color, lw=2.2, label=f"Day {day_num} Route")
        
    plt.legend(loc="upper left", fontsize=8, frameon=True, facecolor="white", edgecolor="lightgray")
    
    # 🎯 Long-distance Zoom (Crop empty margins tightly to fit the aspect ratio)
    plt.xlim(-73.72, -73.50)
    plt.ylim(45.42, 45.58)
    
    plt.tight_layout()
    plt.savefig(filename, dpi=150)
    plt.close()
    print(f"Saved route map plot to {filename}")

def generate_html_animator(data, baseline_schedules, optimized_schedules, output_path):
    # Prepare serializable JSON data
    serializable_data = {
        "depot": data["depot"],
        "shops": data["shops"],
        "baseline": [
            {
                "day": s["day"],
                "total_time": s["total_time"],
                "district_sequence": s["district_sequence"],
                "visited_shops": [
                    {
                        "id": shop["id"],
                        "name": shop["name"],
                        "district": shop["district"],
                        "coords": shop["coords"],
                        "service_time": shop["service_time"],
                        "is_mandatory": shop["is_mandatory"]
                    }
                    for shop in s["visited_shops"]
                ]
            }
            for s in baseline_schedules
        ],
        "optimized": [
            {
                "day": s["day"],
                "total_time": s["total_time"],
                "district_sequence": s["district_sequence"],
                "visited_shops": [
                    {
                        "id": shop["id"],
                        "name": shop["name"],
                        "district": shop["district"],
                        "coords": shop["coords"],
                        "service_time": shop["service_time"],
                        "is_mandatory": shop["is_mandatory"]
                    }
                    for shop in s["visited_shops"]
                ]
            }
            for s in optimized_schedules
        ]
    }
    
    json_str = json.dumps(serializable_data, indent=4)
    
    # HTML Content
    html_content = f"""<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>VRP District Routing Simulator</title>
    <link href="https://fonts.googleapis.com/css2?family=Outfit:wght@300;400;600;800&display=swap" rel="stylesheet">
    <style>
        :root {{
            --bg-color: #0b0f19;
            --panel-bg: rgba(18, 25, 41, 0.7);
            --border-color: rgba(255, 255, 255, 0.1);
            --text-primary: #f8fafc;
            --text-secondary: #94a3b8;
            --primary-accent: #6c5ce7;
            --accent-cyan: #00d2d3;
            --color-a: #ff4757;
            --color-b: #2ed573;
            --color-c: #1e90ff;
        }}
        
        * {{
            margin: 0;
            padding: 0;
            box-sizing: border-box;
            font-family: 'Outfit', sans-serif;
        }}
        
        body {{
            background-color: var(--bg-color);
            color: var(--text-primary);
            overflow: hidden;
            height: 100vh;
            display: flex;
        }}
        
        /* Layout */
        .sidebar {{
            width: 380px;
            background: var(--panel-bg);
            backdrop-filter: blur(10px);
            border-right: 1px solid var(--border-color);
            padding: 30px;
            display: flex;
            flex-direction: column;
            gap: 24px;
            z-index: 10;
            box-shadow: 10px 0 30px rgba(0, 0, 0, 0.5);
            overflow-y: auto;
        }}
        
        .main-content {{
            flex: 1;
            position: relative;
            display: flex;
            justify-content: center;
            align-items: center;
            padding: 20px;
        }}
        
        /* Typography */
        h1 {{
            font-size: 24px;
            font-weight: 800;
            background: linear-gradient(135deg, #a29bfe, #6c5ce7);
            -webkit-background-clip: text;
            -webkit-text-fill-color: transparent;
            margin-bottom: 5px;
        }}
        
        .subtitle {{
            font-size: 13px;
            color: var(--text-secondary);
            text-transform: uppercase;
            letter-spacing: 1.5px;
            margin-bottom: 20px;
        }}
        
        h3 {{
            font-size: 16px;
            font-weight: 600;
            margin-bottom: 12px;
            display: flex;
            align-items: center;
            gap: 8px;
        }}
        
        /* Card & Panels */
        .panel {{
            background: rgba(255, 255, 255, 0.03);
            border: 1px solid var(--border-color);
            border-radius: 12px;
            padding: 18px;
        }}
        
        /* Controls */
        .btn-group {{
            display: flex;
            gap: 10px;
            margin-bottom: 15px;
        }}
        
        .btn {{
            flex: 1;
            padding: 10px 16px;
            background: rgba(255, 255, 255, 0.05);
            border: 1px solid var(--border-color);
            border-radius: 8px;
            color: var(--text-primary);
            font-weight: 600;
            font-size: 14px;
            cursor: pointer;
            transition: all 0.3s cubic-bezier(0.4, 0, 0.2, 1);
        }}
        
        .btn:hover {{
            background: rgba(255, 255, 255, 0.1);
            border-color: rgba(255, 255, 255, 0.2);
        }}
        
        .btn.active {{
            background: var(--primary-accent);
            border-color: var(--primary-accent);
            box-shadow: 0 4px 14px rgba(108, 92, 231, 0.4);
        }}
        
        .play-btn {{
            width: 100%;
            padding: 12px;
            background: linear-gradient(135deg, #00h, var(--accent-cyan));
            background: var(--accent-cyan);
            border: none;
            color: #0b0f19;
            font-weight: 800;
            font-size: 15px;
            border-radius: 8px;
            cursor: pointer;
            display: flex;
            align-items: center;
            justify-content: center;
            gap: 8px;
            transition: all 0.3s;
            text-transform: uppercase;
        }}
        
        .play-btn:hover {{
            transform: translateY(-2px);
            box-shadow: 0 8px 20px rgba(0, 210, 211, 0.4);
        }}
        
        /* Slider */
        .slider-container {{
            margin-top: 15px;
        }}
        
        .slider-label {{
            font-size: 12px;
            color: var(--text-secondary);
            display: flex;
            justify-content: space-between;
            margin-bottom: 6px;
        }}
        
        input[type="range"] {{
            width: 100%;
            height: 6px;
            border-radius: 3px;
            background: rgba(255, 255, 255, 0.1);
            outline: none;
            -webkit-appearance: none;
        }}
        
        input[type="range"]::-webkit-slider-thumb {{
            -webkit-appearance: none;
            width: 16px;
            height: 16px;
            border-radius: 50%;
            background: var(--accent-cyan);
            cursor: pointer;
            transition: transform 0.1s;
        }}
        
        input[type="range"]::-webkit-slider-thumb:hover {{
            transform: scale(1.2);
        }}
        
        /* Stats Table */
        .stats-table {{
            width: 100%;
            border-collapse: collapse;
            font-size: 13px;
        }}
        
        .stats-table th {{
            text-align: left;
            padding: 8px 0;
            color: var(--text-secondary);
            font-weight: 400;
            border-bottom: 1px solid var(--border-color);
        }}
        
        .stats-table td {{
            padding: 10px 0;
            font-weight: 600;
            border-bottom: 1px solid rgba(255, 255, 255, 0.02);
        }}
        
        .badge {{
            padding: 2px 6px;
            border-radius: 4px;
            font-size: 11px;
            font-weight: 800;
        }}
        
        /* Simulator Canvas Area */
        #svg-container {{
            width: 90%;
            height: 90%;
            background: radial-gradient(circle at center, #131b2e 0%, #080b13 100%);
            border: 1px solid var(--border-color);
            border-radius: 16px;
            box-shadow: 0 20px 50px rgba(0, 0, 0, 0.6);
            display: flex;
            justify-content: center;
            align-items: center;
        }}
        
        svg {{
            width: 100%;
            height: 100%;
        }}
        
        /* Log Output */
        .console-log {{
            font-family: monospace;
            font-size: 11px;
            background: rgba(0, 0, 0, 0.4);
            border-radius: 8px;
            padding: 12px;
            max-height: 150px;
            overflow-y: auto;
            color: #00ffcc;
            border-left: 3px solid var(--accent-cyan);
        }}
        
        .log-entry {{
            margin-bottom: 4px;
        }}
    </style>
</head>
<body>
    <div class="sidebar">
        <div>
            <h1>VRP 排线仿真对比</h1>
            <div class="subtitle">片区约束 vs 传统最短路</div>
        </div>
        
        <div class="panel">
            <h3>算法模式选择</h3>
            <div class="btn-group">
                <button class="btn active" id="mode-opt" onclick="setMode('optimized')">片区包干 (优化)</button>
                <button class="btn" id="mode-base" onclick="setMode('baseline')">最短路径 (原系统)</button>
            </div>
            
            <h3>展示天数</h3>
            <div class="btn-group" id="day-buttons">
                <!-- Populated dynamically -->
            </div>
            
            <button class="play-btn" id="play-btn" onclick="togglePlay()">
                <svg width="14" height="14" viewBox="0 0 24 24" fill="currentColor"><path d="M8 5v14l11-7z"/></svg>
                开始动画播放
            </button>
            
            <div class="slider-container">
                <div class="slider-label">
                    <span>播放速度</span>
                    <span id="speed-val">1.0x</span>
                </div>
                <input type="range" id="speed-slider" min="0.5" max="3" step="0.5" value="1" oninput="updateSpeed(this.value)">
            </div>
        </div>
        
        <div class="panel">
            <h3>指标实时监控</h3>
            <table class="stats-table">
                <tr>
                    <th>指标项</th>
                    <th style="text-align: right;">当前值</th>
                </tr>
                <tr>
                    <td>配送天数 / 当前天</td>
                    <td style="text-align: right;" id="stat-day">-</td>
                </tr>
                <tr>
                    <td>已拜访门店数 / 总数</td>
                    <td style="text-align: right;" id="stat-visits">-</td>
                </tr>
                <tr>
                    <td>片区切换次数 (折腾指数)</td>
                    <td style="text-align: right; color: var(--color-a);" id="stat-switches">-</td>
                </tr>
                <tr>
                    <td>当天已用工时 / 上限</td>
                    <td style="text-align: right;" id="stat-time">-</td>
                </tr>
                <tr>
                    <td>VIP 强单配送比例</td>
                    <td style="text-align: right; color: var(--color-b);" id="stat-mandatory">-</td>
                </tr>
            </table>
        </div>
        
        <div class="panel">
            <h3>控制台路线日志</h3>
            <div class="console-log" id="console-log">
                <div class="log-entry">> 等待开始动画播放...</div>
            </div>
        </div>
    </div>
    
    <div class="main-content">
        <div id="svg-container">
            <svg id="canvas" viewBox="-10 -10 120 120">
                <!-- SVG map elements will be rendered here by JS -->
            </svg>
        </div>
    </div>

    <script>
        const simData = {json_str};
        
        let activeMode = "optimized";
        let activeDay = 0; // 0 for all days
        let isPlaying = false;
        let playInterval = null;
        let animSpeed = 1000; // ms per step
        
        // Navigation states
        let routeSteps = []; // list of steps to animate: {{ type: 'travel'|'service', from: [x,y], to: [x,y], shop: shop }}
        let currentStepIndex = 0;
        let animatedVisitedShopIds = new Set();
        let currentDayWorkTime = 0;

        function init() {{
            setupDayButtons();
            renderMapBase();
            buildRouteSteps();
            updateStats();
        }}

        function setupDayButtons() {{
            const container = document.getElementById("day-buttons");
            const schedules = simData[activeMode];
            let html = `<button class="btn active" id="day-btn-0" onclick="setDay(0)">全部天</button>`;
            schedules.forEach(s => {{
                html += `<button class="btn" id="day-btn-${{s.day}}" onclick="setDay(${{s.day}})">第 ${{s.day}} 天</button>`;
            }});
            container.innerHTML = html;
        }}

        function setMode(mode) {{
            if (activeMode === mode) return;
            activeMode = mode;
            document.getElementById("mode-opt").classList.toggle("active", mode === "optimized");
            document.getElementById("mode-base").classList.toggle("active", mode === "baseline");
            
            stopPlay();
            activeDay = 0;
            setupDayButtons();
            buildRouteSteps();
            renderMapBase();
            updateStats();
            logConsole("切换模式为: " + (mode === "optimized" ? "片区包干模式" : "传统最短路径模式"));
        }}

        function setDay(day) {{
            if (activeDay === day) return;
            activeDay = day;
            const buttons = document.querySelectorAll("#day-buttons .btn");
            buttons.forEach(btn => {{
                btn.classList.toggle("active", btn.id === `day-btn-${{day}}`);
            }});
            
            stopPlay();
            buildRouteSteps();
            renderMapBase();
            updateStats();
            logConsole(`切换视图为: ${{day === 0 ? "全部天" : "第 " + day + " 天"}}`);
        }}

        function updateSpeed(val) {{
            document.getElementById("speed-val").innerText = val + "x";
            animSpeed = 1000 / parseFloat(val);
            if (isPlaying) {{
                stopPlay();
                startPlay();
            }}
        }}

        function logConsole(text) {{
            const consoleBox = document.getElementById("console-log");
            consoleBox.innerHTML += `<div class="log-entry">> ${{text}}</div>`;
            consoleBox.scrollTop = consoleBox.scrollHeight;
        }}

        // Render base map: Depot and Shop circles
        function renderMapBase() {{
            const canvas = document.getElementById("canvas");
            canvas.innerHTML = ""; // Clear
            
            // Draw grid lines
            for (let i = 0; i <= 100; i += 10) {{
                canvas.innerHTML += `<line x1="${{i}}" y1="0" x2="${{i}}" y2="100" stroke="rgba(255,255,255,0.03)" stroke-width="0.3" />`;
                canvas.innerHTML += `<line x1="0" y1="${{i}}" x2="100" y2="${{i}}" stroke="rgba(255,255,255,0.03)" stroke-width="0.3" />`;
            }}

            // Draw routes paths as thin background dashes
            const schedules = simData[activeMode];
            const colors = ["#ff9f43", "#00d2d3", "#54a0ff", "#5f27cd", "#ff6b6b"];
            
            schedules.forEach((s, idx) => {{
                if (activeDay !== 0 && s.day !== activeDay) return;
                
                const shops = s.visited_shops;
                if (shops.length === 0) return;
                
                let pathPoints = [simData.depot.coords];
                shops.forEach(sh => pathPoints.push(sh.coords));
                if (activeMode === "baseline") {{
                    pathPoints.push(simData.depot.coords);
                }}
                
                let pathStr = `M ${{pathPoints[0][0]}} ${{pathPoints[0][1]}}`;
                for(let i=1; i<pathPoints.length; i++) {{
                    pathStr += ` L ${{pathPoints[i][0]}} ${{pathPoints[i][1]}}`;
                }}
                
                canvas.innerHTML += `<path d="${{pathStr}}" fill="none" stroke="${{colors[idx % colors.length]}}" stroke-width="0.8" stroke-dasharray="1.5,1.5" opacity="0.4" id="bg-path-day-${{s.day}}" />`;
            }});

            // Draw Shops
            const colorsMap = {{"A": "#ff4757", "B": "#2ed573", "C": "#1e90ff"}};
            simData.shops.forEach(shop => {{
                const isVisitedInActiveDay = isShopVisitedInActiveDay(shop.id);
                const opacity = (activeDay === 0 || isVisitedInActiveDay) ? "1.0" : "0.15";
                
                // Draw circle
                canvas.innerHTML += `
                    <circle cx="${{shop.coords[0]}}" cy="${{shop.coords[1]}}" r="2.2" 
                            fill="${{colorsMap[shop.district]}}" 
                            stroke="${{shop.is_mandatory ? '#ffa502' : 'rgba(0,0,0,0.5)'}}" 
                            stroke-width="${{shop.is_mandatory ? 0.8 : 0.4}}" 
                            opacity="${{opacity}}" 
                            id="shop-node-${{shop.id}}" />
                `;
                
                // Draw shop label
                canvas.innerHTML += `
                    <text x="${{shop.coords[0]}}" y="${{shop.coords[1] - 3.2}}" font-size="2.2" 
                          fill="rgba(255,255,255,0.4)" text-anchor="middle" 
                          opacity="${{opacity}}" id="shop-label-${{shop.id}}">${{shop.id}}</text>
                `;
            }});

            // Draw Depot (Home Star)
            const depot = simData.depot;
            canvas.innerHTML += `
                <polygon points="10,6.5 11,8.5 13.2,8.5 11.5,10 12,12 10,10.7 8,12 8.5,10 6.8,8.5 9,8.5" 
                         fill="gold" stroke="black" stroke-width="0.4" id="depot-node" />
                <text x="10" y="5" font-size="2.5" fill="gold" font-weight="bold" text-anchor="middle">家 (Start)</text>
            `;
            
            // Draw active animation elements placeholders
            canvas.innerHTML += `<g id="active-routes-group"></g>`;
            canvas.innerHTML += `<circle cx="10" cy="10" r="1.8" fill="#ffa502" stroke="#fff" stroke-width="0.5" id="truck" style="display:none;" />`;
        }}

        function isShopVisitedInActiveDay(shopId) {{
            if (activeDay === 0) return true;
            const schedule = simData[activeMode].find(s => s.day === activeDay);
            if (!schedule) return false;
            return schedule.visited_shops.some(sh => sh.id === shopId);
        }}

        function buildRouteSteps() {{
            routeSteps = [];
            currentStepIndex = 0;
            animatedVisitedShopIds.clear();
            currentDayWorkTime = 0;
            
            const schedules = simData[activeMode];
            schedules.forEach(s => {{
                if (activeDay !== 0 && s.day !== activeDay) return;
                
                const shops = s.visited_shops;
                if (shops.length === 0) return;
                
                let prevCoords = simData.depot.coords;
                shops.forEach(sh => {{
                    // Add travel step
                    routeSteps.push({{
                        type: 'travel',
                        day: s.day,
                        from: prevCoords,
                        to: sh.coords,
                        shop: sh
                    }});
                    // Add service step
                    routeSteps.push({{
                        type: 'service',
                        day: s.day,
                        from: sh.coords,
                        to: sh.coords,
                        shop: sh
                    }});
                    prevCoords = sh.coords;
                }});
                
                // Add return step (only for baseline)
                if (activeMode === "baseline") {{
                    routeSteps.push({{
                        type: 'travel',
                        day: s.day,
                        from: prevCoords,
                        to: simData.depot.coords,
                        shop: null
                    }});
                }}
            }});
        }}

        function togglePlay() {{
            if (isPlaying) {{
                stopPlay();
            }} else {{
                startPlay();
            }}
        }}

        function startPlay() {{
            isPlaying = true;
            document.getElementById("play-btn").innerHTML = `
                <svg width="14" height="14" viewBox="0 0 24 24" fill="currentColor"><path d="M6 19h4V5H6v14zm8-14v14h4V5h-4z"/></svg>
                暂停动画播放
            `;
            
            if (currentStepIndex >= routeSteps.length) {{
                // Restart
                currentStepIndex = 0;
                animatedVisitedShopIds.clear();
                currentDayWorkTime = 0;
                renderMapBase();
            }}
            
            logConsole("开始播放配送轨迹...");
            playInterval = setInterval(animateNextStep, animSpeed);
        }}

        function stopPlay() {{
            isPlaying = false;
            document.getElementById("play-btn").innerHTML = `
                <svg width="14" height="14" viewBox="0 0 24 24" fill="currentColor"><path d="M8 5v14l11-7z"/></svg>
                开始动画播放
            `;
            clearInterval(playInterval);
            playInterval = null;
        }}

        function animateNextStep() {{
            if (currentStepIndex >= routeSteps.length) {{
                stopPlay();
                logConsole("配送轨迹播放结束。");
                return;
            }}
            
            const step = routeSteps[currentStepIndex];
            const truck = document.getElementById("truck");
            const activeGroup = document.getElementById("active-routes-group");
            
            truck.style.display = "block";
            
            // Move truck
            truck.setAttribute("cx", step.to[0]);
            truck.setAttribute("cy", step.to[1]);
            
            const colors = ["#ff9f43", "#00d2d3", "#54a0ff", "#5f27cd", "#ff6b6b"];
            const dayColor = colors[step.day % colors.length];
            
            if (step.type === 'travel') {{
                // Draw path line segment
                activeGroup.innerHTML += `
                    <line x1="${{step.from[0]}}" y1="${{step.from[1]}}" 
                          x2="${{step.to[0]}}" y2="${{step.to[1]}}" 
                          stroke="${{dayColor}}" stroke-width="1.2" 
                          stroke-linecap="round" />
                `;
                
                if (step.shop) {{
                    logConsole(`第 ${{step.day}} 天: 从当前位置开往 [${{step.shop.district}}区 - ${{step.shop.id}}号店]`);
                }} else {{
                    logConsole(`第 ${{step.day}} 天: 配送完成，司机空载开车返回家`);
                }}
            }} else if (step.type === 'service') {{
                // Highlight visited node (enlarged highlight radius)
                const shopNode = document.getElementById(`shop-node-${{step.shop.id}}`);
                if (shopNode) {{
                    shopNode.setAttribute("r", "4.0");
                    shopNode.setAttribute("stroke", "#ffffff");
                    shopNode.setAttribute("stroke-width", "1.0");
                }}
                
                animatedVisitedShopIds.add(step.shop.id);
                
                logConsole(`第 ${{step.day}} 天: 正在配送 [${{step.shop.district}}区 - ${{step.shop.id}}号店]... 耗时 ${{step.shop.service_time}} 分钟`);
            }}
            
            // Calculate approximate elapsed work time for display
            calculateCurrentStats(step);
            updateStats(step.day);
            
            currentStepIndex++;
        }}
        
        function calculateCurrentStats(currentStep) {{
            // Calculate work time dynamically
            const schedules = simData[activeMode];
            let elapsed = 0;
            let stepCounter = 0;
            
            for (let s of schedules) {{
                if (activeDay !== 0 && s.day !== activeDay) continue;
                if (s.day > currentStep.day) break;
                
                const shops = s.visited_shops;
                let prevCoords = simData.depot.coords;
                
                for (let sh of shops) {{
                    if (s.day === currentStep.day && stepCounter > currentStepIndex) break;
                    
                    // Travel step cost
                    let dist = Math.sqrt((prevCoords[0]-sh.coords[0])**2 + (prevCoords[1]-sh.coords[1])**2);
                    elapsed += Math.round(dist * 0.8);
                    stepCounter++; // travel step
                    
                    if (s.day === currentStep.day && stepCounter > currentStepIndex) break;
                    // Service step cost
                    elapsed += sh.service_time;
                    stepCounter++; // service step
                    
                    prevCoords = sh.coords;
                }}
                
                if (activeMode === "baseline") {{
                    if (s.day === currentStep.day && stepCounter > currentStepIndex) break;
                    // Return step cost
                    let dist = Math.sqrt((prevCoords[0]-simData.depot.coords[0])**2 + (prevCoords[1]-simData.depot.coords[1])**2);
                    elapsed += Math.round(dist * 0.8);
                    stepCounter++;
                }}
                
                if (s.day < currentStep.day) {{
                    elapsed = 0; // reset for next day
                }}
            }}
            currentDayWorkTime = elapsed;
        }}

        function updateStats(currentDay = 1) {{
            const schedules = simData[activeMode];
            const totalShops = simData.shops.length;
            
            // 1. Visited Shops Count
            const totalVisits = animatedVisitedShopIds.size;
            document.getElementById("stat-visits").innerText = `${{totalVisits}} / ${{totalShops}}`;
            
            // 2. Day count
            const maxDays = schedules.length;
            document.getElementById("stat-day").innerText = `${{maxDays}} 天 / 第 ${{isPlaying ? currentDay : (activeDay === 0 ? "全" : activeDay)}} 天`;
            
            // 3. District switches
            let activeSchedules = schedules;
            if (activeDay !== 0) activeSchedules = schedules.filter(s => s.day === activeDay);
            
            let switches = 0;
            activeSchedules.forEach(s => {{
                let prevDist = null;
                s.visited_shops.forEach(sh => {{
                    // If it is animated, only count switches up to the animated point
                    if (isPlaying && !animatedVisitedShopIds.has(sh.id)) return;
                    
                    if (prevDist && sh.district !== prevDist) {{
                        switches++;
                    }}
                    prevDist = sh.district;
                }});
            }});
            document.getElementById("stat-switches").innerText = `${{switches}} 次`;
            
            // 4. Work time
            let timeStr = "-";
            if (isPlaying) {{
                timeStr = `${{currentDayWorkTime}} / 480 分钟`;
            }} else if (activeDay !== 0) {{
                const s = schedules.find(sched => sched.day === activeDay);
                timeStr = s ? `${{s.total_time}} / 480 分钟` : "-";
            }}
            document.getElementById("stat-time").innerText = timeStr;
            
            // 5. Mandatory rate
            const allMandatoryCount = simData.shops.filter(s => s.is_mandatory).length;
            let visitedMandatoryCount = 0;
            
            simData.shops.forEach(s => {{
                if (s.is_mandatory && animatedVisitedShopIds.has(s.id)) {{
                    visitedMandatoryCount++;
                }}
            }});
            
            if (!isPlaying) {{
                // Show final static stats
                let finalMandatoryCount = 0;
                activeSchedules.forEach(s => {{
                    s.visited_shops.forEach(sh => {{
                        if (sh.is_mandatory) finalMandatoryCount++;
                    }});
                }});
                document.getElementById("stat-mandatory").innerText = `${{finalMandatoryCount}} / ${{allMandatoryCount}}`;
            }} else {{
                document.getElementById("stat-mandatory").innerText = `${{visitedMandatoryCount}} / ${{allMandatoryCount}}`;
            }}
        }}

        // Run setup
        window.onload = init;
    </script>
</body>
</html>
"""
    
    with open(output_path, 'w', encoding='utf-8') as f:
        f.write(html_content)
    print(f"Generated dynamic interactive route animator HTML page at {output_path}")

def run_simulation():
    # 1. Generate realistic data
    data = generate_data()
    
    # 2. Initialize Solver
    solver = DistrictVrpSolver(data, max_work_minutes=480)
    
    print("\n--- Running Baseline VRP Solver (The Old System) ---")
    baseline_schedules, baseline_unvisited = solver.solve_multi_day(mode="baseline", max_days=5)
    for res in baseline_schedules:
        print(f"Day {res['day']}: Route Time: {res['total_time']} mins | District Sequence: {' -> '.join(res['district_sequence'])} | Visited: {len(res['visited_shops'])} shops")
    print(f"Baseline Unvisited: {len(baseline_unvisited)}")
    
    print("\n--- Running Optimized District-Contiguous Open VRP Solver (The New System) ---")
    optimized_schedules, optimized_unvisited = solver.solve_multi_day(mode="optimized", max_days=5)
    for res in optimized_schedules:
        print(f"Day {res['day']}: Route Time: {res['total_time']} mins | District Sequence: {' -> '.join(res['district_sequence'])} | Visited: {len(res['visited_shops'])} shops")
    print(f"Optimized Unvisited: {len(optimized_unvisited)}")
    
    # 3. Calculate statistics
    baseline_switches = calculate_switches(baseline_schedules)
    optimized_switches = calculate_switches(optimized_schedules)
    
    baseline_delivered = sum(len(res["visited_shops"]) for res in baseline_schedules)
    optimized_delivered = sum(len(res["visited_shops"]) for res in optimized_schedules)
    
    mandatory_count = sum(1 for s in data["shops"] if s["is_mandatory"])
    baseline_mandatory = sum(sum(1 for shop in res["visited_shops"] if shop["is_mandatory"]) for res in baseline_schedules)
    optimized_mandatory = sum(sum(1 for shop in res["visited_shops"] if shop["is_mandatory"]) for res in optimized_schedules)

    # Calculate total mileage proxy (sum of actual driving times without service times)
    def calculate_mileage(schedules, mode):
        total_mileage_time = 0
        for res in schedules:
            service_sum = sum(shop["service_time"] for shop in res["visited_shops"])
            # In optimized mode (Open VRP), total_time is already strictly travel + service, excluding return.
            # In baseline mode (Closed VRP), total_time includes return trip.
            total_mileage_time += (res["total_time"] - service_sum)
        return total_mileage_time

    baseline_mileage_time = calculate_mileage(baseline_schedules, "baseline")
    optimized_mileage_time = calculate_mileage(optimized_schedules, "optimized")

    print("\n================ STATISTICS COMPARISON ================")
    print(f"Metrics                    | Baseline VRP | Optimized VRP")
    print(f"---------------------------+--------------+--------------")
    print(f"Total Days Required        | {len(baseline_schedules)} days       | {len(optimized_schedules)} days")
    print(f"Shops Visited (Deliveries) | {baseline_delivered}/{len(data['shops'])}        | {optimized_delivered}/{len(data['shops'])}")
    print(f"VIP Mandatory Visited      | {baseline_mandatory}/{mandatory_count}          | {optimized_mandatory}/{mandatory_count}")
    print(f"District Switches (Jumps)  | {baseline_switches}            | {optimized_switches}")
    print(f"Pure Driving Time (mins)   | {baseline_mileage_time} mins     | {optimized_mileage_time} mins")
    print(f"=======================================================")

    # 4. Generate Route Maps Plots (Single Day Plots for maximum clarity)
    plot_routes(data, baseline_schedules, "Baseline VRP - Day 1 (Backtracking & Commute)", "baseline_day1.png", day_to_plot=1)
    plot_routes(data, baseline_schedules, "Baseline VRP - Day 2 (Residual Visits)", "baseline_day2.png", day_to_plot=2)
    plot_routes(data, optimized_schedules, "Optimized VRP - Day 1 (Clean District Progression)", "optimized_day1.png", day_to_plot=1)
    plot_routes(data, optimized_schedules, "Optimized VRP - Day 2 (District Carryover & End)", "optimized_day2.png", day_to_plot=2)
    
    # 5. Generate interactive HTML route animator
    generate_html_animator(data, baseline_schedules, optimized_schedules, "route_animator.html")
    
    # Write a quick text file with stats for the walkthrough.md
    with open("stats_comparison.json", "w") as f:
        json.dump({
            "baseline": {
                "days": len(baseline_schedules),
                "delivered": baseline_delivered,
                "switches": baseline_switches,
                "mileage": baseline_mileage_time,
                "mandatory": baseline_mandatory
            },
            "optimized": {
                "days": len(optimized_schedules),
                "delivered": optimized_delivered,
                "switches": optimized_switches,
                "mileage": optimized_mileage_time,
                "mandatory": optimized_mandatory
            },
            "total_shops": len(data["shops"]),
            "total_mandatory": mandatory_count
        }, f, indent=4)

if __name__ == "__main__":
    run_simulation()
