"""Build the single-file presentation: inlines the font and the logo into index.html."""
import base64, pathlib
root = pathlib.Path(__file__).parent
html = (root / "src/deck.html").read_text(encoding="utf-8")
font = (root / "src/font.css").read_text(encoding="utf-8")
logo = "data:image/png;base64," + base64.b64encode((root / "assets/logo.png").read_bytes()).decode()
html = html.replace("/*FONT*/", font).replace("LOGO_SRC", logo)
(root / "index.html").write_text(html, encoding="utf-8")
print("index.html", len(html) // 1024, "KB")
