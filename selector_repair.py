"""Read a product list with cached CSS selectors; when they stop validating, ask Claude once for new ones.

GL_API_TOKEN=... ANTHROPIC_API_KEY=... uv run python selector_repair.py <profile_id> <url> <cache.json>
"""
import json
import os
import re
import sys
from typing import Optional

import anthropic
import httpx
from playwright.sync_api import sync_playwright
from pydantic import BaseModel, Field, field_validator

profile, url, cache_path = sys.argv[1], sys.argv[2], sys.argv[3]
token = os.environ["GL_API_TOKEN"]
STOCK = {"in stock", "low stock", "out of stock"}


class Field_(BaseModel):  # one field inside a product row
    css: str = Field(description="CSS selector relative to the row element")
    attr: Optional[str] = Field(None, description="Attribute to read instead of the text, if the value is in an attribute")


class Selectors(BaseModel):
    row: str = Field(description="CSS selector that matches every product row or card")
    name: Field_
    price: Field_
    rating: Field_
    stock: Field_


class Product(BaseModel):  # the schema every extracted row must pass
    name: str = Field(min_length=1)
    price: float = Field(gt=0)
    rating: float = Field(ge=0, le=5)
    stock: str

    @field_validator("stock")
    @classmethod
    def known_stock(cls, v):
        if v.strip().lower() not in STOCK:
            raise ValueError(f"unknown stock value {v!r}")
        return v.strip()


def number(text):
    m = re.search(r"\d+(?:\.\d+)?", (text or "").replace(",", ""))
    return float(m.group()) if m else None


def extract(page, sel):
    rows = []
    for el in page.query_selector_all(sel.row):
        vals = {}
        for key in ("name", "price", "rating", "stock"):
            f = getattr(sel, key)
            node = el.query_selector(f.css)
            raw = (node.get_attribute(f.attr) if f.attr else node.inner_text()) if node else None
            vals[key] = number(raw) if key in ("price", "rating") else (raw or "").strip()
        rows.append(Product(**vals))  # raises if a row breaks the schema
    if not rows:
        raise ValueError("selectors matched no rows")
    return rows


def ask_claude(page):
    html = page.evaluate("""() => { const b = document.body.cloneNode(true);
        b.querySelectorAll('script,style,svg,noscript').forEach(e => e.remove()); return b.innerHTML; }""")
    prompt = ("Return CSS selectors for this product list. Each product needs name, price, rating, and stock "
              "(availability). Use attr when a value sits in an attribute.\n\n" + html[:60000])
    try:
        resp = anthropic.Anthropic().messages.parse(
            model="claude-haiku-5-5", max_tokens=16000, output_config={"effort": "low"},
            messages=[{"role": "user", "content": prompt}], output_format=Selectors)
        if resp.stop_reason != "end_turn" or resp.parsed_output is None:
            raise RuntimeError(f"no selectors returned: {resp.stop_reason}")
        return resp.parsed_output, {"model": "claude-haiku-5-5", "input_tokens": resp.usage.input_tokens,
                                    "output_tokens": resp.usage.output_tokens}
    except anthropic.BadRequestError as e:  # e.g. no API credit: fall back to OpenAI
        if "credit balance" not in str(e):
            raise
    import openai
    resp = openai.OpenAI().responses.parse(model="gpt-5.4-mini", input=prompt, text_format=Selectors)
    if resp.output_parsed is None:
        raise RuntimeError("no selectors returned")
    return resp.output_parsed, {"model": "gpt-5.4-mini", "input_tokens": resp.usage.input_tokens,
                                "output_tokens": resp.usage.output_tokens}


session = httpx.post(f"https://api.gologin.com/browser/{profile}/web", json={},
                     headers={"Authorization": f"Bearer {token}"}, timeout=60).raise_for_status()
llm_calls, usage = 0, []
try:
    with sync_playwright() as pw:
        browser = pw.chromium.connect_over_cdp(
            f"wss://cloudbrowser.gologin.com/connect?token={token}&profile={profile}", no_defaults=True, timeout=90_000)
        context = browser.contexts[0]
        page = context.pages[0] if context.pages else context.new_page()
        page.goto(url, wait_until="domcontentloaded")
        try:  # 1) cached selectors, no LLM call
            sel = Selectors(**json.load(open(cache_path)))
            rows = extract(page, sel)
        except Exception as cached_error:  # 2) no cache, or the page changed: one repair call, then re-validate
            print("repair needed:", str(cached_error).splitlines()[0][:120])
            sel, u = ask_claude(page)
            llm_calls += 1
            usage.append(u)
            rows = extract(page, sel)  # fail loudly if the new selectors don't validate either
            json.dump(sel.model_dump(), open(cache_path, "w"), indent=1)
        print(json.dumps({"rows": [r.model_dump() for r in rows], "llm_calls": llm_calls, "usage": usage,
                          "selectors": sel.model_dump()}))
        browser.close()
finally:
    httpx.delete(f"https://api.gologin.com/browser/{profile}/web",
                 headers={"Authorization": f"Bearer {token}"}, timeout=60)
