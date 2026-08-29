from urllib.parse import urlparse
def normalize_citation(url, title=""):
    parsed = urlparse(str(url))
    return {"title": title or parsed.netloc, "url": str(url), "valid": parsed.scheme in {"http", "https"}}
