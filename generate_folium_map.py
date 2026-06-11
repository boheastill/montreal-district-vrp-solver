import json
import folium
from folium.plugins import AntPath
from generate_mock_data import generate_data
from vrp_solver import DistrictVrpSolver

def main():
    # 1. Generate VRP mock data and solve routes
    print("Generating data and running VRP solver...")
    data = generate_data()
    solver = DistrictVrpSolver(data, max_work_minutes=480)
    baseline_schedules, _ = solver.solve_multi_day(mode="baseline", max_days=5)
    optimized_schedules, _ = solver.solve_multi_day(mode="optimized", max_days=5)
    
    # 2. Define Coordinate Mapping to Montreal, Canada
    # Grid x is roughly [20, 75], y is [32, 60].
    # We map this to Montreal coordinates to make it look like a local pilot test for the client.
    def grid_to_gps(coords):
        x, y = coords
        # Map x [15, 80] -> Longitude [-73.72, -73.50] (West-to-East across Montreal Island)
        lon = -73.72 + (x - 15) / (80 - 15) * 0.22
        # Map y [25, 65] -> Latitude [45.42, 45.58] (South-to-North across Montreal Island)
        lat = 45.42 + (y - 25) / (65 - 25) * 0.16
        return [lat, lon]

    # Map depot and shops to GPS
    depot_gps = grid_to_gps(data["depot"]["coords"])
    shops = data["shops"]
    for shop in shops:
        shop["gps"] = grid_to_gps(shop["coords"])
        
    # 3. Initialize Folium Map
    # Center map on Central Montreal (Plateau Mont-Royal / Mile End area)
    map_center = grid_to_gps([48.0, 50.0])
    m = folium.Map(location=map_center, zoom_start=12, tiles="CartoDB positron")
    
    # Add dark mode and standard map as options
    folium.TileLayer('cartodb dark_matter', name="Sleek Dark Mode (Recommended)").add_to(m)
    folium.TileLayer('openstreetmap', name="Standard Street Map").add_to(m)
    
    # Colors for the districts (District A = West/CDN, B = Central/Plateau, C = East/Hochelaga)
    district_colors = {"A": "#ff4757", "B": "#2ed573", "C": "#1e90ff"}
    district_local_names = {"A": "West (Côte-des-Neiges)", "B": "Central (Plateau/Mile End)", "C": "East (Hochelaga)"}
    
    # 4. District Boundary Zones Layer
    fg_zones = folium.FeatureGroup(name="Neighborhood Service Zones", show=True)
    district_centers = {"A": (30.0, 50.0), "B": (48.0, 50.0), "C": (66.0, 50.0)}
    district_radii_meters = {"A": 6500, "B": 6500, "C": 6000}  # radius in meters
    
    for dist in ["A", "B", "C"]:
        center_gps = grid_to_gps(district_centers[dist])
        folium.Circle(
            location=center_gps,
            radius=district_radii_meters[dist],
            color=district_colors[dist],
            fill=True,
            fill_opacity=0.05,
            weight=1,
            dash_array="5, 5",
            tooltip=f"{district_local_names[dist]} Zone"
        ).add_to(fg_zones)
    fg_zones.add_to(m)
    
    # 5. Shop Markers Layer (Flat SVG houses with no border, matching static maps)
    fg_shops = folium.FeatureGroup(name="Shop Locations (All)", show=True)
    for s in shops:
        tooltip_txt = f"Shop #{s['id']} ({district_local_names[s['district']]})"
        popup_txt = f"""
        <div style="font-family: 'Helvetica Neue', Arial, sans-serif; font-size: 13px; width: 200px; line-height: 1.5;">
            <h4 style="margin: 0 0 8px; color: {district_colors[s['district']]}; border-bottom: 1px solid #eee; padding-bottom: 4px;">Store #{s['id']}</h4>
            <b>Neighborhood:</b> {district_local_names[s['district']]}<br>
            <b>Service Time:</b> {s['service_time']} mins<br>
            <b>Priority Status:</b> {"<span style='color:#ffa502; font-weight:bold;'>★ VIP Mandatory (First)</span>" if s['is_mandatory'] else "Regular Store"}<br>
            <b>GPS Coords:</b> {s['gps'][0]:.5f}, {s['gps'][1]:.5f}
        </div>
        """
        
        # Render flat SVG house icon with no outline
        if s['is_mandatory']:
            # Gold house for VIP, slightly larger (size 26), alpha=0.95
            house_svg = """
            <svg viewBox="0 0 24 24" width="26" height="26" style="fill: #ff9f43; opacity: 0.95; filter: drop-shadow(0px 2px 4px rgba(0,0,0,0.35));">
                <path d="M10 20v-6h4v6h5v-8h3L12 3 2 12h3v8z"/>
            </svg>
            """
            folium.Marker(
                location=s["gps"],
                icon=folium.DivIcon(
                    html=f'<div style="width:26px; height:26px; margin-left:-13px; margin-top:-13px;">{house_svg}</div>',
                    icon_size=(26, 26),
                    icon_anchor=(13, 13)
                ),
                tooltip=tooltip_txt + " [★ VIP]",
                popup=popup_txt
            ).add_to(fg_shops)
        else:
            # District-colored house, size 20, semi-transparent (opacity 0.75)
            house_svg = f"""
            <svg viewBox="0 0 24 24" width="20" height="20" style="fill: {district_colors[s['district']]}; opacity: 0.75; filter: drop-shadow(0px 1px 2px rgba(0,0,0,0.25));">
                <path d="M10 20v-6h4v6h5v-8h3L12 3 2 12h3v8z"/>
            </svg>
            """
            folium.Marker(
                location=s["gps"],
                icon=folium.DivIcon(
                    html=f'<div style="width:20px; height:20px; margin-left:-10px; margin-top:-10px;">{house_svg}</div>',
                    icon_size=(20, 20),
                    icon_anchor=(10, 10)
                ),
                tooltip=tooltip_txt,
                popup=popup_txt
            ).add_to(fg_shops)
            
    fg_shops.add_to(m)
    
    # 6. Driver Depot (Home) - Placed in Lachine/Dorval
    folium.Marker(
        location=depot_gps,
        icon=folium.Icon(color="darkblue", icon="home", prefix="glyphicon"),
        tooltip="Driver's Home Depot (Dorval/Lachine)",
        popup="<b>Driver's Home Depot</b><br>Start of the day (Clock-in)"
    ).add_to(m)
    
    # 7. Add Route Paths (AntPath marching ants animation shows direction)
    # Optimized Day 1 (Active by default)
    opt_day1_res = next(s for s in optimized_schedules if s["day"] == 1)
    opt_day1_gps = [depot_gps] + [grid_to_gps(shop["coords"]) for shop in opt_day1_res["visited_shops"]]
    
    fg_opt_day1 = folium.FeatureGroup(name="Optimized Route: Day 1 (Contiguous)", show=True)
    AntPath(
        locations=opt_day1_gps,
        delay=1000,
        dash_array=[10, 20],
        color="#2c3e50",
        pulse_color="#2ed573",
        weight=4.5,
        tooltip="Optimized Day 1 Path"
    ).add_to(fg_opt_day1)
    fg_opt_day1.add_to(m)
    
    # Optimized Day 2
    opt_day2_res = next(s for s in optimized_schedules if s["day"] == 2)
    opt_day2_gps = [depot_gps] + [grid_to_gps(shop["coords"]) for shop in opt_day2_res["visited_shops"]]
    
    fg_opt_day2 = folium.FeatureGroup(name="Optimized Route: Day 2 (Resume & Carryover)", show=False)
    AntPath(
        locations=opt_day2_gps,
        delay=1000,
        dash_array=[10, 20],
        color="#2c3e50",
        pulse_color="#ffa502",
        weight=4.5,
        tooltip="Optimized Day 2 Path"
    ).add_to(fg_opt_day2)
    fg_opt_day2.add_to(m)

    # Baseline Day 1 (Disabled by default, toggleable)
    base_day1_res = next(s for s in baseline_schedules if s["day"] == 1)
    base_day1_gps = [depot_gps] + [grid_to_gps(shop["coords"]) for shop in base_day1_res["visited_shops"]] + [depot_gps]
    
    fg_base_day1 = folium.FeatureGroup(name="Old System Route: Day 1 (Backtracking)", show=False)
    AntPath(
        locations=base_day1_gps,
        delay=1000,
        dash_array=[10, 20],
        color="#ff4757",
        pulse_color="#ffffff",
        weight=3.5,
        tooltip="Old System Day 1 Path"
    ).add_to(fg_base_day1)
    fg_base_day1.add_to(m)
    
    # Baseline Day 2
    base_day2_res = next(s for s in baseline_schedules if s["day"] == 2)
    base_day2_gps = [depot_gps] + [grid_to_gps(shop["coords"]) for shop in base_day2_res["visited_shops"]] + [depot_gps]
    
    fg_base_day2 = folium.FeatureGroup(name="Old System Route: Day 2", show=False)
    AntPath(
        locations=base_day2_gps,
        delay=1000,
        dash_array=[10, 20],
        color="#d211e2",
        pulse_color="#ffffff",
        weight=3.5,
        tooltip="Old System Day 2 Path"
    ).add_to(fg_base_day2)
    fg_base_day2.add_to(m)
    
    # Add Layer Control
    folium.LayerControl(collapsed=False).add_to(m)
    
    # Save Map to Montreal filename
    output_file = "vrp_map_montreal.html"
    m.save(output_file)
    print(f"Successfully generated Montreal map. File saved to: {output_file}")

if __name__ == "__main__":
    main()
