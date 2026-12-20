import pytest

from app.agent import website
from app.agent.website import (
    MAX_DOWNLOAD_BYTES,
    MAX_LINKS,
    PAGE_SIZE_CHARS,
    WebsiteError,
    assert_public_url,
    browse,
    build_document,
    extract_links,
    format_page,
    read_body,
    split_into_pages,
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


def test_code_and_styling_are_removed_but_text_and_markup_are_kept():
    page_one = build_document(HTML, PAGE_URL).pages[0]
    assert "vegan shoyu ramen" in page_one and "<p>" in page_one
    assert "var a=1" not in page_one and "color:red" not in page_one
    assert 'href="/menu"' in page_one


def test_layout_attributes_are_dropped_and_meaningful_ones_kept():
    html = b'<html><body><img class="hero" style="x" alt="Biang biang noodles" onclick="go()"></body></html>'
    page_one = build_document(html, PAGE_URL).pages[0]
    assert 'alt="Biang biang noodles"' in page_one
    assert "hero" not in page_one and "onclick" not in page_one and "style" not in page_one


def test_hidden_text_is_kept_because_menus_sit_in_hidden_tabs():
    html = b'<html><body><div style="display:none"><p>Gluten-free crust $16</p></div></body></html>'
    assert "Gluten-free crust $16" in build_document(html, PAGE_URL).pages[0]


def test_body_comes_first_and_a_large_head_data_blob_goes_to_the_site_data_pages():
    blob = '{"menu": "' + "x" * (PAGE_SIZE_CHARS * 3) + '"}'
    html = f"""<html><head><title>Cafe</title><script>window.__BOOTSTRAP_STATE__ = {blob};</script>
    <script>console.log("code")</script></head>
    <body><p>Butter chicken bowl $14</p></body></html>""".encode()
    document = build_document(html, PAGE_URL)
    assert document.content_page_count == 1
    assert "Butter chicken bowl $14" in document.pages[0] and "__BOOTSTRAP_STATE__" not in document.pages[0]
    site_data = "".join(document.pages[1:])
    assert "<title>Cafe</title>" in site_data and "__BOOTSTRAP_STATE__" in site_data
    assert 'console.log' not in "".join(document.pages)


def test_json_ld_is_kept_as_site_data():
    html = b"""<html><head><script type="application/ld+json">{"servesCuisine": "Ethiopian"}</script></head>
    <body><p>Hi</p></body></html>"""
    assert '"servesCuisine": "Ethiopian"' in "".join(build_document(html, PAGE_URL).pages)


def test_pages_cover_the_whole_text_in_order_and_break_after_a_tag():
    text = "<p>line of menu text</p>" * 5000
    pages = split_into_pages(text)
    assert "".join(pages) == text
    assert all(len(page) <= PAGE_SIZE_CHARS for page in pages)
    assert all(page.endswith(">") for page in pages)


def test_a_page_with_no_tag_end_near_the_limit_keeps_its_full_size():
    pages = split_into_pages("<p>" + "x" * (PAGE_SIZE_CHARS * 2))
    assert len(pages[0]) == PAGE_SIZE_CHARS


def test_the_same_html_always_gives_the_same_pages():
    html = ("<html><body>" + "<p>Dish $12</p>" * 5000 + "</body></html>").encode()
    assert build_document(html, PAGE_URL).pages == build_document(html, PAGE_URL).pages


def test_page_one_has_the_page_map_links_and_a_pointer_to_the_next_page():
    html = ("<html><body><a href='/menu'>Menu</a>" + "<p>Dish $12</p>" * 5000 + "</body></html>").encode()
    document = build_document(html, PAGE_URL)
    text = format_page(document, 1)
    assert f"## Page 1 of {len(document.pages)}" in text and "page content as simplified HTML" in text
    assert "Call browse_website with page=2" in text and "## Links on this site" in text
    assert "## Links on this site" not in format_page(document, 2)
    assert "Call browse_website" not in format_page(document, len(document.pages))


def test_a_page_number_out_of_range_is_explained():
    document = build_document(HTML, PAGE_URL)
    assert "There is no page 9" in format_page(document, 9)
    assert "There is no page 0" in format_page(document, 0)


def test_a_body_without_text_points_the_model_at_the_site_data():
    html = b"""<html><head><script>window.__BOOTSTRAP_STATE__ = {"about": "Mumbai street food"};</script></head>
    <body><div id="app"></div></body></html>"""
    text = format_page(build_document(html, PAGE_URL), 1)
    assert "built by JavaScript" in text and "Page 2: site data" in text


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


def test_format_marks_unreadable_pdf_links_and_empty_pages():
    text = format_page(build_document(b"<html><body><div></div><a href='/menu.pdf'></a></body></html>", PAGE_URL), 1)
    assert "PDF or image, cannot be opened" in text
    assert "Nothing readable" in format_page(build_document(b"", PAGE_URL), 1)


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
    assert "only its start was read" in format_page(build_document(HTML, PAGE_URL, download_capped=True), 1)
    assert "only its start was read" not in format_page(build_document(HTML, PAGE_URL), 1)
