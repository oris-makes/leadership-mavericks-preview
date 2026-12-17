"""Partner presentation: investor pitch template = LM brochure + the content of the earlier PE pitch deck.

    python build.py

Writes "LM Partner Presentation.html" next to this script (one self-contained file).

Make a pitch for a specific firm: fill in PITCH below and re-run.
Anything still in [square brackets] is a placeholder; it shows with an orange
dashed underline in the deck so it's easy to spot before sending.

Slides (13)
  1  Cover                       brochure + "Partnering with [Brand name]"
  2  Leadership risk             pitch deck: our understanding of PE context (+ speaker notes)
  3  Right People...             brochure: four services
  4  The Maverick Difference     brochure
  5  About us                    pitch deck: four differentiators
  6  Executive search process    pitch deck: four stages
  7  Talent intelligence         pitch deck: pre- and post-deal
  8  Case study 01               pitch deck: Alpine Investors
  9  Case study 02               pitch deck: CohnReznick
  10 Partners                    brochure cards + credentials
  11 Partner profiles            pitch deck: full bios, photos, LinkedIn
  12 Clients                     brochure grid + the rest of the client list
  13 Contact                     brochure + website and tagline

Brochure slides keep the PDF's exact positions (looked up from its text).
New slides sit on the same 1920 x 1080 grid with CSS flow, so their copy
wraps naturally and can be edited freely below.

Requires: pip install pymupdf pillow python-pptx
"""
import base64, html, io, re, sys
from pathlib import Path

import fitz  # PyMuPDF
from PIL import Image, ImageDraw
from pptx import Presentation

HERE = Path(__file__).resolve().parent
PDF = HERE.parent.parent / "brochure" / "lm-brochure.pdf"  # brochure pages + images
PITCH_DECK = HERE.parent / "roark-original" / "partnering-with-roark-capital.pptx"  # partner photos
OUT = HERE / "lm-partner-presentation-v1.html"

# ---------------------------------------------------------------- fill these in
PITCH = {
    "brand": "[Brand name]",      # the firm this pitch is for, e.g. "Acme Capital"
    "date": "[Month Year]",       # e.g. "March 2026"
    "logo": None,                 # optional path to the firm's logo (png/jpg/svg); shown on the cover
}

# Speaker notes for slide 2 (not shown on the slide; open "Speaker notes" under it).
# Replace the bracketed prompts with what you know about the firm.
BRAND_NOTES = [
    "{brand} focuses on [investment focus, e.g. leveraged buyouts of middle-market companies].",
    "{brand} brings:",
    "• [Operational partnership: partners with management teams rather than just providing capital]",
    "• [Investment approach: hands-on, flexible, long-term partnership]",
    "• [Value creation levers: e.g. add-on acquisitions, franchising expansion]",
]

TAGLINE = "Executive Search | Talent Intelligence | Strategic Advisory"
WEBSITE = "www.leadershipmavericks.com"
LINKEDIN = {
    "Lakshmi Prasanna": "https://www.linkedin.com/in/mavericklakshmi/",
    "Monika Pathak": "https://www.linkedin.com/in/maverickmonika/",
    "Saba Alam": "https://www.linkedin.com/in/noorussaba/",
    "Panini Balaji": "https://www.linkedin.com/in/paninibalaji/",
}

W = 1920
ZOOM = 2.0
INK, PAPER, ORANGE = "#1C1C1C", "#F9F9F4", "#E85C3B"
INTER_ASC, INTER_CONTENT = 0.96875, 1.2109
SERVICES_TRIAD = ["Executive Search", "Talent Landscaping", "Bespoke Consulting"]


def u(v):
    return f"{v / W * 100:.4f}cqw"


esc = html.escape


def mark(s):
    """Escape text and flag any [placeholder] so it stands out until filled in."""
    return re.sub(r"\[[^\]]+\]", lambda m: f'<span class="var">{m.group(0)}</span>', esc(s))


def pv(key):
    return mark(PITCH[key])


def data_uri(path):
    p = Path(path)
    mime = {".svg": "image/svg+xml", ".png": "image/png", ".jpg": "image/jpeg",
            ".jpeg": "image/jpeg", ".webp": "image/webp"}[p.suffix.lower()]
    return f"data:{mime};base64," + base64.b64encode(p.read_bytes()).decode()


def headshots():
    """Partner photos from the pitch deck, cut inside their baked-in gold ring."""
    shots = {}
    if not PITCH_DECK.exists():
        return shots
    slide = Presentation(PITCH_DECK).slides[2]
    pics = sorted((sh for sh in slide.shapes if sh.shape_type == 13 and sh.width > 600000),
                  key=lambda sh: sh.left)
    for name, sh in zip(["Monika Pathak", "Lakshmi Prasanna", "Saba Alam", "Panini Balaji"], pics):
        im = Image.open(io.BytesIO(sh.image.blob)).convert("RGBA")
        w, h = im.size
        im = im.crop((int(sh.crop_left * w), int(sh.crop_top * h),
                      int(w - sh.crop_right * w), int(h - sh.crop_bottom * h)))
        x0, y0, x1, y1 = im.getchannel("A").getbbox()
        cx, cy, r = (x0 + x1) / 2, (y0 + y1) / 2, min(x1 - x0, y1 - y0) / 2 * 0.83
        im = im.crop((int(cx - r), int(cy - r), int(cx + r), int(cy + r))).resize((320, 320), Image.LANCZOS)
        mask = Image.new("L", im.size, 0)
        ImageDraw.Draw(mask).ellipse((0, 0, 319, 319), fill=255)
        im.putalpha(mask)
        flat = Image.new("RGBA", im.size, PAPER)  # profiles slide colour; avoids PDF transparency masks
        flat.alpha_composite(im)
        buf = io.BytesIO()
        flat.convert("RGB").save(buf, "WEBP", quality=88)
        shots[name] = "data:image/webp;base64," + base64.b64encode(buf.getvalue()).decode()
    return shots


# ----------------------------------------------------------------- PDF reading
def spans_of(page):
    return [s for b in page.get_text("dict")["blocks"] for l in b.get("lines", [])
            for s in l["spans"] if s["text"].strip()]


def strip_page(page, keep_script=False):
    page.clean_contents()
    xref = page.get_contents()[0]
    stream = page.parent.xref_stream(xref)
    page.parent.update_stream(xref, re.sub(rb"re f", b"re n", stream, count=1))
    for s in spans_of(page):
        if keep_script and "Bimbo" in s["font"]:
            continue
        r = fitz.Rect(s["bbox"])
        if keep_script:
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
ART = render_all(keep_script=False)
SCRIPT = render_all(keep_script=True)


def find(pg, prefix):
    for s in SPANS[pg - 1]:
        if s["text"].strip().startswith(prefix):
            return s
    raise KeyError(f"page {pg}: no text starting with {prefix!r}")


# ----------------------------------------------------------------- elements
def crop(ims, pg, box, flatten=None, corners=0):
    """`flatten` = hex colour to lay the art on (no transparency, so no edge fringes when scaled).
    `corners` = paint that many PDF units of the top corners in the flatten colour
    (hides the source card's rounded outline)."""
    x0, y0, x1, y1 = box
    im = ims[pg - 1].crop(tuple(int(v * ZOOM) for v in box))
    if flatten:
        bg = Image.new("RGBA", im.size, flatten)
        bg.alpha_composite(im)
        im = bg
        if corners:
            c = int(corners * ZOOM)
            patch = Image.new("RGBA", (c, c), flatten)
            im.paste(patch, (0, 0)); im.paste(patch, (im.width - c, 0))
    bb = im.getchannel("A").point(lambda a: 255 if a > 8 else 0).getbbox()
    if bb:
        im = im.crop(bb)
        x0, y0 = x0 + bb[0] / ZOOM, y0 + bb[1] / ZOOM
    buf = io.BytesIO()
    if im.getextrema()[3][0] == 255:   # opaque: lossless, so flat backgrounds match the slide exactly
        im.save(buf, "WEBP", lossless=True, quality=80, method=4)
    else:
        im.save(buf, "WEBP", quality=90, method=6)
    uri = "data:image/webp;base64," + base64.b64encode(buf.getvalue()).decode()
    return uri, (x0, y0, x0 + im.width / ZOOM, y0 + im.height / ZOOM)


def img(pg, box, alt, script=False, tag=None, place=None, flatten=None, corners=0):
    """Artwork from the PDF. `place` = (x, y, w) moves/scales it; default is its PDF position."""
    # Lay the art on its slide colour: no transparency masks in the PDF (Edge/Acrobat show seams).
    flatten = flatten or (PAPER if pg in (2, 5) else INK)
    uri, (x0, y0, x1, y1) = crop(SCRIPT if script else ART, pg, box, flatten, corners)
    x, y, w = place if place else (x0, y0, x1 - x0)
    el = f'<img src="{uri}" alt="{esc(alt)}" style="left:{u(x)};top:{u(y)};width:{u(w)}">'
    if tag:
        return f'<{tag} class="script">{el}</{tag}>'
    return el


def text(pg, key, lines=None, *, tag="p", align="l", key2=None, pitch=None, cls="", links=None):
    """Brochure text, placed exactly where `key` sits in the PDF."""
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
        t = esc(ln)
        if links and links[i]:
            t = f'<a href="{links[i]}">{t}</a>'
        body.append(t)
    style = f"{pos};top:{u(top)};font-size:{u(size)};line-height:{lh:.4f};color:#{s['color']:06X}"
    c = f' class="{cls}"' if cls else ""
    return f'<{tag}{c} style="{style}">{"<br>".join(body)}</{tag}>'


def block(x, y, w, inner, cls=""):
    """New-layout content: a positioned box whose children flow and wrap normally."""
    return f'<div class="flow {cls}" style="left:{u(x)};top:{u(y)};width:{u(w)}">{inner}</div>'


def rule(x0, y0, x1, y1, color=None):
    c = f";color:{color}" if color else ""
    if y0 == y1:
        return f'<i class="rule h" style="left:{u(x0)};top:{u(y0)};width:{u(x1 - x0)}{c}"></i>'
    return f'<i class="rule v" style="left:{u(x0)};top:{u(y0)};height:{u(y1 - y0)}{c}"></i>'


def box(x0, y0, x1, y1, cls, inner=""):
    return (f'<div class="{cls}" style="left:{u(x0)};top:{u(y0)};'
            f'width:{u(x1 - x0)};height:{u(y1 - y0)}">{inner}</div>')


def pdf_footer(pg, items, line_y, color, x0, x1):
    return "".join([rule(x0, line_y, x1, line_y, color),
                    text(pg, items[0]), text(pg, items[1], align="c"), text(pg, items[2], align="r")])


def footer(items=SERVICES_TRIAD):
    """Footer for new slides, matching the brochure's rule + three-phrase row."""
    a, b, c = (esc(i) for i in items)
    return (rule(27, 1004, 1883, 1004)
            + f'<div class="foot" style="left:{u(27)};top:{u(1018)};width:{u(1856)}">'
              f'<span>{a}</span><span>{b}</span><span>{c}</span></div>')


def head(kicker, title, width=1500, cls="t1"):
    return (block(80, 92, width, f'<p class="kicker">{esc(kicker)}</p>')
            + block(80, 140, width, f'<h2 class="{cls}">{title}</h2>'))


def li(items):
    return "<ul>" + "".join(f"<li>{i}</li>" for i in items) + "</ul>"


# ----------------------------------------------------------------- SLIDES
# Each slide returns (theme, label, elements) or (theme, label, elements, notes).

def rich(s):
    """**bold** -> emphasised (full-strength colour) text; placeholders flagged."""
    return re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", mark(s))


def s_cover():
    logo = PITCH.get("logo")
    partner = (f'<img class="brand-logo" src="{data_uri(logo)}" alt="{esc(PITCH["brand"])}">' if logo
               else f'<span class="brand">{pv("brand")}</span>')
    els = [
        text(1, "30+ Clients", align="r"),
        img(1, [150, 370, 800, 628], "Leadership Mavericks"),
        text(1, "Executive Search ·"),
        img(1, [990, 150, 1760, 905], "Illustration: three people helping each other up a ladder"),
        block(131, 712, 840, '<p class="cover-line">Talent as a Value Creation Lever</p>'
              f'<p class="cover-for">Partnering with {partner}</p>'
              f'<p class="cover-date">{pv("date")}</p>'),
        pdf_footer(1, ["Boutique by choice.", "Partner-led by design.", "Independent in our thinking."], 1004, PAPER, 27, 1883),
    ]
    return "dark", "Cover", els


def s_risk():
    left = ["Strategic clarity", "Leadership quality", "Speed of execution", "Cultural cohesion"]
    right = ["Growth trajectory", "Team stability", "Governance confidence", "Exit timing"]
    def col(label, items):
        rows = "".join(f'<li><span class="num">{i:02d}</span>{esc(t)}</li>' for i, t in enumerate(items, 1))
        return f'<div><p class="label">{esc(label)}</p><ol class="rows big">{rows}</ol></div>'
    notes = [n.format(brand=PITCH["brand"]) for n in BRAND_NOTES]
    return "dark", "Leadership risk", [
        head("Our understanding of PE context · Leadership risk in investment cycles",
             "Leadership is the most concentrated form of investment risk.", width=1420),
        block(80, 400, 1760, '<div class="cols2">'
              + col("Private equity value creation depends upon:", left)
              + col("A leadership mis-hire at CXO level impacts:", right) + "</div>"),
        block(80, 866, 1700, '<p class="statement">We help <span class="o">mitigate</span> this risk.</p>'),
        footer(),
    ], notes


def s_services():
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
        els += [text(2, key, [label] if label else None, tag="h3"),
                text(2, tag_key), text(2, body[0][:30], body)]
    els.append(pdf_footer(2, ["Different Challenges", "Different Approaches", "Better Leadership Decisions"], 995, INK, 32, 1883))
    return "light", "What we do", els


def s_difference():
    return "dark", "The Maverick Difference", [
        # Brochure said "25+ years of combined search experience"; the partner bios add up to 80+.
        text(3, "Four partners.", ["Four partners. 80+ years of", "combined experience.",
                                   "89 CXO placed across Industries"], key2="combined search", tag="h2"),
        img(3, [110, 430, 760, 945], "The Maverick Difference", script=True, tag="h3"),
        rule(918, 95, 918, 951, PAPER),
        img(3, [940, 160, 1480, 665], "Illustration: four people as connected puzzle pieces"),
        img(3, [1500, 295, 1900, 480], "A vacant position is rarely the whole story", script=True),
        box(1495, 543, 1845, 602, "pill", "We believe in asking better questions"),
        text(3, "The people who pitch", ["The people who pitch are the people who deliver.",
                                         "We look where others might not.",
                                         "We solve for the why, not just the who."], key2="We look where"),
        pdf_footer(3, ["more curiosity", "more conviction", "more groundwork"], 978, PAPER, 44, 1899),
    ]


def s_about():
    items = [
        ("Investment-aligned search strategy",
         "We work collaboratively to define clear, intentional goals, ensuring every search is aligned "
         "with your strategic objectives."),
        ("Efficiency and excellence",
         "We prioritize timely delivery without compromising quality, ensuring you secure optimal "
         "top-tier talent within your critical timelines."),
        ("Tailored solutions, high-trust, discreet execution",
         "We understand that every organization is unique and custom-design our approach accordingly."),
        ("Partner-led execution",
         "Our partners bring deep domain-specific knowledge and global market insights."),
    ]
    cells = "".join(f'<div class="cell"><span class="num">{i:02d}</span><h3>{esc(h)}</h3>'
                    f'<p class="muted">{esc(b)}</p></div>' for i, (h, b) in enumerate(items, 1))
    return "light", "About us", [
        head("About us", 'Your <span class="o">strategic partner</span> in executive talent acquisition', width=1300),
        block(80, 316, 1200, '<p class="lead muted">As a boutique search firm, our approach is distinguished by:</p>'),
        block(80, 414, 1760, f'<div class="grid2">{cells}</div>'),
        footer(),
    ]


def s_process():
    stages = [
        ("Align on priorities", ["Value creation priorities", "Culture inflection points", "Failure patterns to avoid"]),
        ("The Maverick edge", ["Discreet outreach", "Narrative control", "High-trust partners"]),
        ("Integrated behavioural assessment", ["Understand leadership OS, not just skills", "The ‘how’ behind the ‘what’"]),
        ("Secured close", ["Client interviews, selection and closure"]),
    ]
    xs = [80, 520, 960, 1400]
    cols = "".join(f'<div><span class="num">{i:02d}</span><h3>{esc(t)}</h3>'
                   f'{li([esc(d) for d in ds])}</div>' for i, (t, ds) in enumerate(stages, 1))
    els = [
        head("Executive search process", "We search for <em>your</em> perfect fit."),
        block(80, 250, 1300, '<p class="lead muted">Your specific requirements, culture and executive needs '
              'must align with your future business plans. We take a nuanced and niche approach to fulfill '
              'your leadership hiring needs.</p>'),
        block(80, 478, 460, '<p class="journey muted">Misaligned leadership</p>'),
        block(740, 478, 440, '<p class="journey" style="text-align:center">Nuanced executive search</p>'),
        block(1380, 478, 460, '<p class="journey o" style="text-align:right">Thriving leaders who deliver</p>'),
        rule(80, 540, 1832, 540),
        '<i class="arrow" style="left:{};top:{};width:{};height:{}"></i>'.format(u(1822), u(533), u(15), u(15)),
    ]
    els += [box(x - 1, 532, x + 15, 548, "node") for x in xs]
    els += [block(80, 590, 1760, f'<div class="cols4">{cols}</div>'), footer()]
    return "dark", "Executive search process", els


def s_intel():
    rows = [
        ("Talent scan", "Map the talent pool, engage and assess relevancy."),
        ("Who is realistically available", ""),
        ("Strategic introductions", "Interviews with potential candidates for a role."),
        ("Compensation benchmarks", "Benchmark compensation."),
        ("Org-structure insights", "Align org-structure to growth stage."),
    ]
    items = "".join(f'<li><span class="num">{i:02d}</span><div><h3>{esc(t)}</h3>'
                    + (f'<p class="muted">{esc(d)}</p>' if d else "") + "</div></li>"
                    for i, (t, d) in enumerate(rows, 1))
    return "light", "Talent intelligence", [
        head("Talent intelligence & consulting", "Know the market before you make your move.", width=820),
        block(80, 330, 780, '<p class="lead muted">Understanding the external talent landscape is essential '
              'to making confident, high-judgment hiring decisions. Your strategic plans, market realities and '
              'leadership expectations must be aligned with what the world outside truly offers.</p>'),
        block(80, 620, 760, '<p class="callout">We map the talent landscape for <span class="o">pre-deal</span> '
              '&amp; <span class="o">post-deal</span> talent intelligence.</p>'),
        block(1000, 140, 840, f'<ol class="rows steps">{items}</ol>'),
        footer(),
    ]


def case(n, client, title, cols):
    body = "".join(f'<div class="case-col"><p class="case-label"><span class="num">{i:02d}</span>{esc(h)}</p>{c}</div>'
                   for i, (h, c) in enumerate(cols, 1))
    return "light", f"Case study {n}", [
        head(f"Case study {n:02d} · {client}", esc(title), width=1560, cls="t2"),
        block(80, 340, 1760, f'<div class="cols3">{body}</div>'),
        footer(),
    ]


def s_case1():
    return case(1, "Alpine Investors",
                "A transformation-backed growth platform with strong leadership commitment", [
        ("Background",
         "<p>Alpine Investors acquired a founder-led education services business with India operations.</p>"
         '<p class="muted">The broader environment was challenging:</p>'
         + li(["Trust erosion and backlash in India EdTech", "Skepticism on growth story", "Negative sentiment online"])
         + '<p class="o">The mandate: stabilize, professionalize and reposition for sustainable growth.</p>'),
        ("Multi-layered hiring challenges",
         li(["Convincing senior leaders to join a business with negative online sentiment",
             "Attracting talent into an edtech segment that had lost confidence",
             "Building trust in a business undergoing transformation"])
         + '<p class="strong">This was a structural leadership build-out.</p>'),
        ("Our approach",
         "<p>We repositioned the narrative externally.</p>"
         '<p class="muted">We deliberately targeted:</p>'
         + li(["Leaders comfortable in turnaround or build phases",
               "Candidates motivated by platform-building vs brand comfort"])),
    ])


def s_case2():
    return case(2, "CohnReznick",
                "A leadership build-out by shifting perception: from operational extension to strategic contributor", [
        ("Background",
         "<p>CohnReznick was scaling its India capability center during a period of private equity involvement.</p>"
         '<p class="muted">The India operation was:</p>'
         + li(["Historically low-value back office", "Not yet viewed as strategic", "Facing brand recognition challenges"])
         + '<p class="o">The objective: elevate the India entity into a higher-value capability center.</p>'),
        ("Hiring challenges were multi-layered",
         li(["Convincing senior leaders to join a captive structure",
             "Competition from stronger consulting brands",
             "Need to attract higher-pedigree talent with global exposure"])
         + '<p class="muted">We carefully navigated:</p>'
         + li(["Compensation calibration", "Brand perception objections", "Competitive counter-offers"])
         + '<p class="strong">This was a positioning challenge.</p>'),
        ("Our approach",
         "<p>We repositioned the narrative: a strategic global capability center with growth runway "
         "and increasing board visibility.</p>"
         '<p class="muted">We deliberately targeted:</p>'
         + li(["Leaders with multinational exposure", "Candidates motivated by build-and-scale journeys"])),
    ])


PARTNERS = [  # name, role, years, firms (cards), bio (profiles; **bold** as in the pitch deck)
    ("Lakshmi Prasanna", "Founding Partner", "20+ years", "Stanton Chase, Korn Ferry International, Heidrick & Struggles",
     "Being a maverick is mastering your skills to such an extent that you are ready for any challenge.",
     "Lakshmi co-founded Leadership Mavericks to design an executive search approach that **balanced technology "
     "and data-driven hiring process with an appreciation of clients and candidates as individuals.** She has over "
     "20 years of experience at **Stanton Chase, Korn Ferry International and Heidrick & Struggles**."),
    ("Monika Pathak", "Co-founder", "25+ years", "Heidrick & Struggles, Stanton Chase, Cisco",
     "As a boutique search firm, our strength is personalized, high-quality search with faster turnaround times.",
     "Monika co-founded Leadership Mavericks to **curate an executive search experience that is hands-on, bespoke "
     "and human in its approach.** With over 25 years of experience she has worked with **Heidrick & Struggles, "
     "Stanton Chase & Cisco**."),
    ("Saba Alam", "Partner", "20+ years", "Egon Zehnder, LinkedIn Corporation, Heidrick & Struggles",
     "To me, being a maverick means being a critical thinker who doesn’t just go with the crowd.",
     "Saba primarily works within the start-up ecosystem at Leadership Mavericks. As a Partner, **Saba is sought "
     "after for her ability to go deep into the talent pool and convert candidates.** She has over 20 years of "
     "experience including tenures at **Egon Zehnder, LinkedIn Corporation and Heidrick & Struggles**, among others."),
    ("Panini Balaji", "Partner", "18+ years", "Built the retained search brand of Allegis Partners in India",
     "In a transactional world, I choose relationships. I believe enduring connections are rooted in "
     "authenticity, trust, and honest interactions.",
     "Panini Balaji is an experienced leadership consultant who **champions clients and candidates alike and builds "
     "inclusive, empowered and diverse leadership teams.** She has over 18 years of experience and **built the "
     "retained search brand of Allegis Partners in India from the ground up**."),
]


def s_partners():
    cards = [(61.3, 262.4, 468.7, 941.4), (521.2, 262.4, 928.5, 941.4),
             (981.0, 262.4, 1388.3, 941.4), (1440.8, 262.4, 1848.2, 941.4)]
    els = [text(4, "Different Perspectives", tag="h2"),
           img(4, [45, 140, 560, 245], "Shared Conviction", script=True)]
    scale = 0.7
    for (x0, y0, x1, y1), (name, role, years, firms, quote, _) in zip(cards, PARTNERS):
        cw = x1 - x0
        iw = (cw - 8) * scale
        els.append(box(x0, y0, x1, y1, "card"))
        els.append(img(4, [x0 + 4, y0 + 4, x1 - 4, 714], f"Illustration: {name.split()[0]}",
                       place=(x0 + (cw - iw) / 2, y0 + 10, iw), flatten=PAPER, corners=60))
        els.append(block(x0 + 24, 600, cw - 48,
                         f'<h3 class="pname">{esc(name)}</h3>'
                         f'<p class="cred"><b>{esc(role)} · {esc(years)}</b><br>{esc(firms)}</p>'
                         f'<p class="quote">{esc(quote)}</p>'))
    els.append(pdf_footer(4, ["Who we are", "our philosophy", "how we do it"], 1004, PAPER, 27, 1883))
    return "dark", "Partners", els


def s_profiles():
    shots = headshots()
    cols = []
    for name, role, years, _, _, bio in PARTNERS:
        photo = (f'<img class="photo" src="{shots[name]}" alt="Photo of {esc(name)}">' if name in shots else "")
        cols.append(f'<div class="prof">{photo}<h3>{esc(name)}</h3>'
                    f'<p class="role">{esc(role)} · <a href="{LINKEDIN[name]}" target="_blank" rel="noopener">LinkedIn ↗</a></p>'
                    f'<p class="bio">{rich(bio)}</p></div>')
    return "light", "Partner profiles", [
        head("Who we are", "Partner profiles"),
        block(80, 290, 1760, f'<div class="cols4 profiles">{"".join(cols)}</div>'),
        footer(),
    ]


def s_clients():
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
        els.append(img(5, [max(r[0], gx0 + 4), max(r[1], gy0 + 4), min(r[2], gx1 - 4), min(r[3], gy1 - 4)],
                       f"{name} logo"))
    els.append(text(5, "CEO", ["CEO’s | CFO’s | CTO’s | CMO’s | Director of Engineering | Director of Advisory "
                                "| Head of HR | Head of IT | Head of Product Sales"], align="c"))
    more = ("Also: Qualitest · AionOS · Lentra · Maveric · Arkance · Ugam · Infinity Labs · Vindhya · "
            "Parentune · FEV Tutor · Coldman")
    els.append(block(184, 1004, 1564, f'<p class="more">{esc(more)}</p>'
                     '<p class="fine">*This is an indicative list only and not exhaustive. '
                     'It is a combined client list of partners in the firm.</p>'))
    return "light", "Clients", els


def s_contact():
    people = [("lakshmi@", "+91 9945448258"), ("monika@", "+91 9810139824"),
              ("saba@", "+91 9971719776"), ("panini@", "+91 9740906487")]
    els = [
        img(6, [80, 215, 890, 875], "Illustration: a group of leaders labelled Director, CEO, HR Head, CFO, IT Head and COO"),
        img(6, [930, 100, 1840, 320], "Your next great leader is out there, ready to find them?", script=True, tag="h2"),
        text(6, "Get in touch:"),
        rule(1398, 474, 1398, 800, PAPER),
        rule(962, 634, 1849, 634, PAPER),
        block(966, 848, 880, f'<p class="web"><a href="https://leadershipmavericks.com" target="_blank" rel="noopener">'
                             f'{esc(WEBSITE)}</a></p><p class="tagline">{esc(TAGLINE)}</p>'),
    ]
    for user, phone in people:
        mail = find(6, user)["text"].strip()
        els.append(text(6, user, [mail, phone], links=[f"mailto:{mail}", "tel:" + phone.replace(" ", "")]))
    els += [rule(44, 978, 1899, 978, PAPER), text(6, "Ready to look beyond", align="c")]
    return "dark", "Contact", els


SLIDES = [s_cover, s_risk, s_services, s_difference, s_about, s_process,
          s_intel, s_case1, s_case2, s_partners, s_profiles, s_clients, s_contact]


# ----------------------------------------------------------------- page shell
# [[n]] = n brochure px, converted to slide-relative units at build time.
CSS = """
*{box-sizing:border-box}
:root{--page:#E7E6E1;--chrome:#55534F;--o:#E85C3B}
html{background:var(--page)}
body{margin:0;background:var(--page);color:#1C1C1C;font-family:'Inter',system-ui,-apple-system,'Segoe UI',sans-serif;-webkit-font-smoothing:antialiased}
.bar{display:flex;justify-content:space-between;gap:16px;flex-wrap:wrap;max-width:1280px;margin:0 auto;padding:20px 16px 0;font-size:13px;color:var(--chrome)}
.bar b{font-weight:500;color:#1C1C1C}
.deck{display:flex;flex-direction:column;gap:28px;padding:20px 16px 56px}
.frame{display:grid;place-items:center}
.slide{position:relative;width:100%;max-width:1280px;aspect-ratio:16/9;container-type:inline-size;overflow:hidden;
  border-radius:6px;box-shadow:0 1px 2px rgba(0,0,0,.08),0 12px 32px -12px rgba(0,0,0,.25);color:var(--fg)}
.slide.dark{background:#1C1C1C;--fg:#F9F9F4;--muted:#BCBCBC;--rule:#F8F8F4}
.slide.light{background:#F9F9F4;--fg:#1C1C1C;--muted:#5E5C58;--rule:#1C1C1C}
.slide>*{position:absolute;margin:0;font-weight:400;white-space:nowrap}
.slide img{display:block;height:auto;user-select:none;-webkit-user-drag:none}
.slide .script{inset:0;width:100%;height:100%;pointer-events:none}
.slide .script img{position:absolute}
.slide a{color:inherit;text-decoration:none}
.slide a:hover{text-decoration:underline;text-underline-offset:.15em}
.rule{display:block;border:0 solid var(--rule)}
.rule[style*="color"]{border-color:currentColor}
.rule.h{height:0;border-top-width:max(1px,[[0.85]])}
.rule.v{width:0;border-left-width:max(1px,[[0.85]])}
.card{background:#F9F9F4;border-radius:[[36]]}
.grid{border:max(1px,[[0.85]]) solid #222020}
.dot{background:#1C1C1C;border-radius:50%}
.pill{display:grid;place-items:center;border:max(1px,[[1]]) solid #F8F8F4;border-radius:999px;color:#F9F9F4;font-size:[[18]]}

/* new-layout content */
.flow{white-space:normal}
.flow p,.flow h2,.flow h3,.flow ul,.flow ol{margin:0;font-weight:400}
.flow ul,.flow ol{padding:0;list-style:none}
.o{color:var(--o)}
.muted{color:var(--muted)}
.strong{font-weight:500}
em{font-style:normal;color:var(--o)}
.kicker{font-size:[[22]];line-height:1.3;color:var(--o)}
.t1{font-size:[[60]];line-height:1.12;letter-spacing:-.012em}
.t2{font-size:[[48]];line-height:1.16;letter-spacing:-.01em}
.lead{font-size:[[26]];line-height:1.45}
.num{display:block;font-size:[[20]];line-height:1;color:var(--o);margin-bottom:[[14]];font-variant-numeric:tabular-nums}
.foot{display:flex;justify-content:space-between;font-size:[[21]];line-height:1.2;color:var(--fg)}
.cover-line{font-size:[[34]];line-height:1.2;color:var(--o)}
.cover-for{font-size:[[26]];line-height:1.3;color:var(--muted);margin-top:[[14]]!important}
.cover-for .brand{color:var(--fg)}
.brand-logo{display:inline-block!important;height:[[56]]!important;width:auto;vertical-align:middle;margin-left:[[8]]}
.cover-date{font-size:[[20]];line-height:1.3;color:var(--muted);margin-top:[[10]]!important}
.var{border-bottom:max(1px,.09em) dashed var(--o)}
.profiles .photo{width:[[150]];border-radius:50%;margin-bottom:[[22]]}
.prof h3{font-size:[[30]];line-height:1.2}
.prof .role{font-size:[[18]];line-height:1.3;color:var(--o);margin:[[6]] 0 [[16]]!important}
.prof .role a{text-decoration:underline;text-underline-offset:.2em}
.prof .bio{font-size:[[20]];line-height:1.45;color:var(--muted)}
.prof b{font-weight:400;color:var(--fg)}
.web{font-size:[[24]];line-height:1.3;color:#E3E0E0}
.tagline{font-size:[[20]];line-height:1.3;color:var(--muted);margin-top:[[8]]!important}
.label{font-size:[[24]];line-height:1.3;color:var(--muted);margin-bottom:[[20]]!important}
.cols2{display:grid;grid-template-columns:1fr 1fr;column-gap:[[120]]}
.rows.big li{display:flex;align-items:baseline;gap:[[28]];font-size:[[36]];line-height:1.2;padding:[[20]] 0;border-top:max(1px,[[0.85]]) solid var(--rule)}
.rows.big li:last-child{border-bottom:max(1px,[[0.85]]) solid var(--rule)}
.rows.big .num{margin:0;min-width:[[30]]}
.statement{font-size:[[44]];line-height:1.2}
.grid2{display:grid;grid-template-columns:1fr 1fr;column-gap:[[120]];row-gap:[[36]]}
.cell{border-top:max(1px,[[0.85]]) solid var(--rule);padding-top:[[26]]}
.cell h3{font-size:[[32]];line-height:1.2;margin-bottom:[[10]]!important}
.cell p{font-size:[[21]];line-height:1.45}
.journey{font-size:[[24]];line-height:1.3}
.arrow{display:block;border:solid var(--o);border-width:max(1px,[[1.6]]) max(1px,[[1.6]]) 0 0;transform:rotate(45deg)}
.node{background:var(--o);border-radius:50%}
.cols4{display:grid;grid-template-columns:repeat(4,1fr);column-gap:[[60]];font-size:[[21]]}
.cols4 h3{font-size:[[30]];line-height:1.2;margin-bottom:[[16]]!important}
.cols4 li,.cols3 li{position:relative;padding-left:[[22]];font-size:1em;line-height:1.45;color:var(--muted)}
.cols4 li::before,.cols3 li::before{content:"";position:absolute;left:0;top:.7em;width:[[8]];height:max(1px,[[1.5]]);background:var(--o)}
.callout{font-size:[[30]];line-height:1.3}
.rows.steps li{display:grid;grid-template-columns:[[56]] 1fr;padding:[[26]] 0;border-top:max(1px,[[0.85]]) solid var(--rule)}
.rows.steps li:last-child{border-bottom:max(1px,[[0.85]]) solid var(--rule)}
.rows.steps .num{margin:[[8]] 0 0}
.rows.steps h3{font-size:[[32]];line-height:1.2;margin-bottom:[[8]]!important}
.rows.steps p{font-size:[[21]];line-height:1.45}
.cols3{display:grid;grid-template-columns:repeat(3,1fr);column-gap:[[72]]}
.case-col{border-top:max(1px,[[0.85]]) solid var(--rule);padding-top:[[22]];font-size:[[23]];line-height:1.45}
.case-col>*+*{margin-top:[[14]]!important}
.case-col ul{margin-top:[[6]]!important}
.case-col li{color:var(--fg)}
.case-label{display:flex;align-items:baseline;gap:[[14]];font-size:[[24]];margin-bottom:[[18]]!important}
.case-label .num{margin:0}
.pname{font-size:[[30]];line-height:1.2;color:var(--o)}
.cred{font-size:[[17]];line-height:1.35;color:#5E5C58;margin-top:[[6]]!important}
.cred b{font-weight:500;color:#1B1B1B}
.quote{font-size:[[21]];line-height:1.2;color:#1B1B1B;margin-top:[[16]]!important}
.more{font-size:[[19]];line-height:1.3;text-align:center;color:#5E5C58}
.fine{font-size:[[15]];line-height:1.3;text-align:center;color:#8A8883;margin-top:[[6]]!important}

/* speaker notes (deck view only) */
.frame{gap:10px}
.notes{width:100%;max-width:1280px;font-size:14px;line-height:1.5;color:var(--chrome)}
.notes summary{cursor:pointer;width:max-content}
.notes div{margin-top:8px;padding:12px 16px;background:#F4F3EF;border-radius:6px;color:#1C1C1C}
.notes p{margin:0 0 4px}
.present .notes{display:none}
@media print{.notes{display:none}}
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


def inter_fonts():
    """Embed Inter (latin + latin-ext) so the deck renders and prints the same offline.

    Downloaded once from Google Fonts and cached in fonts/inter.css next to this script.
    Falls back to a normal Google Fonts link if the download isn't possible.
    """
    cache = HERE.parent / "fonts" / "inter-static.css"
    if not cache.exists():
        try:
            import urllib.request
            # A legacy user agent gets static (non-variable) TrueType files. Chrome embeds those as
            # normal fonts in PDFs; the variable font becomes Type 3 glyphs, which Edge/Acrobat render badly.
            ua = {"User-Agent": "Mozilla/4.0"}
            get = lambda url: urllib.request.urlopen(urllib.request.Request(url, headers=ua), timeout=30).read()
            css = get("https://fonts.googleapis.com/css2?family=Inter:wght@400;500").decode()
            blocks = [(None, b) for b in re.findall(r"@font-face\s*\{.*?\}", css, re.S)]
            out = []
            for _, b in blocks:
                url = re.search(r"url\((https://[^)]+)\)", b).group(1)
                b64 = base64.b64encode(get(url)).decode()
                out.append(b.replace(url, f"data:font/ttf;base64,{b64}"))
            cache.parent.mkdir(exist_ok=True)
            cache.write_text("\n".join(out), encoding="utf-8")
        except Exception as e:  # offline: link to Google Fonts instead
            print(f"note: could not embed Inter ({e}); linking to Google Fonts")
            return ('<link href="https://fonts.googleapis.com/css2?family=Inter:wght@400;500&display=swap" '
                    'rel="stylesheet">')
    return f"<style>{cache.read_text(encoding='utf-8')}</style>"


def build():
    css = re.sub(r"\[\[([\d.]+)\]\]", lambda m: u(float(m.group(1))), CSS)
    sections = []
    for n, make in enumerate(SLIDES, 1):
        theme, label, els, *rest = make()
        notes = ""
        if rest and rest[0]:
            notes = ('<details class="notes"><summary>Speaker notes</summary><div>'
                     + "".join(f"<p>{mark(n)}</p>" for n in rest[0]) + "</div></details>")
        sections.append(f'<div class="frame"><section class="slide {theme}" aria-label="{n}. {esc(label)}">\n  '
                        + "\n  ".join(els) + f"\n</section>{notes}</div>")
    page = f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<script src="../../../gate.js"></script>
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Leadership Mavericks Pitch v2</title>
{inter_fonts()}
<style>{css}</style>
</head>
<body>
<header class="bar"><span><b>Leadership Mavericks</b> · Pitch v2 for {mark(PITCH['brand'])} · {len(SLIDES)} slides</span>
<span>← → navigate · F present · Ctrl/⌘ P save as PDF</span></header>
<main class="deck">
{chr(10).join(sections)}
</main>
<script>{JS}</script>
</body>
</html>
"""
    OUT.write_text(page, encoding="utf-8")
    print(f"wrote {OUT} ({OUT.stat().st_size / 1e6:.1f} MB, {len(SLIDES)} slides)")


if __name__ == "__main__":
    build()
