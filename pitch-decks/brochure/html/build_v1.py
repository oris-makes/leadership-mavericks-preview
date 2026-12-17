"""Build an HTML version of the Leadership Mavericks brochure from the PDF.

    python build_v1.py                       # reads ../LM Brochure.pdf
    python build_v1.py path/to/brochure.pdf  # or point it at another copy

Writes "LM Brochure v1.html" next to this script: one self-contained file
(artwork embedded) that shows the 6 pages as 16:9 slides.

How it works
- Text is real HTML set in Inter. The words live in the SLIDES section below;
  positions, sizes and colours are looked up from the PDF so the layout
  matches the brochure.
- Illustrations and logos are vector/raster art in the PDF. They are rendered
  with the page background and all text stripped, so they come out as
  transparent images.
- The hand-script lines use Bimbo Pro Whiteboard, which browsers don't have,
  so they are cut out of the PDF as transparent images (text kept as alt).
- Rules, cards, the client grid and the pill button are plain CSS.

Requires: pip install pymupdf pillow
"""
import base64, html, io, re, sys
from pathlib import Path

import fitz  # PyMuPDF
from PIL import Image

HERE = Path(__file__).resolve().parent
PDF = Path(sys.argv[1]) if len(sys.argv) > 1 else HERE.parent / "lm-brochure.pdf"
OUT = HERE / "lm-brochure-v1.html"

W = 1920            # PDF page width; everything is positioned in these units
ZOOM = 2.0          # artwork render scale (2x = 3840px-wide source)
INK, PAPER, ORANGE = "#1C1C1C", "#F9F9F4", "#E85C3B"
INTER_ASC, INTER_CONTENT = 0.96875, 1.2109  # Inter vertical metrics (em)


def u(v):
    """PDF units -> container-relative width units (slide width = 100cqw)."""
    return f"{v / W * 100:.4f}cqw"


# ----------------------------------------------------------------- PDF reading
def spans_of(page):
    out = []
    for b in page.get_text("dict")["blocks"]:
        for l in b.get("lines", []):
            for s in l["spans"]:
                if s["text"].strip():
                    out.append(s)
    return out


def strip_page(page, keep_script=False):
    """Drop the full-page background fill and the text (optionally keep the script font)."""
    page.clean_contents()
    xref = page.get_contents()[0]
    stream = page.parent.xref_stream(xref)
    page.parent.update_stream(xref, re.sub(rb"re f", b"re n", stream, count=1))
    for s in spans_of(page):
        if keep_script and "Bimbo" in s["font"]:
            continue
        r = fitz.Rect(s["bbox"])
        if keep_script:  # inset so tall script glyph boxes nearby are not caught
            h = r.height
            r = fitz.Rect(r.x0, r.y0 + 0.3 * h, r.x1, r.y1 - 0.3 * h)
        page.add_redact_annot(r)
    page.apply_redactions(images=fitz.PDF_REDACT_IMAGE_NONE,
                          graphics=fitz.PDF_REDACT_LINE_ART_NONE,
                          text=fitz.PDF_REDACT_TEXT_REMOVE)


def render_all(keep_script):
    doc = fitz.open(PDF)
    ims = []
    for p in doc:
        strip_page(p, keep_script)
        pix = p.get_pixmap(matrix=fitz.Matrix(ZOOM, ZOOM), alpha=True)
        ims.append(Image.frombytes("RGBA", (pix.width, pix.height), pix.samples))
    return ims


SRC = fitz.open(PDF)
SPANS = [spans_of(p) for p in SRC]
ART = render_all(keep_script=False)     # artwork only
SCRIPT = render_all(keep_script=True)   # artwork + script lettering


def find(pg, prefix):
    for s in SPANS[pg - 1]:
        if s["text"].strip().startswith(prefix):
            return s
    raise KeyError(f"page {pg}: no text starting with {prefix!r}")


def colour(s):
    return f"#{s['color']:06X}"


# ----------------------------------------------------------------- elements
def crop(ims, pg, box):
    """Crop a region (PDF units), trim transparent edges, return (data-uri, box)."""
    x0, y0, x1, y1 = box
    im = ims[pg - 1].crop(tuple(int(v * ZOOM) for v in box))
    bb = im.getchannel("A").point(lambda a: 255 if a > 8 else 0).getbbox()
    if bb:
        im = im.crop(bb)
        x0, y0 = x0 + bb[0] / ZOOM, y0 + bb[1] / ZOOM
    buf = io.BytesIO()
    im.save(buf, "WEBP", quality=90, method=6)
    uri = "data:image/webp;base64," + base64.b64encode(buf.getvalue()).decode()
    return uri, (x0, y0, x0 + im.width / ZOOM, y0 + im.height / ZOOM)


def img(pg, box, alt, script=False, tag=None):
    uri, (x0, y0, x1, y1) = crop(SCRIPT if script else ART, pg, box)
    el = (f'<img src="{uri}" alt="{html.escape(alt)}" '
          f'style="left:{u(x0)};top:{u(y0)};width:{u(x1 - x0)}">')
    if tag:  # a script heading: keep it a heading for screen readers / outline
        return f'<{tag} class="script" style="left:0;top:0">{el}</{tag}>'
    return el


def text(pg, key, lines=None, *, tag="p", align="l", key2=None, pitch=None, cls="", links=None):
    """Place text where `key` sits in the PDF. `lines` are the displayed lines."""
    s = find(pg, key)
    lines = lines or [s["text"].strip()]
    size, (ox, base) = s["size"], s["origin"]
    if pitch is None and len(lines) > 1:
        pitch = find(pg, key2 or lines[1][:18])["origin"][1] - base
    lh = (pitch / size) if pitch else 1.2
    top = base - ((lh - INTER_CONTENT) / 2 + INTER_ASC) * size
    x0, _, x1, _ = s["bbox"]
    pos = {"l": f"left:{u(ox)}",
           "r": f"right:{u(W - x1)};text-align:right",
           "c": f"left:{u((x0 + x1) / 2)};transform:translateX(-50%);text-align:center"}[align]
    body = []
    for i, ln in enumerate(lines):
        t = html.escape(ln)
        if links and links[i]:
            t = f'<a href="{links[i]}">{t}</a>'
        body.append(t)
    style = f"{pos};top:{u(top)};font-size:{u(size)};line-height:{lh:.4f};color:{colour(s)}"
    c = f' class="{cls}"' if cls else ""
    return f'<{tag}{c} style="{style}">{"<br>".join(body)}</{tag}>'


def rule(x0, y0, x1, y1, color):
    if y0 == y1:
        return f'<i class="rule h" style="left:{u(x0)};top:{u(y0)};width:{u(x1 - x0)};color:{color}"></i>'
    return f'<i class="rule v" style="left:{u(x0)};top:{u(y0)};height:{u(y1 - y0)};color:{color}"></i>'


def box(x0, y0, x1, y1, cls, inner=""):
    return (f'<div class="{cls}" style="left:{u(x0)};top:{u(y0)};'
            f'width:{u(x1 - x0)};height:{u(y1 - y0)}">{inner}</div>')


def footer(pg, items, line_y, color, x0, x1):
    return "".join([rule(x0, line_y, x1, line_y, color),
                    text(pg, items[0]), text(pg, items[1], align="c"), text(pg, items[2], align="r")])


# ----------------------------------------------------------------- SLIDES
def slide1():
    return "dark", "Cover", [
        text(1, "30+ Clients", align="r"),
        img(1, [150, 370, 800, 628], "Leadership Mavericks", tag=None),
        text(1, "Executive Search ·", tag="p", cls="services"),
        img(1, [990, 150, 1760, 905], "Illustration: three people helping each other up a ladder"),
        footer(1, ["Boutique by choice.", "Partner-led by design.", "Independent in our thinking."], 1004, PAPER, 27, 1883),
    ]


def slide2():
    services = [
        ("01/ Executive Search", "01 / Executive Search", "The right leader.",
         ["A critical hire deserves more than a checklist. We go beyond experience and credentials",
          "to find leaders who align with your business, its culture and what comes next."]),
        ("02 / Market Mapping", None, "Know the market",
         ["A clear view of the leadership talent landscape, from availability and competitor mapping to",
          "compensation benchmarks and market insights. Helping you make informed decisions when",
          "planning critical hires."]),
        ("03 / Bespoke Consulting", None, "Your challenges",
         ["From succession planning to leadership capability and organizational growth, we offer",
          "tailored advice built around your business, backed by real market intelligence."]),
        ("04 / Diversity & Niche Searches", None, "Look beyond the usual",
         ["Targeted searches for diverse leadership talent and hard-to-find skill sets. We look beyond",
          "conventional networks to uncover exceptional candidates."]),
    ]
    els = [
        text(2, "Right People", ["Right People", "Change Everything"], tag="h2"),
        img(2, [70, 185, 700, 262], "Finding them takes more than a search", script=True),
        img(2, [70, 250, 620, 945], "Illustration: four women looking through binoculars"),
    ]
    for key, label, tag_key, body in services:
        els.append(text(2, key, [label] if label else None, tag="h3"))
        els.append(text(2, tag_key))
        els.append(text(2, body[0][:30], body))
    els.append(footer(2, ["Different Challenges", "Different Approaches", "Better Leadership Decisions"], 995, INK, 32, 1883))
    return "light", "What we do", els


def slide3():
    return "dark", "The Maverick Difference", [
        text(3, "Four partners.", ["Four partners. 25+ years of", "combined search experience.",
                                   "89 CXO placed across Industries"], tag="h2"),
        img(3, [110, 430, 760, 945], "The Maverick Difference", script=True, tag="h3"),
        rule(918, 95, 918, 951, PAPER),
        img(3, [940, 160, 1480, 665], "Illustration: four people as connected puzzle pieces"),
        img(3, [1500, 295, 1900, 480], "A vacant position is rarely the whole story", script=True),
        box(1495, 543, 1845, 602, "pill", "We believe in asking better questions"),
        text(3, "The people who pitch", ["The people who pitch are the people who deliver.",
                                         "We look where others might not.",
                                         "We solve for the why, not just the who."], key2="We look where"),
        footer(3, ["more curiosity", "more conviction", "more groundwork"], 978, PAPER, 44, 1899),
    ]


def slide4():
    partners = [
        ("Lakshmi Prasanna", ["Being a maverick is mastering your", "skills to such an extent that you",
                              "are ready for any challenge."], "Illustration: Lakshmi"),
        ("Monika Pathak", ["As a boutique search firm, our", "strength is personalized,",
                           "high-quality search with faster", "turnaround times."], "Illustration: Monika"),
        ("Saba Alam", ["To me, being a maverick means", "being a critical thinker who",
                       "doesn’t just go with the crowd."], "Illustration: Saba"),
        ("Panini Balaji", ["In a transactional world, I choose", "relationships. I believe enduring",
                           "connections are rooted in", "authenticity, trust, and honest",
                           "interactions."], "Illustration: Panini"),
    ]
    cards = [(61.3, 262.4, 468.7, 941.4), (521.2, 262.4, 928.5, 941.4),
             (981.0, 262.4, 1388.3, 941.4), (1440.8, 262.4, 1848.2, 941.4)]
    els = [
        text(4, "Different Perspectives", tag="h2"),
        img(4, [45, 140, 560, 245], "Shared Conviction", script=True),
    ]
    for (x0, y0, x1, y1), (name, quote, alt) in zip(cards, partners):
        els.append(box(x0, y0, x1, y1, "card"))
        els.append(img(4, [x0 + 4, y0 + 4, x1 - 4, 714], alt))
        els.append(text(4, name, tag="h3"))
        els.append(text(4, quote[0][:20], quote))
    els.append(footer(4, ["Who we are", "our philosophy", "how we do it"], 1004, PAPER, 27, 1883))
    return "dark", "Partners", els


def slide5():
    xs, ys = [184, 577, 970, 1363, 1748], [176, 409, 655, 914]
    els = [img(5, [600, 50, 1260, 170], "Some Of Our Clients", script=True, tag="h2"),
           box(xs[0], ys[0], xs[-1], ys[-1], "grid")]
    els += [rule(x, ys[0], x, ys[-1], "#222020") for x in xs[1:-1]]
    els += [rule(xs[0], y, xs[-1], y, "#222020") for y in ys[1:-1]]
    els += [box(x - 9, y - 9, x + 9, y + 9, "dot") for x in xs[1:-1] for y in ys[1:-1]]
    names = ["JLL", "Nykaa", "82°E", "dentsu", "Healthify", "Cubic", "CohnReznick",
             "DreamWorks", "PlayShifu", "TEAL", "Oski Technology", "Allegis Group"]
    rects = []
    for x in SRC[4].get_images(full=True):
        rects += [tuple(r) for r in SRC[4].get_image_rects(x[0])]
    rects.sort(key=lambda r: (round((r[1] + r[3]) / 2 / 245), (r[0] + r[2]) / 2))
    for name, r in zip(names, rects):
        cx, cy = (r[0] + r[2]) / 2, (r[1] + r[3]) / 2
        gx0 = max(x for x in xs if x <= cx); gx1 = min(x for x in xs if x > cx)
        gy0 = max(y for y in ys if y <= cy); gy1 = min(y for y in ys if y > cy)
        clip = [max(r[0], gx0 + 4), max(r[1], gy0 + 4), min(r[2], gx1 - 4), min(r[3], gy1 - 4)]
        els.append(img(5, clip, f"{name} logo"))
    els.append(text(5, "CEO", ["CEO’s | CFO’s | CTO’s | CMO’s | Director of Engineering | Director of Advisory "
                                "| Head of HR | Head of IT | Head of Product Sales"], align="c"))
    return "light", "Clients", els


def slide6():
    people = [("lakshmi@", "+91 9945448258"), ("monika@", "+91 9810139824"),
              ("saba@", "+91 9971719776"), ("panini@", "+91 9740906487")]
    els = [
        img(6, [80, 215, 890, 875], "Illustration: a group of leaders labelled Director, CEO, HR Head, CFO, IT Head and COO"),
        img(6, [930, 100, 1840, 320], "Your next great leader is out there, ready to find them?", script=True, tag="h2"),
        text(6, "Get in touch:"),
        rule(1398, 474, 1398, 800, PAPER),
        rule(962, 634, 1849, 634, PAPER),
    ]
    for user, phone in people:
        mail = find(6, user)["text"].strip()
        els.append(text(6, user, [mail, phone],
                        links=[f"mailto:{mail}", "tel:" + phone.replace(" ", "")], cls="contact"))
    els += [rule(44, 978, 1899, 978, PAPER), text(6, "Ready to look beyond", align="c")]
    return "dark", "Contact", els


# ----------------------------------------------------------------- page shell
CSS = """
*{box-sizing:border-box}
:root{--page:#E7E6E1;--chrome:#55534F}
html{background:var(--page)}
body{margin:0;background:var(--page);color:#1C1C1C;font-family:'Inter',system-ui,-apple-system,'Segoe UI',sans-serif;-webkit-font-smoothing:antialiased}
.bar{display:flex;justify-content:space-between;gap:16px;flex-wrap:wrap;max-width:1280px;margin:0 auto;padding:20px 16px 0;font-size:13px;color:var(--chrome)}
.bar b{font-weight:500;color:#1C1C1C}
.deck{display:flex;flex-direction:column;gap:28px;padding:20px 16px 56px}
.frame{display:grid;place-items:center}
.slide{position:relative;width:100%;max-width:1280px;aspect-ratio:16/9;container-type:inline-size;overflow:hidden;
  border-radius:6px;box-shadow:0 1px 2px rgba(0,0,0,.08),0 12px 32px -12px rgba(0,0,0,.25)}
.slide.dark{background:#1C1C1C}
.slide.light{background:#F9F9F4}
.slide>*{position:absolute;margin:0;font-weight:400;white-space:nowrap}
.slide img{display:block;height:auto;user-select:none;-webkit-user-drag:none}
.slide .script{position:absolute;inset:0;width:100%;height:100%;pointer-events:none}
.slide .script img{position:absolute}
.slide a{color:inherit;text-decoration:none}
.slide a:hover{text-decoration:underline;text-underline-offset:.15em}
.rule{display:block;border:0 solid currentColor}
.rule.h{height:0;border-top-width:max(1px,.045cqw)}
.rule.v{width:0;border-left-width:max(1px,.045cqw)}
.card{background:#F9F9F4;border-radius:1.875cqw}
.grid{border:max(1px,.045cqw) solid #222020}
.dot{background:#1C1C1C;border-radius:50%}
.pill{display:grid;place-items:center;border:max(1px,.05cqw) solid #F8F8F4;border-radius:999px;
  color:#F9F9F4;font-size:.9375cqw;white-space:nowrap}
/* presenting: one slide per screen */
.present .bar{display:none}
.present .deck{padding:0;gap:0}
.present .frame{height:100vh;scroll-snap-align:start;background:#000}
.present .slide{max-width:none;width:min(100vw,177.78vh);border-radius:0;box-shadow:none}
html.present{scroll-snap-type:y mandatory}
@media print{
  @page{size:13.333in 7.5in;margin:0}
  html,body{background:none}
  .bar{display:none}
  .deck{padding:0;gap:0;display:block}
  .frame{break-after:page}
  .slide{width:13.333in;max-width:none;border-radius:0;box-shadow:none;-webkit-print-color-adjust:exact;print-color-adjust:exact}
}
@media (prefers-reduced-motion:reduce){html{scroll-behavior:auto}}
"""

JS = """
const frames=[...document.querySelectorAll('.frame')];
const root=document.documentElement;
function index(){
  const mid=innerHeight/2;let best=0,dist=Infinity;
  frames.forEach((f,i)=>{const r=f.getBoundingClientRect();const d=Math.abs(r.top+r.height/2-mid);if(d<dist){dist=d;best=i}});
  return best;
}
function go(step){
  const i=Math.max(0,Math.min(frames.length-1,index()+step));
  const smooth=!matchMedia('(prefers-reduced-motion: reduce)').matches;
  frames[i].scrollIntoView({behavior:smooth?'smooth':'auto',block:'center'});
}
addEventListener('keydown',e=>{
  if(e.metaKey||e.ctrlKey||e.altKey)return;
  if(['ArrowRight','ArrowDown','PageDown',' '].includes(e.key)){e.preventDefault();go(1)}
  else if(['ArrowLeft','ArrowUp','PageUp'].includes(e.key)){e.preventDefault();go(-1)}
  else if(e.key==='f'||e.key==='F'){
    const i=index();
    if(document.fullscreenElement)document.exitFullscreen();
    else root.requestFullscreen?.().then(()=>frames[i].scrollIntoView({block:'center'})).catch(()=>{});
  }
});
document.addEventListener('fullscreenchange',()=>{
  const i=index();
  root.classList.toggle('present',!!document.fullscreenElement);
  frames[i].scrollIntoView({block:'center'});
});
"""


def build():
    slides = [slide1(), slide2(), slide3(), slide4(), slide5(), slide6()]
    sections = []
    for n, (theme, label, els) in enumerate(slides, 1):
        sections.append(
            f'<div class="frame"><section class="slide {theme}" aria-label="{n}. {html.escape(label)}">\n  '
            + "\n  ".join(els) + "\n</section></div>")
    page = f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<script src="../../../gate.js"></script>
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Leadership Mavericks Brochure</title>
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=Inter:wght@400;500&display=swap" rel="stylesheet">
<style>{CSS}</style>
</head>
<body>
<header class="bar"><span><b>Leadership Mavericks</b> · Brochure · {len(slides)} slides</span>
<span>← → navigate · F present · Ctrl/⌘ P save as PDF</span></header>
<main class="deck">
{chr(10).join(sections)}
</main>
<script>{JS}</script>
</body>
</html>
"""
    OUT.write_text(page, encoding="utf-8")
    print(f"wrote {OUT} ({OUT.stat().st_size / 1e6:.1f} MB)")


if __name__ == "__main__":
    build()
