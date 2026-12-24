# Browse AI review: scripts

The scripts from the Gologin article [Browse AI review](https://gologin.com/blog/browse-ai-review/).

Scripts by [Satyam Tripathi](https://gologin.com/author/satyam-tripathi/) ([@triposat](https://github.com/triposat)). Maintained by [Gologin](https://gologin.com), which makes the Cloud Browser that the scripts use.

| File | What it does |
|---|---|
| `signin_once.py` | Opens an account page in a Gologin Cloud Browser profile. A person signs in once through Live View, and later runs reuse the session |
| `selector_repair.py` | Reads a product list with cached CSS selectors, and asks an LLM for new ones when they stop working |
| `demo_shop.py` | Serves the demo shop in its original and redesigned layouts, to try `selector_repair.py` |

## Set up

You need Python 3.10 or later, a [Gologin API token](https://gologin.com/cloud-browser/), and the ID of a Gologin profile. In the Gologin app, create the token under **API & MCP** > **API** > **New Token**. You don't need `playwright install`, because the browser runs in Gologin's cloud.

Download the scripts:

```bash
git clone https://github.com/GologinLabs/browse-ai-review-scripts
cd browse-ai-review-scripts
```

On macOS or Linux:

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
export GL_API_TOKEN="YOUR_API_TOKEN"
```

On Windows, in PowerShell:

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
$env:GL_API_TOKEN = "YOUR_API_TOKEN"
```

## Sign in once

```bash
python signin_once.py PROFILE_ID ACCOUNT_PAGE_URL
```

On the first run, open the printed Live View link and sign in, including any 2FA code. The link gives control of the browser until the session ends, so share it only with the person who signs in. Use the script only in accounts whose owners have authorized it.

## Repair selectors after a redesign

`selector_repair.py` also needs an [Anthropic API key](https://platform.claude.com/), set as `ANTHROPIC_API_KEY`. It expects a product list with a name, price, rating, and stock status.

The cloud browser can't open `localhost`, so the demo shop needs a public URL. We used a temporary [Cloudflare tunnel](https://developers.cloudflare.com/tunnel/get-started/quick-tunnels/). Run each command in its own terminal, and stop both when you finish:

```bash
python demo_shop.py
```

```bash
cloudflared tunnel --url http://localhost:8787
```

Then use the URL that `cloudflared` prints:

```bash
python selector_repair.py PROFILE_ID YOUR_TUNNEL_URL/original cache.json
python selector_repair.py PROFILE_ID YOUR_TUNNEL_URL/redesign cache.json
```

The first command writes the selectors to `cache.json`. The second finds that they no longer match, and repairs them with one LLM call. Run the second command again, and it makes no LLM call.

If the Anthropic account has no credit, the script tries OpenAI instead, which needs `OPENAI_API_KEY`. Every result in the article came from Claude Haiku 5.5.

## Sample outputs

Profile IDs, session IDs, and demo URLs are placeholders.

| File in `sample_outputs` | What it shows |
|---|---|
| `signin_once.txt` | The first 2 runs on our 2FA demo site |
| `selector_repair.txt` | 4 runs on the demo shop, trimmed to 2 products each. These runs used the OpenAI fallback |
| `selector_repair_article_runs.jsonl` | The 5 runs in the article's table, with Claude Haiku 5.5. `correct` counts the products that matched the known values |

## License

[MIT](LICENSE)
