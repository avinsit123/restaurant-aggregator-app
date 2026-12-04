import pytest

from app.agent import website
from app.agent.website import (
    MAX_CONTENT_CHARS,
    MAX_DOWNLOAD_BYTES,
    MAX_LINKS,
    WebsiteError,
    assert_public_url,
    browse,
    build_page,
    extract_links,
    format_page,
    read_body,
    truncate,
)

PAGE_URL = "https://www.example-ramen.com/"
HTML = b"""
<html><head><title>Example Ramen</title><style>.x{color:red}</style><script>var a=1;</script></head>
<body>
  <nav><a href="/about">About us</a> <a href="/menu">Our Menu</a> <a href="https://toasttab.com/x">Order</a></nav>
  <main><h1>Example Ramen</h1><p>Family-owned since 2008. We serve tonkotsu, miso and a vegan shoyu ramen.</p>
  <p>Open daily 11am to 9pm. Reservations welcome for groups of six or more.</p></main>
  <a href="/menu#top">Menu again</a><a href="/menu.pdf">PDF menu</a><a href="mailto:hi@example-ramen.com">Mail</a>
  <footer>Hours: Mon-Sun 11-9</footer>
</body></html>
"""


@pytest.mark.parametrize("url", [
    "http://127.0.0.1/",
    "http://169.254.169.254/computeMetadata/v1/",
    "http://10.0.0.5/",
    "http://[::1]/",
    "file:///etc/passwd",
    "ftp://example.com/",
])
def test_non_public_urls_are_rejected(url):
    with pytest.raises(WebsiteError):
        assert_public_url(url)


def test_content_drops_scripts_and_styles_but_keeps_page_text():
    page = build_page(HTML, PAGE_URL)
    assert "vegan shoyu ramen" in page.content
    assert "var a=1" not in page.content
    assert "color:red" not in page.content


def test_links_are_same_site_deduped_and_menu_links_first():
    links = extract_links(HTML, PAGE_URL)
    urls = [link.url for link in links]
    assert urls[0] in ("https://www.example-ramen.com/menu", "https://www.example-ramen.com/menu.pdf")
    assert "https://www.example-ramen.com/about" in urls
    assert urls.count("https://www.example-ramen.com/menu") == 1
    assert all("toasttab" not in url and not url.startswith("mailto") for url in urls)


def test_link_list_is_capped():
    anchors = "".join(f'<a href="/page{i}">Page {i}</a>' for i in range(MAX_LINKS + 10))
    assert len(extract_links(f"<html><body>{anchors}</body></html>".encode(), PAGE_URL)) == MAX_LINKS


def test_visible_text_the_extractor_drops_is_kept_once_and_hidden_text_is_not():
    menu_items = "".join(f"<li>Dish {i}: hand-pulled biang biang noodles, $14</li>" for i in range(3))
    html = f"""
    <html><body>
      <nav><a href="/menu">Menu</a></nav>
      <article><h1>Our Story</h1><p>{"We have cooked Xi'an food in New York for twenty years. " * 8}</p></article>
      <ul class="menu">{menu_items}</ul>
      <div class="press">"A hearty bowl of spicy beef with hand-pulled noodles."</div>
      <div style="display: none">gluten free pizza seattle</div>
      <p hidden>celiac safe</p><span aria-hidden="true">halal certified</span>
      <footer>Order online</footer><footer>Order online</footer>
    </body></html>
    """.encode()
    content = build_page(html, PAGE_URL).content
    assert "Xi'an food in New York" in content
    assert "Dish 2: hand-pulled biang biang noodles, $14" in content
    assert "spicy beef with hand-pulled noodles" in content
    assert content.count("Order online") == 1
    assert "gluten free" not in content and "celiac" not in content and "halal" not in content


def test_short_page_keeps_every_visible_line():
    html = b"<html><body><div><span>Gluten-free crust available</span></div><div>Open 11-9</div></body></html>"
    content = build_page(html, PAGE_URL).content
    assert "Gluten-free crust available" in content and "Open 11-9" in content


def test_truncate_cuts_on_a_line_boundary():
    content = "\n".join(["line of menu text"] * 2000)
    cut, truncated = truncate(content)
    assert truncated and len(cut) <= MAX_CONTENT_CHARS and not cut.endswith("lin")
    assert truncate("short") == ("short", False)


def test_truncate_keeps_the_budget_when_the_last_line_break_is_far_back():
    content = "Header\n" + "x" * (MAX_CONTENT_CHARS * 2)
    cut, truncated = truncate(content)
    assert truncated and len(cut) == MAX_CONTENT_CHARS


def test_format_marks_unreadable_pdf_links_and_empty_pages():
    text = format_page(build_page(b"<html><body><div></div><a href='/menu.pdf'></a></body></html>", PAGE_URL))
    assert "No readable text" in text
    assert "PDF or image, cannot be opened" in text


def test_redirect_to_a_private_address_is_blocked(monkeypatch):
    class Redirect:
        is_redirect = True
        headers = {"Location": "http://169.254.169.254/"}

        def close(self):
            pass

    monkeypatch.setattr(website, "assert_public_url", lambda url: assert_public_url(url) if "169" in url else None)
    monkeypatch.setattr(website, "request_page", lambda url: Redirect())
    result = browse("https://example.com/")
    assert "Could not read" in result and "not a public website" in result


@pytest.mark.parametrize("url", [
    "http://[",
    "http://example.com:99999/",
    "http://" + "a" * 70 + ".com/",
    "http://a..com/",
])
def test_malformed_urls_are_rejected_not_raised(url):
    with pytest.raises(WebsiteError):
        assert_public_url(url)
    assert "Could not read" in browse(url)


def test_malformed_href_is_skipped_and_other_links_survive():
    html = b'<html><body><a href="http://[">bad</a><a href="/menu">Menu</a></body></html>'
    assert [link.url for link in extract_links(html, PAGE_URL)] == ["https://www.example-ramen.com/menu"]


def test_malformed_redirect_location_is_a_clean_failure(monkeypatch):
    class Redirect:
        is_redirect = True
        headers = {"Location": "http://["}

        def close(self):
            pass

    monkeypatch.setattr(website, "assert_public_url", lambda url: None)
    monkeypatch.setattr(website, "request_page", lambda url: Redirect())
    assert "invalid address" in browse("https://example.com/")


class FakeResponse:
    status_code = 200
    headers = {"Content-Type": "text/html"}

    def __init__(self, total_bytes: int):
        self.total_bytes = total_bytes

    def iter_content(self, chunk_size):
        sent = 0
        while sent < self.total_bytes:
            size = min(chunk_size, self.total_bytes - sent)
            sent += size
            yield b"x" * size


def test_download_over_the_cap_is_cut_and_flagged():
    body, capped = read_body(FakeResponse(MAX_DOWNLOAD_BYTES + 1))
    assert capped and len(body) == MAX_DOWNLOAD_BYTES


def test_download_at_or_under_the_cap_is_not_flagged():
    body, capped = read_body(FakeResponse(MAX_DOWNLOAD_BYTES))
    assert not capped and len(body) == MAX_DOWNLOAD_BYTES


def test_capped_download_is_noted_for_the_model():
    assert "only its start was read" in format_page(build_page(HTML, PAGE_URL, download_capped=True))
    assert "only its start was read" not in format_page(build_page(HTML, PAGE_URL))
