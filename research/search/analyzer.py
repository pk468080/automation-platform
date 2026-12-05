from urllib.parse import urlparse


def get_domain(url):
    url = url.strip()

    if "://" not in url:
        url = "https://" + url

    parsed = urlparse(url)
    domain = parsed.hostname or ""

    return domain.lower().removeprefix("www.")


def analyze_results(keyword, target, urls):
    target_domain = get_domain(target)
    results = []
    target_position = None

    if not target_domain:
        raise ValueError("Invalid target website.")

    for position, url in enumerate(urls, start=1):
        domain = get_domain(url)
        is_target = domain == target_domain

        if is_target and target_position is None:
            target_position = position

        results.append({
            "position": position,
            "url": url,
            "domain": domain,
            "type": "Target" if is_target else "Competitor"
        })

    return {
        "keyword": keyword,
        "target": target,
        "target_position": target_position,
        "total_results": len(results),
        "results": results
    }
