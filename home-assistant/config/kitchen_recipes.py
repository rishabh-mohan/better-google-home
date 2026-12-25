"""Add recipes to Mealie for the kitchen display. Arguments are URL-encoded so spoken words cannot become options.

  kitchen_recipes.py save WORDS      find a recipe online and import the first good one
  kitchen_recipes.py add json:JSON        {"name", "ingredients": [...], "steps": [...]}
  kitchen_recipes.py undo            remove the recipe this script added last (within a day)
  kitchen_recipes.py newest          name of the newest recipe
Prints one JSON object.
"""
import json, os, re, sys, time
from urllib.parse import unquote, urlsplit

import requests

HERE = os.path.dirname(os.path.abspath(__file__))
MEALIE = "http://a0d7b954-mealie:9000/api"
SEARCH = "http://local-searxng:8080/search"
LAST = os.path.join(HERE, ".kitchen_recipes_last.json")
SKIP = ("youtube.", "facebook.", "instagram.", "pinterest.", "tiktok.", "reddit.", "wikipedia.", "amazon.", "quora.")
with open(os.path.join(HERE, ".kitchen_mealie_token")) as f:
    HEAD = {"Authorization": "Bearer " + f.read().strip()}


def api(method, path, **kw):
    r = requests.request(method, MEALIE + path, headers=HEAD, timeout=kw.pop("timeout", 20), **kw)
    r.raise_for_status()
    return r.json() if r.content else None


FRACTIONS = {1/8: "1/8", 1/4: "1/4", 1/3: "1/3", 3/8: "3/8", 1/2: "1/2", 5/8: "5/8", 2/3: "2/3", 3/4: "3/4", 7/8: "7/8"}


def tidy(text):
    """2.3333332538605 cups -> 2 1/3 cups"""
    def one(m):
        whole, part = int(m[1]), float("0." + m[2])
        for value, words in FRACTIONS.items():
            if abs(part - value) < 0.006:
                return f"{whole} {words}" if whole else words
        return m[0] if len(m[2]) < 3 else f"{whole + part:.2f}".rstrip("0").rstrip(".")
    return re.sub(r"(?<![\d.])(\d+)\.(\d+)(?![\d.])", one, text)


def remember(slug, name):
    with open(LAST, "w") as f:
        json.dump({"slug": slug, "name": name, "at": time.time()}, f)


def save(words):
    words = re.sub(r"\brecipes?\b", "", words).strip()
    seen, links = set(), []
    for engines in ("startpage,bing", "", "bing"):
        try:
            found = requests.get(SEARCH, params={"q": words + " recipe", "format": "json", "engines": engines}, timeout=8).json()
        except (requests.RequestException, ValueError):
            continue
        for x in found.get("results", []):
            host = (urlsplit(x["url"]).hostname or "").removeprefix("www.")
            if host and host not in seen and not any(s in host + "." for s in SKIP):
                seen.add(host)
                links.append((host, x["url"]))
        if len(links) >= 4:
            break
    end = time.time() + 40
    for host, url in links[:8]:
        if time.time() > end:
            break
        try:
            slug = api("POST", "/recipes/create/url", json={"url": url, "includeTags": False})
            r = api("GET", "/recipes/" + slug)
        except requests.RequestException:
            continue
        ing = [i for i in r.get("recipeIngredient") or [] if (i.get("display") or i.get("note") or "").strip()]
        steps = [s for s in r.get("recipeInstructions") or [] if len((s.get("text") or "").strip()) > 10]
        if len(ing) >= 3 and steps and "could not detect" not in json.dumps(r).lower():
            for i in ing:
                for k in ("note", "display", "originalText"):
                    if isinstance(i.get(k), str):
                        i[k] = tidy(i[k])
            try:
                api("PUT", "/recipes/" + slug, json=r)
            except requests.RequestException:
                pass  # the recipe is saved either way, only less tidy
            remember(slug, r["name"])
            return {"name": r["name"], "slug": slug, "source": host, "ingredients": len(ing), "steps": len(steps)}
        api("DELETE", "/recipes/" + slug)
    return {"error": "no usable recipe found"}


def add(raw):
    d = json.loads(raw.removeprefix("json:"))
    lines = lambda v: [str(x).strip() for x in (v if isinstance(v, list) else re.split(r"[\n;]+", v or "")) if str(x).strip()]
    name, ing, steps = str(d.get("name") or "").strip()[:120], lines(d.get("ingredients")), lines(d.get("steps"))
    if not name or not (ing or steps):
        return {"error": "a recipe needs a name, and ingredients or steps"}
    slug = api("POST", "/recipes", json={"name": name})
    r = api("GET", "/recipes/" + slug)
    r["recipeIngredient"] = [{"note": i, "display": i} for i in ing]
    r["recipeInstructions"] = [{"text": s} for s in steps]
    api("PUT", "/recipes/" + slug, json=r)
    remember(slug, r["name"])
    return {"name": r["name"], "slug": slug, "ingredients": len(ing), "steps": len(steps)}


def undo():
    try:
        with open(LAST) as f:
            last = json.load(f)
    except (OSError, ValueError):
        return {"error": "nothing to remove"}
    if time.time() - last["at"] > 86400:
        return {"error": "nothing added in the last day"}
    api("DELETE", "/recipes/" + last["slug"])
    os.remove(LAST)
    return {"name": last["name"]}


def newest():
    items = api("GET", "/recipes", params={"perPage": 5, "orderBy": "created_at", "orderDirection": "desc"})["items"]
    return {"name": items[0]["name"], "names": [i["name"] for i in items]} if items else {"error": "the cookbook is empty"}


what, arg = sys.argv[1], unquote(sys.argv[2]) if len(sys.argv) > 2 else ""
try:
    print(json.dumps({"save": lambda: save(arg), "add": lambda: add(arg), "undo": undo, "newest": newest}[what]()))
except requests.RequestException as e:
    print(json.dumps({"error": "the cookbook did not answer", "detail": str(e)[:200]}))
