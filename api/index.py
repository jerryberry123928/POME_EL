"""
Vercel Serverless Function Entrypoint
Routes all /api/* requests to the analytical economic engines and datasets.
"""

from http.server import BaseHTTPRequestHandler
import json
import urllib.parse
import os
import sys

# Ensure parent directory is in path
ROOT_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.append(ROOT_DIR)

from models.ml_resource_engine import MLResourcePredictor
from models.opportunity_cost_optimizer import OpportunityCostOptimizer
from models.macro_economic_simulator import MacroEconomicSimulator

ml_predictor = MLResourcePredictor()
opp_optimizer = OpportunityCostOptimizer()
macro_simulator = MacroEconomicSimulator()

DATA_DIR = os.path.join(ROOT_DIR, "data")

def load_json(filename):
    with open(os.path.join(DATA_DIR, filename), "r", encoding="utf-8") as f:
        return json.load(f)

class handler(BaseHTTPRequestHandler):
    def _set_headers(self, status=200, content_type="application/json"):
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Methods", "GET, POST, OPTIONS")
        self.send_header("Access-Control-Allow-Headers", "Content-Type")
        self.send_header("Cache-Control", "no-cache, no-store, must-revalidate")
        self.end_headers()

    def do_OPTIONS(self):
        self._set_headers(200)

    def do_GET(self):
        parsed = urllib.parse.urlparse(self.path)
        path = parsed.path
        query = urllib.parse.parse_qs(parsed.query)

        # Normalize path for vercel rewrites (/api/... or /...)
        if not path.startswith("/api"):
            path = "/api" + path

        if path == "/api/clusters":
            clusters = load_json("clusters.json")
            self._set_headers(200)
            self.wfile.write(json.dumps(clusters).encode("utf-8"))
            return

        elif path == "/api/facilities":
            facilities = load_json("facilities.json")
            cluster_id = query.get("cluster_id", [None])[0]
            if cluster_id and cluster_id != "all":
                facilities = [f for f in facilities if f.get("cluster_id") == cluster_id]
            self._set_headers(200)
            self.wfile.write(json.dumps(facilities).encode("utf-8"))
            return

        elif path == "/api/news":
            news_items = load_json("news_feed.json")
            cluster_id = query.get("cluster_id", [None])[0]
            facility_id = query.get("facility_id", [None])[0]
            category = query.get("category", [None])[0]
            search = query.get("search", [None])[0]

            filtered = news_items
            if cluster_id and cluster_id != "all":
                filtered = [n for n in filtered if n.get("cluster_id") == cluster_id or n.get("cluster_id") == "all"]
            if facility_id and facility_id != "all":
                filtered = [n for n in filtered if n.get("facility_id") == facility_id]
            if category and category != "all":
                filtered = [n for n in filtered if category.lower() in n.get("category", "").lower()]
            if search:
                s_lower = search.lower()
                filtered = [n for n in filtered if s_lower in n.get("title", "").lower() or s_lower in n.get("summary", "").lower()]

            self._set_headers(200)
            self.wfile.write(json.dumps(filtered).encode("utf-8"))
            return

        elif path == "/api/baselines":
            baselines = load_json("regional_economic_baselines.json")
            self._set_headers(200)
            self.wfile.write(json.dumps(baselines).encode("utf-8"))
            return

        elif path == "/api/summary-stats":
            clusters = load_json("clusters.json")
            facilities = load_json("facilities.json")
            news_items = load_json("news_feed.json")

            tot_cap = sum(c["total_capacity_mw"] for c in clusters)
            tot_operational_mw = sum(c["operational_mw"] for c in clusters)
            tot_pipeline_mw = sum(c["pipeline_mw"] for c in clusters)
            tot_operational_dcs = sum(c.get("operational_dc_count", 0) for c in clusters)
            tot_upcoming_dcs = sum(c.get("upcoming_dc_count", 0) for c in clusters)
            tot_investment = sum(f.get("announced_investment_inr_cr", 0) for f in facilities)

            summary = {
                "total_national_capacity_mw": tot_cap,
                "operational_capacity_mw": tot_operational_mw,
                "pipeline_capacity_mw": tot_pipeline_mw,
                "total_operational_dcs": tot_operational_dcs,
                "total_upcoming_dcs": tot_upcoming_dcs,
                "total_tracked_investment_cr": tot_investment,
                "active_hubs_count": len(clusters),
                "tracked_facilities_count": len(facilities),
                "news_count": len(news_items)
            }
            self._set_headers(200)
            self.wfile.write(json.dumps(summary).encode("utf-8"))
            return

        self._set_headers(404)
        self.wfile.write(json.dumps({"error": f"Endpoint {path} not found"}).encode("utf-8"))

    def do_POST(self):
        parsed = urllib.parse.urlparse(self.path)
        path = parsed.path
        if not path.startswith("/api"):
            path = "/api" + path

        content_length = int(self.headers.get("Content-Length", 0))
        body = self.rfile.read(content_length).decode("utf-8") if content_length > 0 else "{}"

        try:
            data = json.loads(body)
        except Exception:
            data = {}

        if path == "/api/predict":
            it_mw = float(data.get("it_capacity_mw", 50.0))
            tier = data.get("tier", "Tier III")
            cooling = data.get("cooling_type", "evaporative")
            climate = data.get("climate_zone", "coastal_humid")
            rack_density = float(data.get("rack_density_kw", 12.0))
            green_power = float(data.get("green_power_pct", 30.0))
            land_acres = float(data.get("land_acres")) if data.get("land_acres") else None

            result = ml_predictor.predict(
                it_capacity_mw=it_mw,
                tier=tier,
                cooling_type=cooling,
                climate_zone=climate,
                rack_density_kw=rack_density,
                green_power_pct=green_power,
                land_acres=land_acres
            )
            self._set_headers(200)
            self.wfile.write(json.dumps(result).encode("utf-8"))
            return

        elif path == "/api/optimize":
            cluster_id = data.get("cluster_id", "vizag")
            land_acres = float(data.get("land_acres", 50.0))
            it_mw = float(data.get("it_capacity_mw", 100.0))
            subsidy_power = float(data.get("subsidy_power_waive_pct", 100.0))
            stamp_duty = float(data.get("stamp_duty_exemption_pct", 100.0))

            result = opp_optimizer.evaluate_land_allocation(
                cluster_id=cluster_id,
                land_acres=land_acres,
                dc_it_mw=it_mw,
                subsidy_power_waive_pct=subsidy_power,
                stamp_duty_exemption_pct=stamp_duty
            )
            self._set_headers(200)
            self.wfile.write(json.dumps(result).encode("utf-8"))
            return

        elif path == "/api/simulate-macro":
            it_mw = float(data.get("it_capacity_mw", 100.0))
            announced_capex = float(data.get("announced_capex_cr", 6500.0))
            subsidy_power = float(data.get("subsidy_power_waive_pct", 100.0))
            subsidy_years = int(data.get("subsidy_duration_yrs", 5))
            discount_rate = float(data.get("discount_rate_pct", 8.0))
            state_sgst = float(data.get("state_sgst_rate_pct", 9.0))
            grid_tariff = float(data.get("grid_tariff_inr_kwh", 7.0))

            result = macro_simulator.simulate_lifecycle_economic_value(
                it_capacity_mw=it_mw,
                announced_capex_cr=announced_capex,
                subsidy_power_waive_pct=subsidy_power,
                subsidy_duration_yrs=subsidy_years,
                discount_rate_pct=discount_rate,
                state_sgst_rate_pct=state_sgst,
                grid_tariff_inr_kwh=grid_tariff
            )
            self._set_headers(200)
            self.wfile.write(json.dumps(result).encode("utf-8"))
            return

        self._set_headers(404)
        self.wfile.write(json.dumps({"error": f"Endpoint {path} not found"}).encode("utf-8"))
