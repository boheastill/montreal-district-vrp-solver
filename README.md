# Montreal District VRP Solver (Google OR-Tools)

This repository contains a modular Python implementation of a Vehicle Routing Problem (VRP) solver optimized using **Google OR-Tools (CP-SAT)**. 

It is designed to solve a common real-world routing problem: **eliminating chaotic, backtracking routes caused by standard shortest-path algorithms and commute home loops.** Instead, it enforces sequential neighborhood sweeps (contiguity) and ignores the return-to-depot commute.

## 📈 Results (baseline vs. optimized, same 30 stops / 2 days)

| Metric | Baseline | Optimized | Δ |
|---|---|---|---|
| Total mileage | 218 km | **175 km** | **−20%** |
| District switches | 6 | **4** | −33% |
| Stops delivered | 30 | 30 | = |
| Mandatory (VIP) stops honored | 8/8 | 8/8 | = |

| Baseline | Optimized |
|---|---|
| ![Baseline route](baseline_route.png) | ![Optimized route](optimized_route.png) |

**🗺️ Live interactive demos (no install needed):**
- [Interactive route map — Montreal](https://boheastill.github.io/montreal-district-vrp-solver/vrp_map_montreal.html) — toggleable layers, direction-animated routes
- [Route animator walkthrough](https://boheastill.github.io/montreal-district-vrp-solver/route_animator.html)

Full write-up with day-by-day maps: [`Montreal_VRP_Routing_Optimization_Report.pdf`](Montreal_VRP_Routing_Optimization_Report.pdf)

---

## 🔬 Pipeline

```mermaid
flowchart LR
    MD["generate_mock_data.py<br/>30 stops on the Montreal grid"] --> S["vrp_solver.py<br/>Google OR-Tools CP-SAT"]
    C["Constraints<br/>district contiguity · VIP priority<br/>open VRP · cross-day carryover"] --> S
    S --> B["Baseline route<br/>218 km"]
    S --> O["Optimized route<br/>175 km"]
    B --> M["generate_folium_map.py<br/>interactive Leaflet map"]
    O --> M
    O --> R["3-page PDF report<br/>print-ready"]
```

## 🚀 Key Features

*   **Open VRP Modeling**: Customized distance evaluation matrices that set the return-to-depot commute arc weight to `0`. This mathematically stops the home depot from pulling late-day deliveries into random backtracking directions.
*   **District Contiguity Constraints**: Formulated using Constraint Programming (CP) indicator variables (`IsMemberVar`) to ensure that once a driver enters a neighborhood, they complete all stops in it before leaving.
*   **Cross-Day State Carryover**: Persists leftover stops from Day 1 and forces the Day 2 starting route to inherit yesterday's active district before opening new zones.
*   **Dynamic Soft Constraints**: Automatically falls back to soft penalty relaxation when hyper-dense nodes make hard constraints infeasible.
*   **GIS Visualization**: Generates an interactive, Leaflet-based HTML map with toggleable route layers, custom SVG markers, and direction-indicating AntPath marching-ants animations.

---

## 📂 Project Structure

*   `vrp_solver.py`: Core optimization engine using Google OR-Tools routing model. Handles transit callbacks, VIP priority constraints, district contiguity, and cross-day carryover state loops.
*   `run_demo.py`: Main orchestration script. Runs the baseline vs. optimized solver models and outputs coordinate plots, mileage stats, and time-saving summaries.
*   `generate_mock_data.py`: Mocks a realistic coordinate grid mapping to Montreal Island (depot in Dorval/Lachine, shops in CDN, Plateau, and Hochelaga).
*   `generate_folium_map.py`: Compiles the routing solutions into a beautiful Leaflet GIS HTML map (`vrp_map_montreal.html`).
*   `convert_md_to_pdf.py`: Compiles the markdown report into a print-ready, professional 3-page A4 PDF report using headless Microsoft Edge.
*   `walkthrough.md`: The raw English proposal report.

---

## 🛠️ Getting Started

### 1. Installation

Clone this repository and install the dependencies:

```bash
pip install -r requirements.txt
```

### 2. Run the Optimization Demo

To run the simulation solver, calculate route metrics, and output comparative charts:

```bash
python run_demo.py
```

### 3. Generate the Interactive Leaflet Map

To generate the self-contained HTML GIS map (`vrp_map_montreal.html`):

```bash
python generate_folium_map.py
```

Once generated, double-click `vrp_map_montreal.html` to open it in Google Chrome or any browser. Use the layer controller in the top-right corner to toggle and compare the baseline route vs. the optimized sequential route.

### 4. Compile the PDF Report

To compile the report markdown into a professional 3-page PDF:

```bash
python convert_md_to_pdf.py
```

---

## 🧠 Technical Implementation Notes

### Open VRP Distance Callback
```python
def distance_callback(from_index, to_index):
    # Convert routing variable indices to node indices
    from_node = manager.IndexToNode(from_index)
    to_node = manager.IndexToNode(to_index)
    
    # If moving to the depot virtual end, return 0 cost (ignore commute home)
    if to_node == depot_index:
        return 0
    return distance_matrix[from_node][to_node]
```

### District Contiguity Constraint
For nodes $i, j$ in different districts, we limit the number of active transitions across district boundaries:
$$NextVar(i) = j \implies \text{Active Transition}$$
By keeping the count of cross-district transitions $\le 1$ per day, we lock the driver inside the district until all its locations are cleared.

---

**Solving a messy real-world routing, dispatch, or scheduling problem?** I build custom OR-Tools / CP-SAT solvers with operational constraints (territory contiguity, time windows, shift rules) and interactive validation maps. **[3-day Feasibility Sprint ($750)](https://boheastill.com/sprint/?r=gh-vrp)** · **[hi@boheastill.com](mailto:hi@boheastill.com)** · **[boheastill.com](https://boheastill.com/?r=gh-vrp)**
