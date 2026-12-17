"""Partner presentation v2: the personalised follow-up to the brochure.

    python build_v2.py

Writes index.html next to this script (one self-contained file; the deck page).

The client has already seen the generic brochure, so this deck doesn't re-introduce
the firm. It is about them: our read of their business, where leadership risk sits
in their deal cycle, proof, the partner who will lead, and one concrete next step.
The deck is sent, not presented, so every slide title states its point.

Make a pitch for a specific firm: fill in everything under "fill these in" and re-run.
Anything still in [square brackets] is a placeholder; it shows with an orange
dashed underline in the deck so it's easy to spot before sending.
Slides with placeholders carry speaker notes (deck view only) on how to fill them.

Slides (19): the Roark deck's order (we introduce ourselves first), in five sections,
each opened by a divider (dark: big number, title, what's inside, brochure art, progress bar)
  1  Cover                       [Brand] logo | puzzle | Leadership Mavericks
  2  Contents                    the five sections, what's in each, where it starts
  3  01 Who we are               divider
  4  Partner profiles            full bios, photos, LinkedIn
  5  About us                    Roark deck wording, icons, illustration
  6  02 How we work              divider
  7  How we'd work with you      search process as four rising steps
  8  Your deal cycle             how we help pre-deal, first 100 days, scale, exit
  9  03 Your world               divider
  10 Our read of [Brand]         their focus, value-creation levers, hiring moments, portfolio
  11 Leadership risk             PE context: why leadership is the lever
  12 04 Proof                    divider
  13 Case study 01               Alpine Investors, with an Outcome column
  14 Case study 02               CohnReznick, with an Outcome column
  15 Clients                     brochure grid + the rest of the client list
  16 05 The way forward          divider
  17 Your lead partner           one named partner and why them
  18 How we could start          talent map or one live mandate, then the portfolio
  19 Next step                   one ask, a date, and the lead partner's contact

Left out because the brochure already covers them: What we do, The Maverick
Difference, the partner cards and the brochure's contact page. (That also drops the
"80+ years" line, which contradicted the brochure's "25+ years".)

Brochure slides keep the PDF's exact positions (looked up from its text).
New slides sit on the same 1920 x 1080 grid with CSS flow, so their copy
wraps naturally and can be edited freely below.

Requires: pip install pymupdf pillow python-pptx
"""
import base64, html, io, re, sys
from pathlib import Path

import fitz  # PyMuPDF
from PIL import Image, ImageDraw, ImageFilter
from pptx import Presentation

HERE = Path(__file__).resolve().parent
PDF = HERE.parent / "brochure" / "lm-brochure.pdf"  # brochure pages + images
PITCH_DECK = HERE / "roark-original" / "partnering-with-roark-capital.pptx"  # partner photos
OUT = HERE / "index.html"

# ---------------------------------------------------------------- fill these in
# {brand} in any text below is replaced with PITCH["brand"].
PITCH = {
    "brand": "Roark Capital Group",    # the firm this pitch is for, e.g. "Acme Capital"
    "date": "[Month Year]",            # e.g. "March 2026"
    "logo": HERE / "assets" / "roark-logo.png",  # optional: the firm's logo, dark on white (png/jpg);
                                       # shown reversed (white) on the cover, with the name below
    "recipient": "[Recipient name, title]",  # who it's addressed to, e.g. "Jane Doe, Operating Partner"
    "lead": "Lakshmi Prasanna",        # lead partner: one of the names in PARTNERS below
}

# Slide 2: our read of the firm. Use their own words from their website, recent deals and press.
READ = {
    "headline": "[One line on what {brand} builds, in their words]",
    "focus": ["[Investment focus, e.g. buyouts of middle-market companies]",
              "[Sectors, e.g. consumer, franchising, services]",
              "[Geographies, incl. any India exposure]"],
    "levers": ["[Value-creation lever, e.g. add-on acquisitions]",
               "[Lever, e.g. franchising expansion]",
               "[How they work with management, e.g. operating partners]"],
    "moments": ["[A portfolio company that is scaling or integrating]",
                "[A recent or upcoming deal]",
                "[A leadership gap you can see, e.g. a CFO search]"],
    "portfolio": ["[Portfolio company]", "[Portfolio company]", "[Portfolio company]", "[Portfolio company]"],
}

# Slides 6–7: what happened. Use real numbers only.
OUTCOMES = {
    "Alpine Investors": {
        "results": ["[Roles placed, e.g. CEO, CFO, Head of Sales]",
                    "[Time from brief to accepted offer]",
                    "[Where they are now, e.g. all still in role after 18 months]"],
        "quote": "[One line from the client]",
        "by": "[Name, title]",
    },
    "CohnReznick": {
        "results": ["[Roles placed]",
                    "[Time from brief to accepted offer]",
                    "[Business result, e.g. centre headcount or mandate grown]"],
        "quote": "[One line from the client]",
        "by": "[Name, title]",
    },
}

# Slide 8: why the lead partner, for this firm.
WHY_LEAD = ["[Relevant placements, e.g. three CFO searches for PE-backed businesses]",
            "[Sector or market knowledge that matches the portfolio]",
            "[Any prior work or shared connections with {brand}]"]

# Slide 9: how we could start.
START = {
    "map": "[Role] market map for [portfolio company], in [10] working days",
    "mandate": "[Role] search for [portfolio company]",
    "terms": "[Fee structure and replacement guarantee]",
    "scale": "Preferred search partner across {brand}'s portfolio",
    "scale_terms": "[Agreed terms, e.g. portfolio rates and priority turnaround]",
}

# Slide 10: the one thing you're asking for.
NEXT = {
    "ask": "[A 30-minute call to choose one live mandate]",
    "by": "[Proposed date]",
}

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


def u(v):
    return f"{v / W * 100:.4f}cqw"


esc = html.escape


def mark(s):
    """Escape text and flag any [placeholder] so it stands out until filled in."""
    return re.sub(r"\[[^\]]+\]", lambda m: f'<span class="var">{m.group(0)}</span>', esc(s))


def pv(key):
    return mark(PITCH[key])


def fb(s):
    """Fill in {brand}, then escape and flag placeholders."""
    return mark(s.format(brand=PITCH["brand"]))


def data_uri(path):
    p = Path(path)
    mime = {".svg": "image/svg+xml", ".png": "image/png", ".jpg": "image/jpeg",
            ".jpeg": "image/jpeg", ".webp": "image/webp"}[p.suffix.lower()]
    return f"data:{mime};base64," + base64.b64encode(p.read_bytes()).decode()


def reversed_logo(path):
    """A dark-on-white logo, redrawn for the dark cover: the top line (the name) in white,
    lower lines in light grey, on the slide colour. Ink is found from how dark each pixel is."""
    import numpy as np
    a = np.array(Image.open(path).convert("RGB")).astype(float)
    lum = a.mean(axis=2)
    ink = lum < 200
    rows = np.nonzero(ink.any(axis=1))[0]
    cols = np.nonzero(ink.any(axis=0))[0]
    gaps = [y for y in range(rows.min(), rows.max()) if not ink[y].any()]
    split = gaps[0] if gaps else rows.max() + 1          # first blank row between the lines
    # Full strength = each line's own typical ink colour (not the single darkest pixel),
    # so every line comes out solid rather than faded.
    is_top = (np.arange(a.shape[0]) < split)[:, None]
    full_top = np.median(lum[ink & is_top]) if (ink & is_top).any() else lum.min()
    full_rest = np.median(lum[ink & ~is_top]) if (ink & ~is_top).any() else lum.min()
    full = np.where(is_top, full_top, full_rest)
    alpha = np.clip((255 - lum) / np.maximum(1.0, 255 - full), 0, 1)
    top, rest = np.array([249, 249, 244.0]), np.array([205, 205, 205.0])
    color = np.where(is_top[..., None], top, rest)
    bg = np.array([28, 28, 28.0])
    out = (bg * (1 - alpha[..., None]) + color * alpha[..., None]).astype(np.uint8)
    out = out[rows.min():rows.max() + 1, cols.min():cols.max() + 1]
    buf = io.BytesIO()
    Image.fromarray(out).save(buf, "WEBP", lossless=True)
    return "data:image/webp;base64," + base64.b64encode(buf.getvalue()).decode()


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


M0, M1 = 80, 1840   # slide side margins: content, rules and footer all sit inside these


def footer(items):
    """Footer for new slides, matching the brochure's rule + three-phrase row."""
    a, b, c = (esc(i) for i in items)
    return (rule(M0, 1004, M1, 1004)
            + f'<div class="foot" style="left:{u(M0)};top:{u(1018)};width:{u(M1 - M0)}">'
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
    # Co-brand lockup: Leadership Mavericks on the left, the client on the right, and between
    # them the brochure's puzzle (mirrored) with our orange piece sliding in from our side.
    logo = PITCH.get("logo")
    partner = (f'<img class="brand-logo" src="{reversed_logo(logo)}" alt="{esc(PITCH["brand"])} logo">'
               f'<p class="svc">{pv("brand")}</p>' if logo
               else f'<p class="brand-name">{pv("brand")}</p>')
    lm_logo, _ = crop(ART, 1, [150, 370, 800, 628], INK)  # white logo art, as in the brochure
    els = [
        block(80, 40, 1760, '<p class="stats">30+ Clients | 100+ Projects Delivered | 4 Senior Partners</p>'),
        block(80, 190, 1760,
              '<div class="lockup">'
              f'<div class="lm"><img src="{lm_logo}" alt="Leadership Mavericks">'
              '<p class="svc">Executive Search · Talent Landscaping · Bespoke Consulting</p></div>'
              f'<div class="link"><img src="{puzzle_art()}" alt="Illustration: a puzzle of four people; '
              'the last piece, outlined in orange, slides into its empty slot as a neighbour reaches for it"></div>'
              f'<div class="them"><p class="cover-for">Partnering with</p>{partner}</div>'
              '</div>'),
        block(80, 790, 1760, '<div class="cover-foot">'
              '<p class="cover-line">Talent as a Value Creation Lever</p>'
              f'<p class="cover-date">Prepared for {pv("recipient")} · {pv("date")}</p></div>'),
        footer(["Boutique by choice.", "Partner-led by design.", "Independent in our thinking."]),
    ]
    return "dark", "Cover", els


def puzzle_art():
    """The brochure's puzzle (four people as pieces), retold: the bottom-right piece is
    Leadership Mavericks, an executive (suit, tie, folio), outlined in orange and sliding
    into its empty slot, with the neighbouring woman's hand reaching towards it.

    Coordinates below are in the 2x render of brochure page 3, box [940, 160, 1480, 665];
    they are specific to that artwork.
    """
    import heapq
    import numpy as np
    import cv2
    from scipy import ndimage as ndi

    src = np.array(Image.alpha_composite(
        Image.new("RGBA", (1080, 1010), INK),
        ART[2].crop((1880, 320, 2960, 1330))).convert("RGB"))
    g = src[..., 0].astype(int)
    H, W = g.shape
    BG, LINE, LIGHT = 28, 43, 243
    orange, muted = (232, 92, 59), (120, 118, 114)

    # 1. outside the puzzle: flat background connected to the border
    flat = np.all(np.abs(src.astype(int) - BG) <= 2, axis=2)
    lab, _ = ndi.label(flat)
    edge_ids = set(np.unique(np.concatenate([lab[0], lab[-1], lab[:, 0], lab[:, -1]]))) - {0}
    exterior = np.isin(lab, list(edge_ids))

    def dress_executive(im):
        """Restyle the man in the bottom-right piece as an executive: suit jacket, white
        shirt collar, orange tie, and a grey folio in place of the orange tablet."""
        I = im.astype(int)
        line, jacket_c, white, folio = (43, 43, 43), (58, 58, 60), (243, 241, 240), (196, 194, 190)
        skin_c = np.array([247, 240, 240])
        reg = np.zeros(im.shape[:2], bool)
        reg[640:945, 640:1030] = True
        k = lambda n: np.ones((n, n), np.uint8)
        grow = lambda m, n: cv2.dilate(m.astype(np.uint8), k(n)).astype(bool)
        out = im.copy()
        lab, n = ndi.label((np.abs(I - 107).max(axis=2) <= 6) & reg)       # the grey shirt
        jacket = np.zeros(im.shape[:2], bool)
        for i in range(1, n + 1):
            m = lab == i
            ys, _ = np.nonzero(m)
            if len(ys) > 5000:                     # shirt body -> suit jacket
                out[m] = jacket_c
                jacket |= m
            elif len(ys) > 150 and ys.mean() < 700:  # collar flaps -> white shirt collar
                out[m] = white
        orange_px = (I[..., 0] > 150) & (I[..., 2] < 140) & reg
        tablet = ndi.binary_fill_holes(ndi.binary_closing(orange_px, iterations=3))
        texture = im[760:800, 760:840].copy()      # the brochure's orange texture, for the tie
        dark = I.max(axis=2) < 90
        inside = cv2.erode(tablet.astype(np.uint8), k(7)).astype(bool)
        hand_zone = ndi.binary_fill_holes(grow((np.abs(I - skin_c).max(axis=2) <= 6) & inside, 7))
        out[inside & ~hand_zone & ~dark] = folio
        halo = grow(jacket, 5) & ~jacket & (I[..., 0] > 60) & (I[..., 0] < 200) & ~tablet
        out[halo] = jacket_c                        # no light seam round the jacket
        protect = grow(tablet, 9)
        speck = protect & (I.max(axis=2) - I.min(axis=2) > 40)
        near_line = grow(dark, 7)
        out[speck & ~near_line] = folio             # leftover orange speckles on the folio
        out[speck & near_line] = line               # ... or, next to an outline, part of it
        lab2, n2 = ndi.label((np.abs(I - skin_c).max(axis=2) <= 6) & reg)
        for i in range(1, n2 + 1):                  # the hand holding the folio stays in front
            ys, _ = np.nonzero(lab2 == i)
            if ys.mean() > 760:
                protect |= grow(lab2 == i, 9)
        keep = out.copy()
        v = np.array([[789, 700], [828, 700], [809, 760]], np.int32)     # white shirt front
        cv2.fillPoly(out, [v], white)
        cv2.polylines(out, [v[[0, 2, 1]]], False, line, 4, cv2.LINE_AA)
        knot = np.array([[799, 696], [820, 696], [816, 713], [803, 713]], np.int32)
        body = np.array([[803, 713], [816, 713], [825, 748], [810, 764], [795, 748]], np.int32)
        tie = np.zeros(im.shape[:2], np.uint8)
        cv2.fillPoly(tie, [knot, body], 1)
        tex = np.tile(texture, (im.shape[0] // 40 + 1, im.shape[1] // 80 + 1, 1))[:im.shape[0], :im.shape[1]]
        out[tie.astype(bool)] = tex[tie.astype(bool)]
        cv2.polylines(out, [knot, body], True, line, 3, cv2.LINE_AA)
        out[protect] = keep[protect]                # folio and hand sit in front of the tie
        return out

    # 2. the seams around the bottom-right piece
    def seam(a, b, box):
        """Cheapest path from a to b along outline-coloured pixels (follows the knob's curve)."""
        x0, y0, x1, y1 = box
        cost = np.where(np.abs(g[y0:y1, x0:x1] - LINE) <= 12, 1.0, 40.0)
        h, w = cost.shape
        dist = np.full((h, w), np.inf)
        prev = {}
        s, t = (a[1] - y0, a[0] - x0), (b[1] - y0, b[0] - x0)
        dist[s] = 0
        pq = [(0.0, s)]
        while pq:
            d, (y, x) = heapq.heappop(pq)
            if (y, x) == t:
                break
            if d > dist[y, x]:
                continue
            for dy, dx in ((1, 0), (-1, 0), (0, 1), (0, -1), (1, 1), (1, -1), (-1, 1), (-1, -1)):
                ny, nx = y + dy, x + dx
                if 0 <= ny < h and 0 <= nx < w:
                    nd = d + cost[ny, nx] * (1.414 if dy and dx else 1)
                    if nd < dist[ny, nx]:
                        dist[ny, nx] = nd
                        prev[(ny, nx)] = (y, x)
                        heapq.heappush(pq, (nd, (ny, nx)))
        path, p = [], t
        while p != s:
            path.append((p[1] + x0, p[0] + y0))
            p = prev[p]
        return path

    barrier = np.zeros((H, W), np.uint8)
    for x, y in seam((586, 500), (598, 935), (470, 490, 700, 945)):   # left seam, with the knob
        barrier[y, x] = 1
    cv2.line(barrier, (560, 501), (1040, 449), 1, 1)                      # top seam: straight
    barrier = cv2.dilate(barrier, np.ones((5, 5), np.uint8)).astype(bool)

    # 3. the piece, and the neighbour's hand that reaches over it (the hand stays behind)
    lab2, _ = ndi.label(~exterior & ~barrier)
    piece = lab2 == lab2[800, 900]
    piece = cv2.morphologyEx(piece.astype(np.uint8), cv2.MORPH_CLOSE, np.ones((3, 3), np.uint8)).astype(bool)
    lab3, n3 = ndi.label((np.abs(g - LIGHT) <= 14) & piece)
    hand = np.zeros_like(piece)
    for i in range(1, n3 + 1):
        ys, xs = np.nonzero(lab3 == i)
        if xs.min() < 620 and 640 < ys.mean() < 780 and len(xs) < 9000:
            hand |= lab3 == i
    hand = ndi.binary_fill_holes(cv2.dilate(hand.astype(np.uint8), np.ones((13, 13), np.uint8))).astype(bool) & piece

    # 4. the puzzle with an empty slot, dashed in our orange; the rest steps back (dimmed)
    dim, pad = 0.62, 200
    rest = src.copy()
    rest[piece & ~hand] = BG
    rest = (rest * dim + BG * (1 - dim)).astype(np.uint8)
    canvas = np.full((H + pad, W + pad, 3), BG, np.uint8)
    canvas[:H, :W] = rest
    cnts, _ = cv2.findContours(piece.astype(np.uint8), cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)
    c = max(cnts, key=cv2.contourArea)[:, 0, :]
    acc, on = 0.0, True
    for i in range(len(c)):
        p, q = c[i], c[(i + 1) % len(c)]
        acc += float(np.hypot(*(q - p)))
        if on:
            cv2.line(canvas, tuple(int(v) for v in p), tuple(int(v) for v in q), orange, 6, cv2.LINE_AA)
        if acc >= (22 if on else 16):
            acc, on = 0.0, not on
    canvas[:H, :W][hand] = rest[hand]   # the hand sits over the slot's edge, as in the original

    # 5. our piece, full strength: thick orange outline, a little larger, glowing, sliding in
    tile = dress_executive(src)
    tile[hand] = LIGHT
    rgba = np.dstack([tile, (piece * 255).astype(np.uint8)])
    cv2.drawContours(rgba, [c.reshape(-1, 1, 2)], -1, (*orange, 255), 16, cv2.LINE_AA)
    ys, xs = np.nonzero(rgba[..., 3])
    x0, y0, x1, y1 = xs.min() - 10, ys.min() - 10, xs.max() + 11, ys.max() + 11
    tile_im = Image.fromarray(rgba[y0:y1, x0:x1], "RGBA")
    tile_im = tile_im.resize((int(tile_im.width * 1.08), int(tile_im.height * 1.08)), Image.LANCZOS)
    tile_im = tile_im.rotate(-5, resample=Image.BICUBIC, expand=True)
    cx, cy = (x0 + x1) / 2 + 105, (y0 + y1) / 2 + 95
    at = (int(cx - tile_im.width / 2), int(cy - tile_im.height / 2))
    out = Image.fromarray(canvas).convert("RGBA")
    glow = Image.new("RGBA", out.size, (0, 0, 0, 0))
    glow.paste(Image.new("RGBA", tile_im.size, (*orange, 150)), at,
               tile_im.getchannel("A").filter(ImageFilter.MaxFilter(15)))
    out.alpha_composite(glow.filter(ImageFilter.GaussianBlur(28)))
    draw = ImageDraw.Draw(out)
    for ox, oy, ln in [(318, 180, 80), (276, 276, 66), (172, 318, 66)]:   # motion lines behind it
        draw.line([(cx + ox, cy + oy), (cx + ox + ln * .7, cy + oy + ln * .7)], fill=orange, width=13)
    out.alpha_composite(tile_im, at)

    buf = io.BytesIO()
    out.convert("RGB").save(buf, "WEBP", quality=90, method=6)
    return "data:image/webp;base64," + base64.b64encode(buf.getvalue()).decode()


def s_read():
    def col(n, title, items):
        return (f'<div class="cell"><span class="num">{n:02d}</span><h3>{esc(title)}</h3>'
                + li([fb(i) for i in items]) + "</div>")
    chips = " · ".join(fb(p) for p in READ["portfolio"])
    notes = ["Fill this slide from their website, recent deal announcements and press. Use their words.",
             "Name real portfolio companies, and pick the hiring moments you could help with now.",
             "This is the slide that shows the deck was written for them; keep it specific."]
    return "light", "Our read", [
        head(f"Our read of {PITCH['brand']}", fb(READ["headline"]), width=1500),
        block(80, 372, 1760, '<div class="cols3 read">'
              + col(1, "Where you invest", READ["focus"])
              + col(2, "How you create value", READ["levers"])
              + col(3, "Where leadership matters now", READ["moments"]) + "</div>"),
        block(80, 822, 1760, '<p class="label">Portfolio companies we looked at</p>'
              f'<p class="chips">{chips}</p>'),
    ], notes




def s_risk():
    left = ["Strategic clarity", "Leadership quality", "Speed of execution", "Cultural cohesion"]
    right = ["Growth trajectory", "Team stability", "Governance confidence", "Exit timing"]
    def col(label, items):
        rows = "".join(f'<li><span class="num">{i:02d}</span>{esc(t)}</li>' for i, t in enumerate(items, 1))
        return f'<div><p class="label">{esc(label)}</p><ol class="rows big">{rows}</ol></div>'
    return "light", "Leadership risk", [
        head("Our understanding of PE context · Leadership risk in investment cycles",
             "Leadership is the most concentrated form of investment risk.", width=1420),
        block(80, 400, 1760, '<div class="cols2">'
              + col("Private equity value creation depends upon:", left)
              + col("A leadership mis-hire at CXO level impacts:", right) + "</div>"),
        block(80, 866, 1700, '<p class="statement">We help <span class="o">mitigate</span> this risk.</p>'),
    ]




def s_cycle():
    stages = [
        ("Pre-deal", ["Talent intelligence on the target’s leadership bench",
                      "Who is realistically available", "Compensation benchmarks"]),
        ("First 100 days", ["CXO and critical-role searches", "Align org-structure to growth stage"]),
        ("Scale and add-ons", ["Leaders for build-and-scale journeys", "India capability center leadership",
                               "Integration leaders for add-ons"]),
        ("Exit", ["Succession planning", "A leadership team buyers can underwrite"]),
    ]
    xs = [80, 520, 960, 1400]
    cols = "".join(f'<div><span class="num">{i:02d}</span><h3>{esc(t)}</h3>'
                   f'{li([esc(d) for d in ds])}</div>' for i, (t, ds) in enumerate(stages, 1))
    els = [
        head(f"Where we help across {PITCH['brand']}’s deal cycle",
             "Leadership risk doesn’t wait for the close. Neither do we.", width=1500),
        block(80, 326, 1300, '<p class="lead muted">From diligence to exit, the same partner team brings '
              'search and talent intelligence to the moments that move value.</p>'),
        rule(80, 486, 1832, 486),
        '<i class="arrow" style="left:{};top:{};width:{};height:{}"></i>'.format(u(1822), u(479), u(15), u(15)),
    ]
    els += [box(x - 1, 478, x + 15, 494, "node") for x in xs]
    els += [block(80, 536, 1760, f'<div class="cols4 cycle">{cols}</div>')]
    notes = ["Mark the stage where {brand} needs help most right now, and say so in the covering email."
             .format(brand=PITCH["brand"])]
    return "light", "Deal cycle", els, notes


ICONS = {  # simple line icons, drawn in the deck's orange (stroke = currentColor)
    "target": '<circle cx="24" cy="24" r="18"/><circle cx="24" cy="24" r="11"/><circle cx="24" cy="24" r="3.5" fill="currentColor"/>',
    "clock": '<circle cx="24" cy="24" r="18"/><path d="M24 13v11l7.5 5"/>',
    "lock": '<rect x="11" y="21" width="26" height="19" rx="3"/><path d="M16.5 21v-5.5a7.5 7.5 0 0 1 15 0V21"/><path d="M24 28.5v4.5"/>',
    "person": '<circle cx="24" cy="16" r="7"/><path d="M10 40c1.5-8 7-12 14-12s12.5 4 14 12"/>',
    "spark": '<path d="M24 6l4.2 13.8L42 24l-13.8 4.2L24 42l-4.2-13.8L6 24l13.8-4.2z"/>',
    "search": '<circle cx="21" cy="21" r="12"/><path d="M30 30l10 10"/>',
    "check": '<circle cx="24" cy="24" r="18"/><path d="M16 24.5l5.5 5.5L33 18.5"/>',
}


def icon(name):
    return (f'<svg class="ico" viewBox="0 0 48 48" fill="none" stroke="currentColor" stroke-width="2.6" '
            f'stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">{ICONS[name]}</svg>')


STATS = [("30+", "Clients"), ("100+", "Projects delivered"), ("89", "CXOs placed"), ("4", "Senior partners")]


def stats_strip():
    return "".join(f'<div><p class="stat">{esc(n)}</p><p class="muted stat-l">{esc(l)}</p></div>'
                   for n, l in STATS)


def s_about():
    # Wording exactly as in the Roark deck's About Us slide.
    items = [
        ("target", "Investment-aligned search strategy",
         "We work collaboratively to define clear, intentional goals, ensuring every search is aligned "
         "with your strategic objectives"),
        ("clock", "Efficiency and Excellence",
         "We prioritize timely delivery without compromising quality, ensuring you secure optimal "
         "top-tier talent within your critical timelines"),
        ("lock", "Tailored solutions, high-trust, discreet execution",
         "We understand that every organization is unique and custom-design our approach accordingly"),
        ("person", "Partner-led execution",
         "Our Partners brings deep domain-specific knowledge and global market insights"),
    ]
    rows = "".join(f'<li>{icon(ic)}<div><h3>{esc(h)}</h3><p class="muted">{esc(b)}</p></div></li>'
                   for ic, h, b in items)
    return "light", "About us", [
        head("About us", 'Your <span class="o">Strategic Partner</span> in Executive Talent Acquisition',
             width=1600, cls="t2"),
        block(80, 240, 1500, '<p class="lead muted">As a boutique search firm, our approach is distinguished by:</p>'),
        img(2, [70, 250, 620, 945], "Illustration: four women on stools looking through binoculars",
            place=(90, 350, 480)),
        block(680, 340, 1160, f'<ul class="diffs long">{rows}</ul>'),
    ]

def s_process():
    """The search process as four rising steps: misaligned leadership at the foot,
    thriving leaders at the top (the old slide's before-and-after, without the loop)."""
    stages = [
        ("target", "Align on priorities", ["Value creation priorities", "Culture inflection points", "Failure patterns to avoid"]),
        ("spark", "The Maverick edge", ["Discreet outreach", "Narrative control", "High-trust partners"]),
        ("search", "Integrated behavioural assessment", ["Understand leadership OS, not just skills", "The ‘how’ behind the ‘what’"]),
        ("check", "Secured close", ["Client interviews, selection and closure"]),
    ]
    ground, tops, w = 960, [640, 530, 420, 310], 440
    els = [
        head(f"How we’d work with {PITCH['brand']}", "We search for <em>your</em> perfect fit."),
        block(80, 250, 820, '<p class="lead muted">Your specific requirements, culture and executive needs '
              'must align with your future business plans. We take a nuanced and niche approach to fulfill '
              'your leadership hiring needs.</p>'),
        block(80, 584, 430, '<p class="journey muted">Misaligned leadership ↓</p>'),
        block(1240, 252, 600, '<p class="journey o" style="text-align:right;white-space:nowrap">'
                             'Thriving leaders who deliver ↗</p>'),
    ]
    for i, (ic, title, items) in enumerate(stages):
        x0 = 80 + i * w
        els.append(box(x0, tops[i], x0 + w, ground, f"stair s{i + 1}",
                       f'<p class="stair-meta">{icon(ic)}<span class="num">{i + 1:02d}</span></p>'
                       f'<h3>{esc(title)}</h3>{li([esc(d) for d in items])}'))
    return "light", "How we'd work with you", els

def case(n, client, title, cols):
    o = OUTCOMES[client]
    outcome = (li([mark(r) for r in o["results"]])
               + f'<p class="cq">“{mark(o["quote"])}”</p><p class="muted cq-by">{mark(o["by"])}</p>')
    cols = cols + [("Outcome", outcome)]
    body = "".join(f'<div class="case-col{" outcome" if h == "Outcome" else ""}">'
                   f'<p class="case-label"><span class="num">{i:02d}</span>{esc(h)}</p>{c}</div>'
                   for i, (h, c) in enumerate(cols, 1))
    notes = [f"Fill in the Outcome column for {client} with real results, and get the client's OK before quoting them.",
             "If there's no quote you can use, delete the quote placeholders."]
    return "light", f"Case study {n}", [
        head(f"Case study {n:02d} · {client}", esc(title), width=1560, cls="t2"),
        block(80, 340, 1760, f'<div class="cols4 case4">{body}</div>'),
    ], notes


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


# Condensed from each partner's bio (PARTNERS above): three short points, key phrase in bold.
BIO_POINTS = {
    "Lakshmi Prasanna": ["Co-founded Leadership Mavericks",
                         "**Balances data-driven hiring** with care for clients and candidates as individuals",
                         "20+ years: Stanton Chase, Korn Ferry International, Heidrick & Struggles"],
    "Monika Pathak": ["Co-founded Leadership Mavericks",
                      "**Hands-on, bespoke and human** executive search",
                      "25+ years: Heidrick & Struggles, Stanton Chase, Cisco"],
    "Saba Alam": ["Focuses on the start-up ecosystem",
                  "**Goes deep into the talent pool** and converts candidates",
                  "20+ years: Egon Zehnder, LinkedIn, Heidrick & Struggles"],
    "Panini Balaji": ["Champions clients and candidates alike",
                      "**Builds inclusive, empowered, diverse** leadership teams",
                      "18+ years; built Allegis Partners’ retained search brand in India"],
}


def s_profiles():
    shots = headshots()
    cols = []
    for name, role, years, _, _, bio in PARTNERS:
        photo = (f'<img class="photo" src="{shots[name]}" alt="Photo of {esc(name)}">' if name in shots else "")
        cols.append(f'<div class="prof"><div class="who">{photo}<div><h3>{esc(name)}</h3>'
                    f'<p class="role">{esc(role)} · <a href="{LINKEDIN[name]}" target="_blank" rel="noopener">LinkedIn ↗</a></p>'
                    '</div></div>'
                    f'<ul class="bio">{"".join(f"<li>{rich(pt)}</li>" for pt in BIO_POINTS[name])}</ul></div>')
    return "light", "Partner profiles", [
        head("Who we are", "Partner profiles"),
        block(80, 290, 1760, f'<div class="cols4 profiles">{"".join(cols)}</div>'),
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
    els.append(block(184, 996, 1564, f'<p class="more">{esc(more)}</p>'
                     '<p class="fine">*This is an indicative list only and not exhaustive. '
                     'It is a combined client list of partners in the firm.</p>'))
    return "light", "Clients", els


def s_lead():
    shots = headshots()
    lead = PITCH["lead"]
    name, role, years, firms, _, bio = next(p for p in PARTNERS if p[0] == lead)
    first = name.split()[0]
    others = [p[0] for p in PARTNERS if p[0] != lead]
    photo = f'<img class="photo lead-photo" src="{shots[name]}" alt="Photo of {esc(name)}">' if name in shots else ""
    notes = ["Pick the partner whose placements best match this firm's portfolio, and set PITCH['lead'] to them.",
             "Make the 'why' bullets specific: real searches, sectors and connections."]
    return "light", "Your lead partner", [
        head("Your lead partner", f"{esc(first)} will lead your searches, start to finish.", width=1500),
        block(80, 300, 820, f'<div class="prof lead-prof">{photo}<h3>{esc(name)}</h3>'
              f'<p class="role">{esc(role)} · {esc(years)} · <a href="{LINKEDIN[name]}" target="_blank" '
              f'rel="noopener">LinkedIn ↗</a></p><p class="bio">{rich(bio)}</p></div>'),
        block(1040, 300, 800, f'<p class="label">Why {esc(first)} for {pv("brand")}</p>'
              f'<ol class="rows steps why">'
              + "".join(f'<li><span class="num">{i:02d}</span><div><p>{fb(w)}</p></div></li>'
                        for i, w in enumerate(WHY_LEAD, 1))
              + "</ol>"),
        block(80, 880, 1760, '<p class="callout">The people who pitch are the people who deliver.</p>'
              f'<p class="muted small">Backed by the full partnership: {esc(", ".join(others[:-1]))} and '
              f'{esc(others[-1])}.</p>'),
    ], notes




def s_start():
    def step(n, kicker, title, items, cls=""):
        return (f'<div class="cell{cls}"><span class="num">{n:02d}</span><p class="when">{esc(kicker)}</p>'
                f'<h3>{fb(title)}</h3>{li(items)}</div>')
    intel = ["Talent scan", "Who is realistically available", "Compensation benchmarks", "Org-structure insights"]
    notes = ["Offer one of the first two steps, or both. The talent map is the easier yes.",
             "Fill in the role, portfolio company and terms you're willing to offer."]
    return "light", "How we could start", [
        head("How we could start", "Start with one role. Scale across the portfolio.", width=1500),
        block(80, 400, 1760, '<div class="cols3 start">'
              + step(1, "Start here: a talent map", START["map"], [esc(i) for i in intel])
              + step(2, "Or: one live mandate", START["mandate"],
                     [f"Led by {esc(PITCH['lead'])}", fb(START["terms"])])
              + step(3, "Then: the portfolio", START["scale"], [fb(START["scale_terms"])], " then")
              + "</div>"),
    ], notes




def s_next():
    lead = PITCH["lead"]
    name, role, *_ = next(p for p in PARTNERS if p[0] == lead)
    phones = {"lakshmi": "+91 9945448258", "monika": "+91 9810139824",
              "saba": "+91 9971719776", "panini": "+91 9740906487"}
    key = name.split()[0].lower()
    mail = find(6, f"{key}@")["text"].strip()
    phone = phones[key]
    return "light", "Next step", [
        img(6, [80, 215, 890, 875], "Illustration: a group of leaders labelled Director, CEO, HR Head, CFO, IT Head and COO",
            flatten=PAPER),
        block(966, 150, 880, '<p class="kicker">Next step</p>'
              f'<p class="ask">{mark(NEXT["ask"])}</p>'
              f'<p class="lead muted by">By {mark(NEXT["by"])}</p>'),
        rule(962, 600, M1, 600),
        block(966, 640, 880, f'<p class="pname">{esc(name)}</p><p class="muted">{esc(role)}</p>'
              f'<p class="contact"><a href="mailto:{mail}">{esc(mail)}</a><br>'
              f'<a href="tel:{phone.replace(" ", "")}">{esc(phone)}</a></p>'),
        block(966, 870, 880, f'<p class="web"><a href="https://leadershipmavericks.com" target="_blank" rel="noopener">'
                             f'{esc(WEBSITE)}</a></p><p class="tagline">{esc(TAGLINE)}</p>'),
        rule(44, 978, 1899, 978, PAPER), text(6, "Ready to look beyond", align="c"),
    ], ["Make the ask small and dated. Repeat it, word for word, in the covering email."]




# ----------------------------------------------------------------- section dividers
def art_card(pg, box, bg=PAPER, radius=40):
    """Brochure art as a rounded card on the dark slide (for art drawn on a light ground)."""
    im = ART[pg - 1].crop(tuple(int(v * ZOOM) for v in box))
    card = Image.new("RGBA", im.size, bg)
    card.alpha_composite(im)
    mask = Image.new("L", im.size, 0)
    ImageDraw.Draw(mask).rounded_rectangle((0, 0, im.width - 1, im.height - 1), int(radius * ZOOM), fill=255)
    out = Image.new("RGB", im.size, INK)
    out.paste(card.convert("RGB"), (0, 0), mask)
    buf = io.BytesIO()
    out.save(buf, "WEBP", quality=90, method=6)
    return "data:image/webp;base64," + base64.b64encode(buf.getvalue()).decode()


def art_img(uri, w, alt):
    return f'<img src="{uri}" alt="{esc(alt)}" style="width:{u(w)}">'


PARTNER_CARDS = [(61.3, 262.4, 468.7), (521.2, 262.4, 928.5), (981.0, 262.4, 1388.3), (1440.8, 262.4, 1848.2)]
DIVIDER_ART = {
    "partners": lambda: '<div class="sec-grid">' + "".join(
        f'<figure>{art_img(art_card(4, [x0 + 6, y0 + 6, x1 - 6, 712]), 210, f"Illustration: {name}")}'
        f'<figcaption><b>{esc(name)}</b><span>{esc(role)}</span></figcaption></figure>'
        for (x0, y0, x1), (name, role, *_) in zip(PARTNER_CARDS, PARTNERS)) + "</div>",
    "ladder": lambda: art_img(crop(ART, 1, [990, 150, 1760, 905], INK)[0], 600,
                              "Illustration: three people helping each other up a ladder"),
    "leaders": lambda: art_img(crop(ART, 6, [80, 215, 890, 875], INK)[0], 760,
                               "Illustration: a group of leaders labelled Director, CEO, HR Head, CFO, IT Head and COO"),
    "binocular": lambda: art_img(art_card(2, [345, 590, 620, 945]), 430,
                                 "Illustration: a woman on a stool looking through binoculars"),
    "puzzle": lambda: art_img(crop(ART, 3, [940, 160, 1480, 665], INK)[0], 640,
                              "Illustration: four people fitting together as puzzle pieces"),
}

# (title, one-line summary, art, [(slide, name in the divider's list), ...])
SECTIONS = [
    ("Who we are", "A boutique, partner-led executive search firm.", "partners",
     [(s_profiles, "Partner profiles"), (s_about, "About us")]),
    ("How we work", "From brief to secured close, across your deal cycle.", "ladder",
     [(s_process, "How we’d work with you"), (s_cycle, "Your deal cycle")]),
    ("Your world", "Our read of {brand}, and where leadership risk sits.", "leaders",
     [(s_read, "Our read of {brand}"), (s_risk, "Leadership risk")]),
    ("Proof", "Mandates we’ve delivered, and the clients we’ve delivered for.", "binocular",
     [(s_case1, "Case study: Alpine Investors"), (s_case2, "Case study: CohnReznick"), (s_clients, "Clients")]),
    ("The way forward", "Who will lead, how we could start, and the next step.", "puzzle",
     [(s_lead, "Your lead partner"), (s_start, "How we could start"), (s_next, "Next step")]),
]


def divider(i):
    title, sub, art, slides = SECTIONS[i - 1]

    def make():
        items = "".join(f'<li><span class="o">→</span>{fb(name)}</li>' for _, name in slides)
        segs = "".join(f'<i class="{"on" if j == i else "done" if j < i else ""}"></i>'
                       for j in range(1, len(SECTIONS) + 1))
        bar = (f'<div class="sec-bar" role="img" aria-label="Section {i} of {len(SECTIONS)}: {esc(title)}" '
               f'style="left:{u(M0)};top:{u(60)};width:{u(M1 - M0)}">{segs}</div>')
        metrics = i == 1   # "Who we are" carries the headline numbers
        return "dark", f"Section {i:02d}: {title}", [
            bar,   # slim progress bar: one segment per section, this one in orange
            block(M0, 190 if not metrics else 130, 860,
                  f'<p class="sec-num">{i:02d}</p><h2 class="sec-title">{esc(title)}</h2>'
                  f'<p class="sec-sub muted">{fb(sub)}</p><ul class="sec-list">{items}</ul>'),
            box(980, 140 if not metrics else 130, M1, 960 if not metrics else 820, "sec-art", DIVIDER_ART[art]()),
            *([rule(M0, 856, M1, 856, "rgba(249,249,244,.22)"),
               block(M0, 882, M1 - M0, f'<div class="metrics">{stats_strip()}</div>')] if metrics else []),
        ]
    return make


# The Roark deck's flow: we introduce ourselves first, then how we work, their world,
# proof, and the way forward. Each section opens with a divider.
def toc_illustrations():
    """Five tall line drawings in the brochure's style, one per section (Contents slide).
    Black outlines, white/grey/stippled fills, black hair, one orange accent each.
    Drawn on a 300 x 560 grid (ground at y=540), shown cropped to 0 34 300 512."""
    made = []
    K, W, G, D, O = "#1F1F1F", "#FFFFFF", "#C9C9C5", "#5B5B58", "#E85C3B"
    SW = 3  # outline width in viewBox units

    DEFS = f"""<defs>
    <pattern id="dots" width="6" height="6" patternUnits="userSpaceOnUse">
    <rect width="6" height="6" fill="#D6D6D2"/><circle cx="1.5" cy="1.5" r="1.05" fill="#4A4A47"/><circle cx="4.5" cy="4.5" r="1.05" fill="#4A4A47"/></pattern>
    <pattern id="stripes" width="7" height="7" patternUnits="userSpaceOnUse">
    <rect width="7" height="7" fill="{D}"/><path d="M1.5 0V7" stroke="#2E2E2C" stroke-width="1.6"/></pattern>
    </defs>"""


    def P(d, fill, extra=""):
        return f'<path d="{d}" fill="{fill}" stroke="{K}" stroke-width="{SW}" stroke-linejoin="round" stroke-linecap="round"{extra}/>'


    def L(d, w=SW, color=K):
        return f'<path d="{d}" fill="none" stroke="{color}" stroke-width="{w}" stroke-linejoin="round" stroke-linecap="round"/>'


    def C(x, y, r, fill):
        return f'<circle cx="{x}" cy="{y}" r="{r}" fill="{fill}" stroke="{K}" stroke-width="{SW}"/>'


    def person(x, y, s=1.0, hair="long", top=D, legs="url(#dots)", pose="stand",
               left="down", right="down", scarf=False, tie=False, hold=None):
        """A standing figure, feet at (x, y). Units: figure is ~330 tall at s=1 (head top at -322)."""
        out = []
        # back hair (behind everything)
        if hair == "long":
            out.append(P("M-25 -298 C-30 -336 30 -336 25 -298 L28 -246 Q0 -238 -28 -246 Z", K))
        elif hair == "bun":
            out.append(C(0, -328, 11, K))
        # legs
        if pose == "stand":
            lg = ["M-30 -152 L-2 -152 L-6 -12 L-28 -12 Z", "M2 -152 L30 -152 L28 -12 L6 -12 Z"]
            shoes = [(-17, -6), (17, -6)]
        elif pose == "walk":
            lg = ["M-30 -152 L-2 -152 L-22 -12 L-46 -12 Z", "M2 -152 L30 -152 L46 -12 L24 -12 Z"]
            shoes = [(-36, -6), (36, -6)]
        else:  # "step": right foot raised ~62 units
            lg = ["M-30 -152 L-2 -152 L-6 -12 L-28 -12 Z", "M2 -152 L30 -152 L56 -104 L50 -72 L30 -72 L32 -100 Z"]
            shoes = [(-17, -6), (42, -66)]
        out += [P(d, legs) for d in lg]
        out += [f'<ellipse cx="{sx}" cy="{sy}" rx="17" ry="7" fill="{K}"/>' for sx, sy in shoes]
        # arms behind the torso edge
        arms = {
            "down_l": "M-34 -258 L-52 -178 L-40 -172 L-24 -236 Z",
            "down_r": "M34 -258 L52 -178 L40 -172 L24 -236 Z",
            "up_r": "M30 -254 L60 -318 L72 -310 L40 -244 Z",
            "fwd_r": "M30 -254 L84 -236 L84 -222 L32 -230 Z",
            "hold_l": "M-34 -258 L-46 -206 L-8 -200 L-8 -214 L-30 -216 L-22 -246 Z",
            "hold_r": "M34 -258 L46 -206 L8 -200 L8 -214 L30 -216 L22 -246 Z",
        }
        hands = {"down_l": (-47, -166), "down_r": (47, -166), "up_r": (68, -322), "fwd_r": (92, -229),
                 "hold_l": (-6, -207), "hold_r": (6, -207)}
        la, ra = f"{left}_l", f"{right}_r"
        # torso
        out.append(P("M-34 -264 Q-42 -258 -40 -238 L-33 -150 L33 -150 L40 -238 Q42 -258 34 -264 Q0 -274 -34 -264 Z", top))
        out.append(P("M-12 -267 L0 -232 L12 -267 Z", W))           # shirt V
        if top != W:
            out.append(L("M-13 -266 L-4 -214 M13 -266 L4 -214", 2.2))  # lapels
        if tie:
            out.append(P("M-4 -258 L4 -258 L7 -222 L0 -212 L-7 -222 Z", O))
        if scarf:
            out.append(P("M-20 -268 Q0 -256 20 -268 L16 -252 Q0 -244 -16 -252 Z M-14 -252 L-22 -196 L-8 -198 L-4 -248 Z", O))
        out.append(P(arms[la], top))
        out.append(P(arms[ra], top))
        if hold == "folio":
            out.append(P("M-16 -244 L18 -244 L18 -196 L-16 -196 Z", O))
        for k in (la, ra):
            hx, hy = hands[k]
            out.append(C(hx, hy, 7, W))
        # head
        out.append(f'<rect x="-6" y="-282" width="12" height="16" fill="{W}" stroke="{K}" stroke-width="{SW}"/>')
        out.append(C(0, -298, 21, W))
        if hair == "long":
            out.append(P("M-22 -300 C-18 -326 18 -326 22 -300 Q8 -314 -10 -306 Q-16 -304 -22 -300 Z", K))
        elif hair == "bun":
            out.append(P("M-22 -298 C-20 -324 20 -324 22 -298 Q4 -312 -22 -298 Z", K))
        else:  # short
            out.append(P("M-22 -296 C-26 -326 26 -326 22 -296 Q12 -310 -6 -306 Q-16 -304 -22 -296 Z", K))
        out.append(f'<circle cx="-7" cy="-297" r="2.2" fill="{K}"/><circle cx="7" cy="-297" r="2.2" fill="{K}"/>')
        out.append(L("M-5 -287 Q0 -283 5 -287", 2.2))
        return f'<g transform="translate({x} {y}) scale({s})">' + "".join(out) + "</g>"


    def svg(body, label):
        n = len(made)
        made.append(1)
        return (f'<svg viewBox="0 34 300 512" role="img" aria-label="{label}" xmlns="http://www.w3.org/2000/svg">'
                f"{DEFS}{body}</svg>").replace("dots", f"dots{n}").replace("stripes", f"stripes{n}")


    def ground(x0=20, x1=280, y=540):
        return L(f"M{x0} {y} H{x1}", 2.4)


    def who():
        return svg(ground()
                   + person(84, 540, 1.24, hair="long", top=D, scarf=True, left="down", right="down")
                   + person(196, 540, 1.24, hair="bun", top=W, legs="url(#dots)", left="down", right="up"),
                   "Illustration: two partners standing together, one waving")


    def work():
        steps = "M10 540 V470 H80 V400 H150 V330 H220 V260 H290 V540 Z"
        body = P(steps, W) + L("M80 470 V540 M150 400 V540 M220 330 V540", 2)
        body += L("M262 260 V170", 3) + P("M262 172 L298 186 L262 200 Z", O)
        body += person(72, 470, 1.18, hair="bun", top=W, legs="url(#dots)", pose="step", left="down", right="up")
        return svg(body, "Illustration: a person climbing steps towards an orange flag")


    def world():
        bars = (P("M168 540 V420 H204 V540 Z", "url(#dots)") + P("M212 540 V330 H248 V540 Z", "url(#dots)")
                + P("M256 540 V220 H292 V540 Z", O))
        arrow = L("M170 380 L214 300 L240 316 L284 196", 3) + L("M266 194 L286 192 L284 212", 3)
        glass = person(84, 540, 1.3, hair="short", top="url(#stripes)", tie=True, left="down", right="fwd")
        lens = L("M204 240 L214 230", 6) + C(228, 216, 20, "#FFFFFF") + L("M218 206 Q224 202 230 204", 2.2)
        return svg(ground() + bars + arrow + glass + lens, "Illustration: a person studying a rising chart through a magnifying glass")


    def proof():
        pod = P("M62 540 V430 H238 V540 Z", W) + P("M150 456 l7 15 16 2 -12 11 3 16 -14 -8 -14 8 3 -16 -12 -11 16 -2 Z", O)
        cup = (P("M214 48 H250 V62 Q250 86 232 90 Q214 86 214 62 Z", O) + L("M214 56 Q202 58 206 70 Q210 78 216 76", 3)
               + L("M250 56 Q262 58 258 70 Q254 78 248 76", 3) + P("M226 90 H238 V100 H226 Z", O) + P("M218 100 H246 V108 H218 Z", K))
        return svg(ground() + pod + person(150, 430, 1.12, hair="long", top=D, scarf=False, left="down", right="up") + cup,
                   "Illustration: a person on a podium holding up an orange trophy")


    def forward():
        door = (P("M168 540 V150 H284 V540 Z", O) + P("M168 150 L212 172 V520 L168 540 Z", W)
                + f'<circle cx="203" cy="350" r="3.5" fill="{K}"/>')
        path = L("M20 540 H284", 2.4) + L("M70 512 H110 M126 494 H160", 2.4)
        return svg(path + door + person(92, 540, 1.2, hair="short", top=W, legs="url(#stripes)", pose="walk", left="down", right="down"),
                   "Illustration: a person walking towards an open door with orange light behind it")

    return [who(), work(), world(), proof(), forward()]


def s_index():
    """Contents: the five sections, what's in each, and where it starts. Each row links to its divider."""
    rows, n = [], 3                      # slide 1 cover, 2 contents, 3 first divider
    pics = toc_illustrations()
    for i, (title, sub, art, slides) in enumerate(SECTIONS, 1):
        rows.append(f'<li><a href="#slide-{n}"><span class="n">{i:02d}</span>'
                    f'<span class="t">{esc(title)}</span><span class="pic">{pics[i - 1]}</span></a></li>')
        n += 1 + len(slides)
    return "light", "Contents", [
        head("Contents", "What’s inside"),
        block(M0, 276, M1 - M0, f'<ol class="toc">{"".join(rows)}</ol>'),
    ]


SLIDES = [s_cover, s_index]
for n, (_, _, _, slides) in enumerate(SECTIONS, 1):
    SLIDES += [divider(n)] + [f for f, _ in slides]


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
.cover-for{font-size:[[22]];line-height:1.3;color:var(--muted);margin-bottom:[[24]]!important}
.brand-name{font-size:[[84]];line-height:1.04;letter-spacing:-.02em;color:var(--fg);text-wrap:balance}
.brand-logo{display:block!important;height:[[120]]!important;width:auto!important;max-width:100%}
.cover-line{font-size:[[34]];line-height:1.2;color:var(--o)}
.cover-date{font-size:[[20]];line-height:1.3;color:var(--muted);margin-top:[[12]]!important}
/* co-brand lockup: two mirrored, centred columns joined by the puzzle illustration */
.lockup{display:grid;grid-template-columns:1fr [[500]] 1fr;align-items:center;min-height:[[520]]}
.lockup>div{display:flex;flex-direction:column;justify-content:center;align-items:center;text-align:center;padding:0 [[40]]}
.lockup .link{padding:0}
.lockup .link img,.lockup .link svg{display:block;width:100%;height:auto}
.lockup .link img{transform:scaleX(-1)}
.lockup .lm img{width:[[460]]}
.lockup .svc{font-size:[[19]];line-height:1.3;text-wrap:balance;color:var(--muted);margin-top:[[24]]!important}
.cover-foot{text-align:center}
.stats{font-size:[[18]];line-height:1.2;text-align:right;color:var(--muted)}
.var{border-bottom:max(1px,.09em) dashed var(--o)}
.profiles .photo{width:[[184]];border-radius:50%;display:block;margin-bottom:[[26]]}
.prof .who{margin-bottom:[[30]]}
.prof .role a{white-space:nowrap}
.prof h3{font-size:[[30]];line-height:1.2}
.prof .role{font-size:[[18]];line-height:1.3;color:var(--o);margin:[[6]] 0 0!important}
.prof .role a{text-decoration:underline;text-underline-offset:.2em}
.prof .bio{font-size:[[20]];line-height:1.45;color:var(--muted);list-style:none;padding:0;margin:0}
.prof .bio li{font-size:1em}
.prof .bio li+li{margin-top:[[18]]}
.prof b{font-weight:400;color:var(--fg)}
.web{font-size:[[24]];line-height:1.3;color:var(--muted)}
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
.more{font-size:calc([[19]]);line-height:1.3;text-align:center;color:#5E5C58}
.fine{font-size:calc([[15]]);line-height:1.3;text-align:center;color:#8A8883;margin-top:[[6]]!important}

/* v2 slides */
.sec-num{font-size:[[190]];line-height:.85;color:var(--o);letter-spacing:-.04em;font-variant-numeric:tabular-nums}
.sec-title{font-size:[[84]];line-height:1.05;letter-spacing:-.02em;margin-top:[[28]]!important}
.sec-sub{font-size:[[28]];line-height:1.35;text-wrap:pretty;margin-top:[[18]]!important}
.sec-list{margin-top:[[44]]!important;border-top:1px solid rgba(249,249,244,.22)}
.sec-list li{display:flex;gap:[[16]];font-size:[[22]];line-height:1.3;padding:[[14]] 0;border-bottom:1px solid rgba(249,249,244,.22)}
.sec-art{display:flex;align-items:center;justify-content:center}
.sec-grid{display:grid;grid-template-columns:auto auto;gap:[[26]] [[40]]}
.sec-grid figure{margin:0}
.sec-grid img{display:block}
.sec-grid figcaption{margin-top:[[12]]}
.sec-grid figcaption b{display:block;font-weight:400;font-size:[[22]];line-height:1.2;color:var(--fg)}
.sec-grid figcaption span{display:block;font-size:[[18]];line-height:1.3;color:var(--o);margin-top:[[2]]}
.toc{list-style:none;padding:0;margin:0;display:grid;grid-template-columns:repeat(5,1fr)}
.toc li{border-left:max(1px,[[0.85]]) solid rgba(28,28,28,.12);min-height:[[660]];display:flex}
.toc li:last-child{border-right:max(1px,[[0.85]]) solid rgba(28,28,28,.12)}
.toc a{display:flex;flex-direction:column;flex:1;padding:0 [[26]] [[4]];color:inherit;text-decoration:none}
.toc .n{font-size:[[54]];line-height:1;color:var(--o);font-variant-numeric:tabular-nums;letter-spacing:-.02em}
.toc .t{font-size:[[36]];line-height:1.15;min-height:2.3em;margin-top:[[20]]}
.toc .pic{margin-top:auto;display:block}
.toc .pic svg{display:block;width:100%;height:auto}
.toc a:hover .t{color:var(--o)}
.sec-bar{position:absolute;display:grid;grid-template-columns:repeat(5,1fr);gap:[[10]]}
.sec-bar i{display:block;height:[[6]];border-radius:[[3]];background:rgba(249,249,244,.16)}
.sec-bar i.done{background:rgba(249,249,244,.55)}
.sec-bar i.on{background:var(--o)}
.sec-foot span{color:var(--muted)}
.sec-foot span.on{color:var(--fg)}
.sec-foot b{font-weight:400;color:var(--muted);margin-right:[[10]]}
.sec-foot span.on b{color:var(--o)}
.ico{display:block;width:[[52]];height:[[52]];color:var(--o);flex:none}
.diffs li{display:flex;align-items:center;gap:[[30]];padding:[[20]] 0;border-top:max(1px,[[0.85]]) solid var(--line-soft,rgba(28,28,28,.16))}
.diffs li:first-child{border-top:0;padding-top:0}
.diffs h3{font-size:[[32]];line-height:1.2}
.diffs p{font-size:[[22]];line-height:1.4;margin-top:[[4]]!important}
.diffs.long li{padding:[[22]] 0;align-items:flex-start}
.diffs.long li:first-child{padding-top:0}
.diffs.long .ico{width:[[46]];height:[[46]];margin-top:[[2]]}
.diffs.long h3{font-size:[[28]]}
.diffs.long p{font-size:[[20]];line-height:1.4}
.metrics{display:grid;grid-template-columns:repeat(4,1fr);text-align:left}
.stat{font-size:[[54]];line-height:1;color:var(--o);letter-spacing:-.02em;font-variant-numeric:tabular-nums}
.stat-l{font-size:[[20]];line-height:1.3;margin-top:[[8]]!important}
.small{font-size:[[20]];line-height:1.4;margin-top:[[10]]!important}
.cols3 .cell h3{font-size:[[30]];line-height:1.2;margin-bottom:[[14]]!important}
.cols3.read,.cols3.start{font-size:[[22]]}
.cols4.cycle{font-size:[[24]]}
.cols4.cycle h3{font-size:[[36]];margin-bottom:[[20]]!important}
.cols4.cycle li+li{margin-top:[[6]]}
.cols3.start{font-size:[[26]]}
.cols3.start .cell{padding-top:[[34]]}
.cols3.start .cell h3{font-size:[[36]];margin-bottom:[[20]]!important}
.cols3.start li+li{margin-top:[[14]]}
.cols3.start .when{margin-bottom:[[14]]!important}
.chips{font-size:[[28]];line-height:1.4}
.when{font-size:[[18]];line-height:1.3;color:var(--muted);margin-bottom:[[10]]!important}
.stair{white-space:normal;padding:[[26]] [[28]];background:var(--bg);color:var(--fg)}
/* progressively darker as the steps climb */
.stair.s1{--bg:#E6E5E0;--fg:#1C1C1C;--muted:#5E5C58}
.stair.s2{--bg:#C4C3BE;--fg:#1C1C1C;--muted:#3F3E3A}
.stair.s3{--bg:#5E5D59;--fg:#F9F9F4;--muted:#DCDBD5}
.stair.s4{--bg:#1C1C1C;--fg:#F9F9F4;--muted:#C4C4C0;box-shadow:inset 0 max(2px,[[4]]) 0 var(--o)}
.stair-meta{display:flex;align-items:center;gap:[[12]];margin-bottom:[[14]]!important}
.stair-meta .ico{width:[[40]];height:[[40]];color:var(--o);flex:none}
.stair-meta .num{display:inline;margin:0}
.stair h3{font-weight:400;font-size:[[30]];line-height:1.15;margin-bottom:[[12]]!important}
.stair li{position:relative;padding-left:[[22]];font-size:[[20]];line-height:1.4;color:var(--muted)}
.stair li::before{content:"";position:absolute;left:0;top:.7em;width:[[8]];height:max(1px,[[1.5]]);background:var(--o)}
.stair ul{list-style:none;padding:0;margin:0}
.cols4.case4{column-gap:[[48]]}
.case4 .case-col{font-size:[[20]]}
.case-col.outcome{border-top-color:var(--o)}
.cq{color:var(--fg)}
.cq-by{font-size:[[17]];margin-top:[[4]]!important}
.lead-prof .lead-photo{width:[[170]];border-radius:50%;margin-bottom:[[22]]}
.lead-prof .bio{font-size:[[22]]}
.why li{grid-template-columns:[[56]] 1fr}
.why p{font-size:[[24]];line-height:1.4}
.start .then{opacity:.75}
.ask{font-size:[[50]];line-height:1.15;letter-spacing:-.01em;margin-top:[[18]]!important}
.by{margin-top:[[20]]!important}
.contact{font-size:[[22]];line-height:1.5;margin-top:[[12]]!important;color:var(--fg)}

/* slide number above each slide, for reference (deck view only) */
.slide-no{width:100%;max-width:1280px;margin:0;font-size:13px;line-height:1.2;color:var(--chrome);font-variant-numeric:tabular-nums}
.slide-no b{font-weight:600;color:#1C1C1C}
.present .slide-no{display:none}
@media print{.slide-no{display:none}}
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

# Old size (px on the 1920 grid) -> presentation size. 1px = 0.5pt on a 13.33in slide,
# so body copy lands at 14-15pt, labels at 12pt minimum and titles at 30-36pt.
TYPE = {15: 24, 17: 24, 18: 24, 19: 24, 20: 28, 21: 28, 22: 30, 23: 30, 24: 32, 26: 34,
        28: 36, 30: 38, 32: 40, 34: 42, 36: 44, 44: 52, 48: 60, 50: 60, 54: 64, 60: 72, 84: 96}

JS = """
// Fit: if bigger type makes two pieces of a slide touch, ease that slide's type down a step at a time.
function parts(slide){
  const out=[];
  for(const el of slide.children){
    const rects=[];let text=false;
    if(el.tagName==='IMG'||el.classList.contains('rule')){rects.push(el.getBoundingClientRect())}
    else{
      const w=document.createTreeWalker(el,NodeFilter.SHOW_TEXT);let n;
      while((n=w.nextNode())){if(!n.data.trim())continue;const r=document.createRange();r.selectNodeContents(n);rects.push(...r.getClientRects());text=true}
      el.querySelectorAll('img').forEach(i=>rects.push(i.getBoundingClientRect()));
    }
    if(rects.length)out.push({rects,text});
  }
  return out;
}
function clash(slide){
  const b=slide.getBoundingClientRect(),t=1;
  const ps=parts(slide);
  for(const p of ps)if(p.text)for(const r of p.rects)if(r.right>b.right+t||r.bottom>b.bottom+t)return true;
  for(let i=0;i<ps.length;i++)for(let j=i+1;j<ps.length;j++){if(!ps[i].text&&!ps[j].text)continue;for(const a of ps[i].rects)for(const c of ps[j].rects)
    if(a.width&&c.width&&a.left<c.right-t&&c.left<a.right-t&&a.top<c.bottom-t&&c.top<a.bottom-t)return true;}
  return false;
}
function fit(){
  document.querySelectorAll('.slide').forEach(s=>{
    let f=1;s.style.setProperty('--fs',f);
    while(f>0.72&&clash(s)){f=+(f-0.03).toFixed(2);s.style.setProperty('--fs',f)}
    s.dataset.fit=f;
  });
}
document.fonts.ready.then(fit);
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
    cache = HERE / "fonts" / "inter-static.css"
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
    css = re.sub(r"font-size:\[\[([\d.]+)\]\]",
                 lambda m: f"font-size:calc(var(--fs,1) * {u(TYPE.get(float(m.group(1)), float(m.group(1))))})", CSS)
    css = re.sub(r"\[\[([\d.]+)\]\]", lambda m: u(float(m.group(1))), css)
    sections = []
    for n, make in enumerate(SLIDES, 1):
        theme, label, els, *rest = make()
        notes = ""
        if rest and rest[0]:
            notes = ('<details class="notes"><summary>Speaker notes</summary><div>'
                     + "".join(f"<p>{mark(n)}</p>" for n in rest[0]) + "</div></details>")
        sections.append(f'<div class="frame" id="slide-{n}">'
                        f'<p class="slide-no"><b>{n:02d}</b> / {len(SLIDES)} · {esc(label)}</p>'
                        f'<section class="slide {theme}" aria-label="{n}. {esc(label)}">\n  '
                        + "\n  ".join(els) + f"\n</section>{notes}</div>")
    page = f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<script src="../../gate.js"></script>
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Leadership Mavericks × {esc(PITCH['brand'])}: Partner Presentation v2</title>
{inter_fonts()}
<style>{css}</style>
</head>
<body>
<header class="bar"><span><b>Leadership Mavericks</b> · Partner presentation v2 for {mark(PITCH['brand'])} · {len(SLIDES)} slides in {len(SECTIONS)} sections</span>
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
