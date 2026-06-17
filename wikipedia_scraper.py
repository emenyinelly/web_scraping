import requests
from bs4 import BeautifulSoup
from urllib.parse import urljoin, urlparse


# Instruction 1 — Get and parse HTML content

def get_html(url: str) -> BeautifulSoup:
    """
    Fetch a Wikipedia page and return a BeautifulSoup object.
    Raises an exception if the request fails.
    """
    headers = {
        "User-Agent": (
            "Mozilla/5.0 (compatible; WikiScraper/1.0; "
            "educational project)"
        )
    }

    response = requests.get(url, headers=headers, timeout=10)
    response.raise_for_status()                      # raises on 4xx / 5xx

    soup = BeautifulSoup(response.text, "html.parser")
    return soup


# Instruction 2 — Extract article title

def get_title(soup: BeautifulSoup) -> str:
    """
    Extract the article title from the <h1> tag with id='firstHeading'.
    Falls back to the <title> tag if not found.
    """
    heading = soup.find("h1", id="firstHeading")
    if heading:
        return heading.get_text(strip=True)

    # Fallback — strip " - Wikipedia" suffix from <title>
    title_tag = soup.find("title")
    if title_tag:
        return title_tag.get_text(strip=True).replace(" - Wikipedia", "")

    return "Title not found"


# Instruction 3 — Extract headings mapped to their paragraphs

def get_content(soup: BeautifulSoup) -> dict:
    """
    Walk through the article body and map each section heading (h2, h3)
    to a list of its paragraph texts.

    Returns a dict like:
        {
            "Introduction": ["para1 text", "para2 text", ...],
            "History":      ["para3 text", ...],
            ...
        }
    """
    content_div = soup.find("div", id="mw-content-text")
    if not content_div:
        return {}

    sections: dict = {}
    current_heading = "Introduction"     # paragraphs before the first heading
    sections[current_heading] = []

    # Iterate over every direct/nested tag in the article body
    for tag in content_div.find_all(["h2", "h3", "p"]):

        if tag.name in ("h2", "h3"):
            # Strip the [edit] link text Wikipedia injects into headings
            heading_text = tag.get_text(strip=True).replace("[edit]", "").strip()
            if heading_text and heading_text not in ("Contents", "Navigation menu"):
                current_heading = heading_text
                if current_heading not in sections:
                    sections[current_heading] = []

        elif tag.name == "p":
            paragraph = tag.get_text(strip=True)
            # Skip empty paragraphs and citation-only lines
            if paragraph and len(paragraph) > 20:
                sections[current_heading].append(paragraph)

    # Remove headings that ended up with no paragraphs
    sections = {k: v for k, v in sections.items() if v}

    return sections


# Instruction 4 — Collect every internal Wikipedia link

def get_links(soup: BeautifulSoup, base_url: str = "https://en.wikipedia.org") -> list:
    """
    Collect every hyperlink that points to another Wikipedia article
    (i.e. href starts with /wiki/ and is not a file, help, or special page).

    Returns a sorted list of unique absolute URLs.
    """
    excluded_prefixes = (
        "/wiki/File:",
        "/wiki/Help:",
        "/wiki/Special:",
        "/wiki/Wikipedia:",
        "/wiki/Talk:",
        "/wiki/Category:",
        "/wiki/Template:",
        "/wiki/Portal:",
    )

    content_div = soup.find("div", id="mw-content-text")
    if not content_div:
        return []

    links = set()

    for anchor in content_div.find_all("a", href=True):
        href = anchor["href"]

        if href.startswith("/wiki/") and not any(
            href.startswith(prefix) for prefix in excluded_prefixes
        ):
            full_url = urljoin(base_url, href)
            links.add(full_url)

    return sorted(links)


# Instruction 5 — Master function wrapping everything

def scrape_wikipedia(url: str) -> dict:
    """
    Accept any Wikipedia URL and return a consolidated dictionary containing:
        - url        : the original URL
        - title      : article title
        - content    : {heading: [paragraphs]} mapping
        - links      : list of internal Wikipedia links
        - stats      : summary counts
    """
    print(f"\nScraping: {url}")
    print("=" * 60)

    # Step 1 — fetch and parse
    soup = get_html(url)

    # Step 2 — title
    title = get_title(soup)

    # Step 3 — structured content
    content = get_content(soup)

    # Step 4 — internal links
    base_url = f"{urlparse(url).scheme}://{urlparse(url).netloc}"
    links = get_links(soup, base_url)

    # Step 5 — build stats summary
    total_paragraphs = sum(len(paras) for paras in content.values())

    result = {
        "url"     : url,
        "title"   : title,
        "content" : content,
        "links"   : links,
        "stats"   : {
            "sections"         : len(content),
            "total_paragraphs" : total_paragraphs,
            "total_links"      : len(links),
        }
    }

    return result


# Instruction 6 — Test on a Wikipedia page of choice

def display_results(data: dict, max_paragraphs: int = 2, max_links: int = 10):
    """Pretty-print the scraped results in a readable format."""

    print(f"\n  TITLE   :  {data['title']}")
    print(f"  URL     :  {data['url']}")
    print(f"\n  STATS")
    print(f"    Sections         : {data['stats']['sections']}")
    print(f"    Total paragraphs : {data['stats']['total_paragraphs']}")
    print(f"    Internal links   : {data['stats']['total_links']}")

    print(f"\n{'─' * 60}")
    print("  CONTENT PREVIEW  (first 2 paragraphs per section)")
    print(f"{'─' * 60}")

    for heading, paragraphs in data["content"].items():
        print(f"\n  [{heading}]")
        for para in paragraphs[:max_paragraphs]:
            # Truncate long paragraphs for display
            preview = para[:300] + "..." if len(para) > 300 else para
            print(f"    {preview}")

    print(f"\n{'─' * 60}")
    print(f"  INTERNAL LINKS SAMPLE  (first {max_links})")
    print(f"{'─' * 60}")

    for link in data["links"][:max_links]:
        print(f"    {link}")

    print(f"\n  ... and {data['stats']['total_links'] - max_links} more links.")


# Run 

if __name__ == "__main__":
    test_url = "https://en.wikipedia.org/wiki/Python_(programming_language)"

    result = scrape_wikipedia(test_url)
    display_results(result, max_paragraphs=2, max_links=10)
