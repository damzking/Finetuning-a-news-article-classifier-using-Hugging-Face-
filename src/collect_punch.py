from __future__ import annotations

import argparse
import csv
import html
import json
import re
import sys
import time
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Iterable
from urllib.parse import urlparse
from urllib.robotparser import RobotFileParser
from xml.etree import ElementTree

import requests
from bs4 import BeautifulSoup


BASE_URL = "https://punchng.com"
SITEMAP_URL = f"{BASE_URL}/sitemap_index.xml"
USER_AGENT = "NigerianNewsSentimentResearch/0.1 (educational, low-rate collector)"
DISCOVERY_PAGES = (
    f"{BASE_URL}/",
    f"{BASE_URL}/all-posts/",
    f"{BASE_URL}/topics/news/",
    f"{BASE_URL}/topics/featured/",
    f"{BASE_URL}/topics/metro-plus/",
    f"{BASE_URL}/topics/business/",
    f"{BASE_URL}/topics/sports/",
    f"{BASE_URL}/topics/politics/",
    f"{BASE_URL}/topics/education/",
    f"{BASE_URL}/topics/editorial/",
    f"{BASE_URL}/topics/opinion/",
    f"{BASE_URL}/topics/columns/",
)
NON_ARTICLE_PATHS = {
    "",
    "all-posts",
    "about-us",
    "advertise-with-us",
    "contact",
    "casino",
    "casino-online",
    "privacy-policy",
    "search-page",
    "subscribe",
}


@dataclass
class Article:
    title: str
    text: str
    source: str
    author: str
    published_at: str
    section: str
    url: str
    include: str = "yes"
    label: str = ""
    annotation_notes: str = ""


def clean_text(value: str) -> str:
    return re.sub(r"\s+", " ", html.unescape(value)).strip()


def json_ld_objects(soup: BeautifulSoup) -> Iterable[dict]:
    for script in soup.select('script[type="application/ld+json"]'):
        try:
            value = json.loads(script.get_text())
        except (json.JSONDecodeError, TypeError):
            continue
        values = value if isinstance(value, list) else [value]
        for item in values:
            if not isinstance(item, dict):
                continue
            graph = item.get("@graph", [])
            if isinstance(graph, list):
                yield from (entry for entry in graph if isinstance(entry, dict))
            yield item


def find_article_schema(soup: BeautifulSoup) -> dict:
    article_types = {"Article", "NewsArticle", "ReportageNewsArticle"}
    for item in json_ld_objects(soup):
        item_type = item.get("@type", "")
        types = set(item_type if isinstance(item_type, list) else [item_type])
        if types & article_types:
            return item
    return {}


def author_name(value: object) -> str:
    if isinstance(value, str):
        return clean_text(value)
    if isinstance(value, dict):
        return clean_text(str(value.get("name", "")))
    if isinstance(value, list):
        return ", ".join(filter(None, (author_name(item) for item in value)))
    return ""


def extract_opening_paragraphs(html_text: str, limit: int) -> str:
    match = re.search(
        r'<div[^>]+class=["\'][^"\']*\bpost-content\b[^"\']*["\'][^>]*>',
        html_text,
        flags=re.IGNORECASE,
    )
    if not match:
        return ""

    chunks = re.split(
        r"<p(?:\s[^>]*)?>",
        html_text[match.end() :],
        flags=re.IGNORECASE,
    )[1:]
    paragraphs: list[str] = []
    for chunk in chunks:
        text = clean_text(BeautifulSoup(chunk, "html.parser").get_text(" ", strip=True))
        if text:
            paragraphs.append(text)
        if len(paragraphs) >= limit:
            break
    return "\n".join(paragraphs)


def extract_body(
    soup: BeautifulSoup,
    schema: dict,
    paragraph_limit: int = 0,
    html_text: str = "",
) -> str:
    if paragraph_limit and html_text:
        opening = extract_opening_paragraphs(html_text, paragraph_limit)
        if opening:
            return opening

    selectors = (
        "article .post-content",
        "article .entry-content",
        ".post-content",
        ".entry-content",
        "article",
    )
    for selector in selectors:
        container = soup.select_one(selector)
        if not container:
            continue
        paragraphs = [
            clean_text(node.get_text(" ", strip=True))
            for node in container.select("p")
            if not node.select_one("p")
        ]
        paragraphs = [paragraph for paragraph in paragraphs if paragraph]
        if paragraph_limit:
            paragraphs = paragraphs[:paragraph_limit]
        text = "\n".join(paragraphs)
        if text and (paragraph_limit or len(text) >= 200):
            return text

    schema_body = schema.get("articleBody")
    if isinstance(schema_body, str) and schema_body.strip():
        body = clean_text(schema_body)
        if paragraph_limit:
            return body
        return body
    return ""


def parse_article(
    html: str,
    url: str,
    include_text: bool = False,
    paragraph_limit: int = 0,
) -> Article:
    soup = BeautifulSoup(html, "html.parser")
    schema = find_article_schema(soup)

    heading = soup.select_one("h1")
    title = clean_text(
        str(schema.get("headline", ""))
        or (heading.get_text(" ", strip=True) if heading else "")
    )
    if not title:
        raise ValueError(f"No article title found at {url}")

    section = schema.get("articleSection", "")
    if isinstance(section, list):
        section = ", ".join(str(item) for item in section)

    return Article(
        title=title,
        text=(
            extract_body(soup, schema, paragraph_limit, html)
            if include_text or paragraph_limit
            else ""
        ),
        source="Punch",
        author=author_name(schema.get("author")),
        published_at=clean_text(str(schema.get("datePublished", ""))),
        section=clean_text(str(section)),
        url=url,
    )


def parse_sitemap_urls(xml_text: str) -> tuple[list[str], bool]:
    root = ElementTree.fromstring(xml_text)
    urls = [
        clean_text(node.text or "")
        for node in root.findall(".//{*}loc")
        if clean_text(node.text or "")
    ]
    is_index = root.tag.endswith("sitemapindex")
    return urls, is_index


def article_links_from_html(html: str) -> list[str]:
    soup = BeautifulSoup(html, "html.parser")
    links: list[str] = []
    seen: set[str] = set()
    for anchor in soup.select('a[href^="https://punchng.com/"]'):
        url = str(anchor.get("href", "")).split("#", 1)[0].split("?", 1)[0]
        parsed = urlparse(url)
        path = parsed.path.strip("/")
        first_part = path.split("/", 1)[0]
        if (
            not path
            or first_part in NON_ARTICLE_PATHS
            or first_part in {"author", "category", "tags", "topics", "type"}
            or url.lower().endswith((".jpg", ".jpeg", ".png", ".pdf"))
        ):
            continue
        normalized = url.rstrip("/") + "/"
        if normalized not in seen:
            seen.add(normalized)
            links.append(normalized)
    return links


class PunchCollector:
    def __init__(
        self,
        delay: float,
        include_text: bool,
        paragraph_limit: int = 0,
    ) -> None:
        self.delay = delay
        self.include_text = include_text
        self.paragraph_limit = paragraph_limit
        self.session = requests.Session()
        self.session.headers.update({"User-Agent": USER_AGENT})
        self.robots = RobotFileParser(f"{BASE_URL}/robots.txt")
        self.robots.set_url(f"{BASE_URL}/robots.txt")
        self.robots.read()

    def get(self, url: str) -> str:
        if not self.robots.can_fetch(USER_AGENT, url):
            raise PermissionError(f"robots.txt does not permit fetching {url}")
        response = self.session.get(url, timeout=30)
        response.raise_for_status()
        return response.text

    def discover_urls(self, limit: int) -> list[str]:
        article_urls: list[str] = []
        seen: set[str] = set()
        candidate_limit = max(limit * 2, limit + 50)

        try:
            sitemap_entries, is_index = parse_sitemap_urls(self.get(SITEMAP_URL))
            sitemap_urls = sitemap_entries if is_index else [SITEMAP_URL]

            # Newer post sitemaps are normally listed last by WordPress/Yoast.
            for sitemap_url in reversed(sitemap_urls):
                if "post-sitemap" not in sitemap_url:
                    continue
                urls, _ = parse_sitemap_urls(self.get(sitemap_url))
                for url in reversed(urls):
                    parsed = urlparse(url)
                    if parsed.netloc not in {"punchng.com", "www.punchng.com"}:
                        continue
                    normalized = url.rstrip("/") + "/"
                    if normalized not in seen:
                        seen.add(normalized)
                        article_urls.append(normalized)
                    if len(article_urls) >= candidate_limit:
                        return article_urls
        except (requests.RequestException, ElementTree.ParseError) as error:
            print(f"Sitemap unavailable ({error}); using section pages.")

        for page_number, page_url in enumerate(DISCOVERY_PAGES):
            try:
                links = article_links_from_html(self.get(page_url))
            except requests.RequestException as error:
                print(f"Discovery page unavailable ({page_url}): {error}")
                continue
            for url in links:
                if url not in seen:
                    seen.add(url)
                    article_urls.append(url)
                if len(article_urls) >= candidate_limit:
                    return article_urls
            if page_number < len(DISCOVERY_PAGES) - 1:
                time.sleep(self.delay)
        return article_urls

    def collect(self, limit: int) -> list[Article]:
        articles: list[Article] = []
        seen_titles: set[str] = set()
        target = limit + max(20, limit // 10)
        candidates = self.discover_urls(target)
        for index, url in enumerate(candidates, start=1):
            try:
                article = parse_article(
                    self.get(url),
                    url,
                    self.include_text,
                    self.paragraph_limit,
                )
            except (requests.RequestException, ValueError) as error:
                print(f"[candidate {index}] skipped {url}: {error}")
                continue
            normalized_title = article.title.casefold()
            if normalized_title in seen_titles:
                print(f"[candidate {index}] skipped duplicate: {article.title}")
                continue
            if self.paragraph_limit and not article.text:
                print(f"[candidate {index}] skipped empty excerpt: {url}")
                continue
            if not article.published_at:
                print(f"[candidate {index}] skipped undated article: {url}")
                continue
            seen_titles.add(normalized_title)
            articles.append(article)
            print(f"[{len(articles)}/{target}] {article.title}")
            if len(articles) >= target:
                break
            time.sleep(self.delay)
        articles.sort(key=lambda article: article.published_at, reverse=True)
        return articles[:limit]


def write_csv(articles: list[Article], output: Path) -> None:
    output.parent.mkdir(parents=True, exist_ok=True)
    fields = list(Article.__dataclass_fields__)
    with output.open("w", encoding="utf-8-sig", newline="") as file:
        writer = csv.DictWriter(file, fieldnames=fields)
        writer.writeheader()
        writer.writerows(asdict(article) for article in articles)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Collect Punch article metadata.")
    parser.add_argument("--limit", type=int, default=200)
    parser.add_argument("--delay", type=float, default=1.5)
    parser.add_argument(
        "--output",
        type=Path,
        default=Path("data/raw/punch_articles.csv"),
    )
    parser.add_argument(
        "--include-text",
        action="store_true",
        help="Store article bodies for permitted private research use.",
    )
    parser.add_argument(
        "--paragraphs",
        type=int,
        default=0,
        help="Store only the first N paragraphs instead of the full body.",
    )
    return parser


def main() -> None:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    args = build_parser().parse_args()
    if args.limit < 1:
        raise SystemExit("--limit must be at least 1")
    if args.delay < 1:
        raise SystemExit("--delay must be at least 1 second")
    if args.paragraphs < 0:
        raise SystemExit("--paragraphs cannot be negative")
    if args.include_text and args.paragraphs:
        raise SystemExit("Use either --include-text or --paragraphs, not both")

    collector = PunchCollector(
        delay=args.delay,
        include_text=args.include_text,
        paragraph_limit=args.paragraphs,
    )
    articles = collector.collect(args.limit)
    write_csv(articles, args.output)
    print(f"Wrote {len(articles)} articles to {args.output}")


if __name__ == "__main__":
    main()
