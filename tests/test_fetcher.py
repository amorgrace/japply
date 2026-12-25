from japply.fetcher import judge_page, page_text, read_pdf


def test_page_text_keeps_sentences_whole_and_lists_pdfs():
    html = b"""<script>var x = 1</script><p>Apply by
      <b>30</b> April</p><table><tr><td>Opens</td><td>1 May</td></tr></table>
      <a href="/call.pdf?token=123">The call</a>"""
    assert page_text(html, "https://example.edu/en/").splitlines() == [
        "Apply by 30 April",
        "Opens 1 May",
        "The call",
        "PDF: The call https://example.edu/call.pdf",
    ]


def test_judge_page():
    long = "Admission call. " * 200
    assert judge_page(200, long + "2027/28", "2027/28")[0] == "OK"
    assert judge_page(200, long, "2027/28")[0] == "NO DATES"
    assert judge_page(200, long, "unclear")[0] == "OK"
    assert judge_page(200, long + "captcha", None)[0] == "OK"
    assert judge_page(200, "Just a moment...", None)[0] == "BLOCKED"
    assert judge_page(403, long, None)[0] == "BLOCKED"
    assert judge_page(405, "", None)[0] == "BLOCKED"
    assert judge_page(404, long, None)[0] == "ERROR"
    assert judge_page(200, "", None)[0] == "EMPTY"


def test_bad_pdfs_are_reported():
    assert read_pdf(200, b"<html>")[1] == "not a PDF"
    assert read_pdf(200, b"%PDF-1.7 broken")[0] == "ERROR"
