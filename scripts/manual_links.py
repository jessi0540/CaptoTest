"""Resolve repository links to the copies bundled with the offline manual."""


def on_page_markdown(markdown, page, **kwargs):
    if page.file.src_uri == "index.md":
        markdown = markdown.replace('/index.md" id="tt-', '/index.html" id="tt-')
        assets = "assets/"
    else:
        markdown = markdown.replace('"../../html/uml/', '"../uml/')
        assets = "../assets/"
    return markdown.replace("](https://jessi0540.github.io/CaptoTest/assets/demo-report",
                            f"]({assets}demo-report")
