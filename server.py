"""
GeoDC-EcoNet Backend REST Server
Includes Live Google News RSS Integration, Verified Government Sources,
Multi-Task ML Resource Predictor, Opportunity Cost Optimizer, and Fiscal ROI Engine.
"""

import os
import json
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
from http.server import ThreadingHTTPServer, SimpleHTTPRequestHandler
import sys
import re

sys.path.append(os.path.dirname(os.path.abspath(__file__)))
from models.ml_resource_engine import MLResourcePredictor
from models.opportunity_cost_optimizer import OpportunityCostOptimizer
from models.macro_economic_simulator import MacroEconomicSimulator

ml_predictor = MLResourcePredictor()
opp_optimizer = OpportunityCostOptimizer()
macro_simulator = MacroEconomicSimulator()

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DATA_DIR = os.path.join(BASE_DIR, "data")
STATIC_DIR = os.path.join(BASE_DIR, "static")

def load_json(filename):
    with open(os.path.join(DATA_DIR, filename), "r", encoding="utf-8") as f:
        return json.load(f)

def fetch_live_google_news_rss(query_str, cluster_id="all", limit=6):
    """
    Fetches live breaking news from Google News RSS for the given query.
    Returns a list of formatted news items with real working URLs and dates.
    """
    encoded_q = urllib.parse.quote(query_str)
    rss_url = f"https://news.google.com/rss/search?q={encoded_q}&hl=en-IN&gl=IN&ceid=IN:en"
    live_items = []
    try:
        req = urllib.request.Request(
            rss_url,
            headers={"User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7)"}
        )
        with urllib.request.urlopen(req, timeout=3.5) as resp:
            xml_bytes = resp.read()
        root = ET.fromstring(xml_bytes)
        channel = root.find("channel")
        if channel is not None:
            for idx, item in enumerate(channel.findall("item")[:limit]):
                raw_title = item.findtext("title") or ""
                link = item.findtext("link") or ""
                pub_date = item.findtext("pubDate") or ""
                source_el = item.find("source")
                source_name = source_el.text if source_el is not None else "Google News India"
                source_url = source_el.get("url") if source_el is not None else "https://news.google.com"

                # Clean "- Source" from title if present
                clean_title = raw_title.rsplit(" - ", 1)[0] if " - " in raw_title else raw_title
                # Format date cleanly
                short_date = pub_date[:16] if len(pub_date) >= 16 else pub_date

                live_items.append({
                    "id": f"live-{cluster_id}-{idx}",
                    "cluster_id": cluster_id,
                    "facility_id": None,
                    "title": clean_title,
                    "source": f"{source_name} (Live Feed)",
                    "date": short_date,
                    "category": "Live Breaking News",
                    "sentiment": "Live",
                    "summary": f"Real-time news coverage published by {source_name}. Click 'Read Original Article' to open the live report.",
                    "economic_impact_tag": "Live Market & Policy Signal",
                    "url": link,
                    "gov_url": source_url,
                    "gov_label": f"{source_name} Publisher Home",
                    "is_live": True
                })
    except Exception:
        # Gracefully return empty list if offline or sandboxed
        pass
    return live_items


class GeoDCHandler(SimpleHTTPRequestHandler):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=STATIC_DIR, **kwargs)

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
            clusters = load_json("clusters.json")
            cluster_id = query.get("cluster_id", [None])[0]
            facility_id = query.get("facility_id", [None])[0]
            category = query.get("category", [None])[0]
            search = query.get("search", [None])[0]
            include_live = query.get("live", ["true"])[0] == "true"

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

            # Attempt to enrich with live Google News RSS items
            if include_live:
                rss_q = "India data center investment power water"
                if cluster_id and cluster_id != "all":
                    c_obj = next((c for c in clusters if c["id"] == cluster_id), None)
                    if c_obj and c_obj.get("rss_query"):
                        rss_q = c_obj["rss_query"]
                if search:
                    rss_q = f"{search} India data center"
                live_rss = fetch_live_google_news_rss(rss_q, cluster_id=cluster_id or "all", limit=5)
                # Prepend or append live items
                filtered = filtered + live_rss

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

        if path == "/":
            self.path = "/index.html"
        return super().do_GET()

    def do_POST(self):
        parsed = urllib.parse.urlparse(self.path)
        path = parsed.path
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
        self.wfile.write(json.dumps({"error": "Endpoint not found"}).encode("utf-8"))

def run_server(port=8050):
    server_address = ("0.0.0.0", port)
    httpd = ThreadingHTTPServer(server_address, GeoDCHandler)
    print(f"============================================================")
    print(f" India Data Centre Economic Observatory Online")
    print(f" URL: http://localhost:{port}")
    print(f"============================================================")
    try:
        httpd.serve_forever()
    except KeyboardInterrupt:
        print("\nStopping server...")
        httpd.server_close()

if __name__ == "__main__":
    port = int(os.environ.get("PORT", 8050))
    run_server(port)
