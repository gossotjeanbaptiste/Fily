import html


def _en_html(texte, ext):
    """Morceau de HTML : le Markdown est mis en forme ; le texte brut garde ses paragraphes et retours à la ligne."""
    if ext == "md":
        import markdown
        return markdown.markdown(texte, extensions=["tables", "fenced_code", "sane_lists"])
    paragraphes = [p for p in texte.replace("\r\n", "\n").split("\n\n") if p.strip()]
    return "\n".join(f"<p>{html.escape(p).replace(chr(10), '<br>')}</p>" for p in paragraphes)
