from app.services.blog_format import build_references, renumber_citations, to_html

S = [{"url": f"http://s{i}.com", "title": f"S{i}"} for i in range(1, 5)]


def test_renumber_by_first_appearance_and_drop_invalid():
    body, cited = renumber_citations("A [3] B [1] C [3] D [9]", S)
    assert body == "A [1] B [2] C [1] D "
    assert [c["url"] for c in cited] == ["http://s3.com", "http://s1.com"]


def test_references_only_list_what_was_cited():
    refs = build_references([S[2], S[0]])
    assert "1. [S3](http://s3.com)" in refs and "2. [S1](http://s1.com)" in refs
    assert "s2.com" not in refs


def test_no_citations_means_no_references_section():
    assert build_references([]) == ""


def test_html_conversion_and_image_slot():
    html = to_html("# Title\n\n[[IMAGE: a solar panel]]\n\nSome text")
    assert "<h1>Title</h1>" in html
    assert 'class="image-placeholder"' in html and "a solar panel" in html


def test_reference_without_a_real_title_uses_the_site_name():
    src = {"url": "https://www.undp.org/files/x.pdf", "title": "https://www.undp.org/files/x.pdf"}
    assert "[undp.org](https://www.undp.org/files/x.pdf)" in build_references([src])