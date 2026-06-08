import unittest

from src.collect_punch import (
    article_links_from_html,
    parse_article,
    parse_sitemap_urls,
)


class ParseArticleTests(unittest.TestCase):
    def test_parses_news_article_json_ld(self) -> None:
        html = """
        <html><head>
        <script type="application/ld+json">
        {
          "@type": "NewsArticle",
          "headline": "A sample Punch headline",
          "datePublished": "2026-06-08T07:11:00+01:00",
          "articleSection": ["News"],
          "author": {"@type": "Person", "name": "Ada Reporter"},
          "articleBody": "This is a sufficiently clear sample article body."
        }
        </script>
        </head><body><h1>Fallback headline</h1></body></html>
        """
        article = parse_article(
            html,
            "https://punchng.com/sample/",
            include_text=True,
        )
        self.assertEqual(article.title, "A sample Punch headline")
        self.assertEqual(article.author, "Ada Reporter")
        self.assertEqual(article.section, "News")
        self.assertIn("sample article body", article.text)

    def test_omits_body_by_default(self) -> None:
        html = """
        <html><body>
        <h1>Headline only</h1>
        <article><p>Body that should not be stored.</p></article>
        </body></html>
        """
        article = parse_article(html, "https://punchng.com/sample/")
        self.assertEqual(article.title, "Headline only")
        self.assertEqual(article.text, "")

    def test_limits_body_to_first_two_paragraphs(self) -> None:
        html = """
        <html><body>
        <h1>Headline with excerpt</h1>
        <article>
          <p>First paragraph with enough words to form the opening excerpt
          collected for sentiment annotation and model training purposes.</p>
          <p>Second paragraph adds more context and ensures the extracted
          excerpt is comfortably longer than the parser threshold.</p>
          <p>Third paragraph must not be included in the result.</p>
        </article>
        </body></html>
        """
        article = parse_article(
            html,
            "https://punchng.com/sample/",
            paragraph_limit=2,
        )
        self.assertIn("First paragraph", article.text)
        self.assertIn("Second paragraph", article.text)
        self.assertNotIn("Third paragraph", article.text)

    def test_ignores_nested_paragraph_wrapper(self) -> None:
        html = """
        <html><body>
        <h1>Nested paragraph markup</h1>
        <article>
          <p>
            <p>Actual first paragraph.</p>
            <p>Actual second paragraph.</p>
            <p>Actual third paragraph.</p>
          </p>
        </article>
        </body></html>
        """
        article = parse_article(
            html,
            "https://punchng.com/nested/",
            paragraph_limit=2,
        )
        self.assertEqual(
            article.text,
            "Actual first paragraph.\nActual second paragraph.",
        )

    def test_parses_punch_unclosed_paragraph_tags(self) -> None:
        html = """
        <html><body><h1>Punch markup</h1>
        <div class="post-content">
        <p>Actual opening paragraph.
        <p>Actual second paragraph.
        <p>Actual third paragraph.
        </div></body></html>
        """
        article = parse_article(
            html,
            "https://punchng.com/unclosed/",
            paragraph_limit=2,
        )
        self.assertEqual(
            article.text,
            "Actual opening paragraph.\nActual second paragraph.",
        )


class SitemapTests(unittest.TestCase):
    def test_parses_sitemap_index(self) -> None:
        xml = """<?xml version="1.0"?>
        <sitemapindex xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">
          <sitemap><loc>https://punchng.com/post-sitemap.xml</loc></sitemap>
        </sitemapindex>
        """
        urls, is_index = parse_sitemap_urls(xml)
        self.assertTrue(is_index)
        self.assertEqual(urls, ["https://punchng.com/post-sitemap.xml"])

    def test_extracts_article_links_from_homepage(self) -> None:
        html = """
        <a href="https://punchng.com/">Home</a>
        <a href="https://punchng.com/tags/nigeria/">Tag</a>
        <a href="https://punchng.com/topics/news/">Topic</a>
        <a href="https://punchng.com/casino-online/no/">Sponsored casino</a>
        <a href="https://punchng.com/a-real-news-story/">Story</a>
        <a href="https://punchng.com/a-real-news-story/?source=home">Duplicate</a>
        """
        self.assertEqual(
            article_links_from_html(html),
            ["https://punchng.com/a-real-news-story/"],
        )


if __name__ == "__main__":
    unittest.main()
