"""Serve the 12-product demo shop in its original and redesigned layouts, to try selector_repair.py.

python demo_shop.py [port]
/original and /redesign list the same products and prices with different HTML.
"""
import sys
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

PRODUCTS = [
    ("Trail Runner 3", 89.00, 4.6, "In stock"), ("Harbor Rain Jacket", 129.50, 4.2, "Low stock"),
    ("Summit Daypack 22L", 64.99, 4.8, "In stock"), ("Coastline Sandals", 39.00, 3.9, "Out of stock"),
    ("Ridge Fleece", 74.25, 4.4, "In stock"), ("Canyon Water Bottle", 19.95, 4.7, "In stock"),
    ("Aurora Headlamp", 34.00, 4.5, "Low stock"), ("Meadow Sun Hat", 27.50, 4.1, "In stock"),
    ("Glacier Gloves", 44.99, 4.3, "Out of stock"), ("Delta Trekking Poles", 99.00, 4.6, "In stock"),
    ("Pine Camp Mug", 14.00, 4.9, "In stock"), ("Basin Dry Bag 10L", 24.75, 4.0, "Low stock"),
]


def shop_html(layout):
    if layout == "original":
        body = "".join(f'<tr class="product-row"><td class="p-name">{n}</td><td class="p-price">${p:.2f}</td>'
                       f'<td class="p-rating">{r} / 5</td><td class="p-stock">{s}</td></tr>' for n, p, r, s in PRODUCTS)
        main = ('<table class="product-table"><thead><tr><th>Product</th><th>Price</th><th>Rating</th><th>Availability</th>'
                '</tr></thead><tbody>' + body + '</tbody></table>')
    else:  # redesign: same products and prices, new markup and field order
        main = '<div class="catalog-grid">' + "".join(
            f'<article class="tile"><div class="tile__meta"><span class="badge">{s}</span>'
            f'<span class="stars" aria-label="{r} out of 5">{"&#9733;" * round(r)}</span></div>'
            f'<h3 class="tile__title">{n}</h3><p class="tile__cost">USD {p:.2f}</p></article>' for n, p, r, s in PRODUCTS) + '</div>'
    return ('<!doctype html><html><head><meta charset="utf-8"><title>Trailhead Outfitters</title></head><body>'
            '<h1>Trailhead Outfitters: all products</h1>' + main + '</body></html>')


class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        layout = self.path.strip("/")
        found = layout in ("original", "redesign")
        body = (shop_html(layout) if found else "Open /original or /redesign").encode()
        self.send_response(200 if found else 404)
        self.send_header("content-type", "text/html; charset=utf-8")
        self.send_header("content-length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)


if __name__ == "__main__":
    port = int(sys.argv[1]) if len(sys.argv) > 1 else 8787
    print(f"Demo shop on http://127.0.0.1:{port}/original and /redesign", flush=True)
    ThreadingHTTPServer(("127.0.0.1", port), Handler).serve_forever()
