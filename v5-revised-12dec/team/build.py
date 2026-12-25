"""Builds the partner profile pages: v5/team/<slug>/index.html.

Edit the PARTNERS data below and run:  python team/build.py   (from v5/)
The pages are generated; edits made directly to index.html are overwritten on the next build.
Bios are written from the partner pages on leadershipmavericks.com/teams/<name>/ and rewritten in December 2026, as are the quotes: an introduction, then one paragraph each on the journey, what they do best and what they believe.
"""
import html
import pathlib

ROOT = pathlib.Path(__file__).resolve().parent
A = '../../assets/'
HOME = '../../home.html'

PARTNERS = [
    dict(
        slug='lakshmi-prasanna', first='Lakshmi', name='Lakshmi Prasanna', role='Founding Partner',
        photo='partner-lakshmi.jpg', illo=('partner-lakshmi-illustration.svg', 757, 921),
        email='lakshmi@leadershipmavericks.com', phone='+91 99454 48258',
        linkedin='https://www.linkedin.com/in/mavericklakshmi',
        quote='When I hire a leader, I’m hiring for the business as it is today and for the one it plans to become. The right person changes what an organisation believes it can do.',
        bio=[
            'Lakshmi is a Founding Partner at Leadership Mavericks and a trusted adviser on executive search and succession planning.',
            'Lakshmi began as an entrepreneur, then found her calling in leadership hiring. Her career took her through leading search firms, including Korn Ferry International and Heidrick &amp; Struggles, and on to Stanton Chase, where she led the Technology Practice in India. She went on to co-found Leadership Mavericks. Along the way, she has led searches for major companies in telecom, semiconductors, e-commerce and hardware, and her work now extends well beyond technology.',
            'Succession planning is where Lakshmi stands out. She helps organisations set clear, long-term goals for leadership, then find the people who can meet them. She is also known for her tenacity: once a search begins, she stays with it until the right leader is found.',
            'Strong organisations plan for leadership before they need it. Lakshmi also believes that how a leader works with people matters as much as what they have achieved, a view shaped by her background in sociology and psychology.',
        ],
        focus=['Succession planning', 'Executive search'],
        previously=['Stanton Chase, Technology Practice India', 'Heidrick &amp; Struggles', 'Korn Ferry International'],
        education=['Dual degrees in sociology and psychology', 'SCMHRD'],
        sectors=['Telecom', 'Semiconductor', 'E-commerce', 'Hardware'],
    ),
    dict(
        slug='monika-pathak', first='Monika', name='Monika Pathak', role='Founding Partner',
        photo='partner-monika.jpg', illo=('partner-monika-illustration.svg', 999, 817),
        email='monika@leadershipmavericks.com', phone='+91 98101 39824',
        linkedin='https://www.linkedin.com/in/maverickmonika',
        quote='I evaluate leaders not just by what they have achieved, but by how they think, navigate uncertainty, and enable others to succeed. Their influence extends far beyond the role they are hired for.',
        bio=[
            'Monika is a Founding Partner at Leadership Mavericks, specialising in senior leadership search and talent strategy.',
            'A philosophy graduate, Monika built her career in executive search, guiding the global technology practice at firms including Heidrick &amp; Struggles and Stanton Chase. She then moved to the client’s side at Cisco, heading leadership hiring across engineering, sales and services and establishing the processes behind its talent strategy. She brought both perspectives with her when she co-founded Leadership Mavericks.',
            'Monika’s strength is evaluating leaders. Every search is backed by careful preparation, talent mapping and a clear assessment framework. Having been a client herself, she knows the pressure hiring managers face and how to balance a company’s internal process with the rigour a senior search demands. Her work spans IT, telecom, consulting and e-commerce.',
            'Hiring a leader has to go beyond résumés and interviews. Monika believes in a hands-on, human approach, and in standing by clients and candidates at every step of the decision.',
        ],
        focus=['Leadership search', 'Talent strategy'],
        previously=['Cisco, leadership hiring', 'Heidrick &amp; Struggles, global technology practice', 'Stanton Chase'],
        education=['BA Philosophy, Lady Sriram College, Delhi University'],
        sectors=['IT', 'IT Services', 'Telecom', 'Consulting', 'E-commerce'],
    ),
    dict(
        slug='saba-alam', first='Saba', name='Saba Alam', role='Senior Partner',
        photo='partner-saba.jpg', illo=('partner-saba-illustration.svg', 878, 901),
        email='saba@leadershipmavericks.com', phone='+91 99717 19776',
        linkedin='https://www.linkedin.com/in/noorussaba',
        quote='Every leadership search begins with understanding the business, its evolving context and its ambitions. Finding the right leader often means looking beyond conventional choices.',
        bio=[
            'Saba is a Senior Partner at Leadership Mavericks, helping founders and established organisations hire the leaders who can take their vision forward.',
            'With degrees in commerce and business administration, Saba built her career in the talent industry, with tenures at Egon Zehnder, LinkedIn and Heidrick &amp; Struggles. That path gave her a broad view of leadership hiring. Today she works with start-ups in technology and beyond, with education and social enterprise, and on CXO searches, most often in finance and human resources.',
            'Saba connects what is changing in the market with what is happening inside a company, and turns that into a clear hiring decision. She is at her best when the business is new, the role is still evolving and there is no obvious template to follow. Her close attention to detail brings out insights that others may miss.',
            'Every client’s context is different, so every search should be too. Saba believes in questioning the popular choice, and in the power of the right connection to help clients, candidates and society move forward.',
        ],
        focus=['CXO hiring in finance and HR', 'Leadership hiring'],
        previously=['Egon Zehnder', 'LinkedIn', 'Heidrick &amp; Struggles'],
        education=['B.Com and MBA, Devi Ahilya Vishwavidhyalaya, Indore'],
        sectors=['Start-ups', 'Ed-tech', 'Technology', 'Education', 'Social enterprise'],
    ),
    dict(
        slug='panini-balaji', first='Panini', name='Panini Balaji', role='Senior Partner',
        photo='partner-panini.jpg', illo=('partner-panini-illustration.svg', 772, 849),
        email='panini@leadershipmavericks.com', phone='+91 97409 06487',
        linkedin='https://www.linkedin.com/in/paninibalaji',
        quote='For me, leadership search is about more than finding the right person. It is about creating a relationship where both the individual and the organisation have the opportunity to thrive.',
        bio=[
            'Panini is a Senior Partner at Leadership Mavericks, helping organisations find, develop and retain the leaders they need to grow.',
            'Panini’s journey runs from Varanasi, where she grew up and studied at Banaras Hindu University (BHU), to Silicon Valley and then Bangalore. She has founded and expanded businesses, and held several leadership roles at Allegis, including Head of HR. There she also played a central part in establishing the executive search brand Allegis Partners in India.',
            'Panini has a gift for spotting talent and for understanding where it will thrive. Having led HR from within, she looks beyond the appointment itself: how a leader will settle in, build a team and grow with the organisation. She also helps clients broaden their view of where good leaders can be found.',
            'Lasting careers and strong organisations are built on trust. Panini believes in honest relationships, in diversity and inclusion, and in matching people with the right opportunity. Her favourite holiday is still a cup of chai by the ghats, waiting for the sunrise.',
        ],
        focus=['Talent spotting', 'Management &amp; retention', 'Diversity &amp; inclusion'],
        previously=['Allegis, Head of HR', 'Allegis Partners India', 'Silicon Valley, USA'],
        education=['Banaras Hindu University (BHU)'],
        sectors=[],
    ),
]

LI = '<svg width="16" height="16" viewBox="0 0 24 24" fill="currentColor" aria-hidden="true"><path d="M4.98 3.5a2.5 2.5 0 11-.01 5 2.5 2.5 0 01.01-5zM3 9.75h4V21H3zM9.5 9.75h3.8v1.6h.06c.53-1 1.83-2.05 3.77-2.05 4.03 0 4.77 2.65 4.77 6.1V21h-4v-4.9c0-1.17-.02-2.68-1.63-2.68-1.64 0-1.89 1.28-1.89 2.6V21h-4z"></path></svg>'
ARROW = '<svg width="36" height="12" viewBox="0 0 40 12" fill="none" stroke="currentColor" stroke-width="1.4" aria-hidden="true"><path d="M0 6h38M33 1l5 5-5 5"></path></svg>'
OUT = '<svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.6" aria-hidden="true"><path d="M7 17L17 7M8 7h9v9"></path></svg>'
OUT18 = OUT.replace('width="16" height="16"', 'width="18" height="18"')


def ul(items):
    return '<ul>' + ''.join(f'<li>{i}</li>' for i in items) + '</ul>'


def page(p):
    esc = html.escape
    tel = 'tel:' + p['phone'].replace(' ', '')
    illo, iw, ih = p['illo']
    others = [o for o in PARTNERS if o['slug'] != p['slug']]
    lead = ' class="lead"'
    bio = ''.join(
        f'<p{lead} data-reveal style="--d:0">{t}</p>' if i == 0
        else f'<div class="p-bio-part" data-reveal style="--d:{i}"><p>{t}</p></div>'
        for i, t in enumerate(p['bio']))
    tags = ''
    if p['sectors']:
        tags = (f'<div data-reveal style="--d:{len(p["bio"])}"><h3 class="sr">Sectors</h3>'
                '<ul class="p-tags">' + ''.join(f'<li>{s}</li>' for s in p['sectors']) + '</ul></div>')
    cards = ''.join(f'''
      <a class="p-card" href="../{o['slug']}/index.html" data-reveal style="--d:{i}">
        <div class="p-card-media">
          <img class="p-card-photo" src="{A}{o['photo']}" alt="" width="960" height="960" loading="lazy">
          <span class="p-card-illo"><img src="{A}{o['illo'][0]}" alt="" width="{o['illo'][1]}" height="{o['illo'][2]}" loading="lazy"></span>
        </div>
        <div class="p-card-info"><div><h3>{o['name']}</h3><p>{o['role']}</p></div>{OUT18}</div>
      </a>''' for i, o in enumerate(others))
    desc = html.unescape(p['bio'][0])
    return f'''<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<script src="../../../gate.js"></script>
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{p['name']} — Leadership Mavericks</title>
<meta name="description" content="{esc(desc)}">
<meta property="og:type" content="profile">
<meta property="og:site_name" content="Leadership Mavericks">
<meta property="og:title" content="{p['name']}, {p['role']} — Leadership Mavericks">
<meta property="og:image" content="{A}{p['photo']}">
<script type="application/ld+json">
{{"@context":"https://schema.org","@type":"Person","name":"{p['name']}","jobTitle":"{p['role']}","worksFor":{{"@type":"Organization","name":"Leadership Mavericks"}},"email":"mailto:{p['email']}","telephone":"{p['phone']}","sameAs":["{p['linkedin']}"]}}
</script>
<link rel="preconnect" href="https://fonts.googleapis.com">
<link href="https://fonts.googleapis.com/css2?family=Inter:opsz,wght@14..32,300..700&amp;display=swap" rel="stylesheet">
<link rel="stylesheet" href="../team.css">
</head>
<body>

<header class="p-top">
  <div class="wrap p-top-in">
    <a class="p-logo" href="{HOME}" aria-label="Leadership Mavericks home"><img src="{A}logo.png" alt="Leadership Mavericks"></a>
    <nav class="p-nav" aria-label="Primary">
      <a href="{HOME}">Home</a>
      <a href="{HOME}#team">About Us</a>
      <a href="{HOME}#services">Services</a>
      <a class="p-nav-cta" href="{HOME}#contact">Contact Us</a>
    </nav>
    <button type="button" class="p-menu-btn" aria-expanded="false" aria-controls="p-mnav" aria-label="Open menu">
      <svg class="i-open" width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" aria-hidden="true"><path d="M4 8h16M4 16h16"></path></svg>
      <svg class="i-close" width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" aria-hidden="true"><path d="M6 6l12 12M18 6L6 18"></path></svg>
    </button>
  </div>
  <nav id="p-mnav" class="p-mnav" aria-label="Mobile" hidden>
    <a href="{HOME}">Home</a>
    <a href="{HOME}#team">About Us</a>
    <a href="{HOME}#services">Services</a>
    <a class="p-mcta" href="{HOME}#contact">Contact Us</a>
  </nav>
</header>

<section class="p-head" aria-labelledby="p-name">
  <svg class="p-grain" width="100%" height="100%" aria-hidden="true">
    <filter id="grain"><feTurbulence type="fractalNoise" baseFrequency=".9" numOctaves="2" stitchTiles="stitch"></feTurbulence><feColorMatrix values="0 0 0 0 0.11  0 0 0 0 0.10  0 0 0 0 0.09  0 0 0 .09 0"></feColorMatrix></filter>
    <rect width="100%" height="100%" filter="url(#grain)"></rect>
  </svg>
  <div class="wrap p-head-in">
    <nav aria-label="Breadcrumb"><p class="p-crumb rise" style="--d:0ms"><a href="{HOME}#team">The Mavericks</a><span aria-hidden="true">/</span><span aria-current="page">{p['name']}</span></p></nav>
    <div class="p-portrait rise" style="--d:60ms">
      <div class="p-portrait-disc"><img src="{A}{p['photo']}" alt="Photo of {p['name']}" width="960" height="960"></div>
      <div class="p-avatar"><img src="{A}{illo}" alt="" width="{iw}" height="{ih}"></div>
    </div>
    <div class="rise" style="--d:120ms">
      <p class="p-eyebrow">{p['role']}</p>
      <h1 id="p-name" class="p-name">{p['name']}</h1>
    </div>
    <figure class="p-quote rise" style="--d:180ms">
      <blockquote><p><span class="p-qmark" aria-hidden="true">“</span>{p['quote']}<span class="p-qmark" aria-hidden="true">”</span></p></blockquote>
    </figure>
    <div class="p-actions rise" style="--d:240ms">
      <a class="btn btn-ink" href="mailto:{p['email']}">Email {p['first']}{ARROW}</a>
      <a class="btn btn-line" href="{p['linkedin']}" target="_blank" rel="noopener">{LI}LinkedIn<span class="sr"> (opens in a new tab)</span></a>
    </div>
  </div>
</section>

<main>
<section class="p-body" aria-labelledby="about-h">
  <div class="wrap p-grid">
    <aside class="p-side" data-reveal aria-label="{p['first']} at a glance">
      <div class="p-side-card">
        <div class="p-side-role"><span>{p['role']}</span><span>Leadership Mavericks</span></div>
        <dl class="p-facts">
          <div><dt>Focus</dt><dd><ul class="p-chips">{''.join(f'<li>{i}</li>' for i in p['focus'])}</ul></dd></div>
          <div><dt>Previously</dt><dd><ul class="p-ticks">{''.join(f'<li>{i}</li>' for i in p['previously'])}</ul></dd></div>
          <div><dt>Education</dt><dd><ul class="p-plain">{''.join(f'<li>{i}</li>' for i in p['education'])}</ul></dd></div>
        </dl>
      </div>
      <ul class="p-contact" aria-label="Contact {p['first']}">
        <li><a href="mailto:{p['email']}"><svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.6" aria-hidden="true"><rect x="3" y="5" width="18" height="14" rx="2"></rect><path d="M3.5 6.5L12 13l8.5-6.5"></path></svg><span>{p['email']}</span></a></li>
        <li><a href="{tel}"><svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.6" aria-hidden="true"><path d="M5 4h4l2 5-2.5 1.5a11 11 0 005 5L15 13l5 2v4a1 1 0 01-1 1A16 16 0 014 5a1 1 0 011-1z"></path></svg><span>{p['phone']}</span></a></li>
        <li><a href="{p['linkedin']}" target="_blank" rel="noopener"><svg width="18" height="18" viewBox="0 0 24 24" fill="currentColor" aria-hidden="true"><path d="M4.98 3.5a2.5 2.5 0 11-.01 5 2.5 2.5 0 01.01-5zM3 9.75h4V21H3zM9.5 9.75h3.8v1.6h.06c.53-1 1.83-2.05 3.77-2.05 4.03 0 4.77 2.65 4.77 6.1V21h-4v-4.9c0-1.17-.02-2.68-1.63-2.68-1.64 0-1.89 1.28-1.89 2.6V21h-4z"></path></svg><span>LinkedIn</span>{OUT}<span class="sr"> (opens in a new tab)</span></a></li>
      </ul>
    </aside>
    <div class="p-bio">
      <h2 id="about-h" class="h2" data-reveal>About {p['first']}</h2>
      {bio}
      {tags}
    </div>
  </div>
</section>

<section class="p-cta" aria-labelledby="cta-h">
  <h2 id="cta-h" data-reveal>Ready To Look Beyond The Obvious?</h2>
  <p data-reveal style="--d:1">Tell {p['first']} about the role. The partner who takes your brief runs your search.</p>
  <div class="p-actions" data-reveal style="--d:2">
    <a class="btn btn-ink" href="mailto:{p['email']}">Email {p['first']}{ARROW}</a>
    <a class="btn btn-line" href="{tel}">Call {p['phone']}</a>
  </div>
</section>

<section class="p-others" aria-labelledby="others-h">
  <div class="wrap">
    <h2 id="others-h" class="h2" data-reveal>The Other Mavericks</h2>
    <div class="p-cards">{cards}
    </div>
  </div>
</section>
</main>

<footer>
  <div class="wrap">
    <div class="f-top">
      <div>
        <img src="{A}logo.png" alt="Leadership Mavericks">
        <p>Open to your next leadership role? <a href="{HOME}#contact" style="color:var(--paper);font-weight:500;text-decoration:underline;text-underline-offset:5px">Share your profile with us</a></p>
      </div>
      <div>
        <nav class="f-nav" aria-label="Footer">
          <a href="{HOME}#services">Services</a>
          <a href="{HOME}#team">About Us</a>
          <a href="{HOME}#contact">Contact Us</a>
          <a href="https://in.linkedin.com/company/leadership-mavericks" target="_blank" rel="noopener" class="f-li">{LI}LinkedIn<span class="sr"> (opens in a new tab)</span></a>
        </nav>
        <address>Reach out to our partners in person in Delhi | Bangalore | Any place with Potential | Works Globally.</address>
      </div>
    </div>
    <div class="f-base"><span>© 2026 Leadership Mavericks</span><span>Executive search. Independent thinking.</span></div>
  </div>
</footer>

<script>
(function () {{
  var btn = document.querySelector('.p-menu-btn'), nav = document.getElementById('p-mnav');
  if (btn && nav) btn.addEventListener('click', function () {{
    var open = btn.getAttribute('aria-expanded') !== 'true';
    btn.setAttribute('aria-expanded', open); btn.setAttribute('aria-label', open ? 'Close menu' : 'Open menu');
    nav.hidden = !open;
  }});
  if (!('IntersectionObserver' in window)) return;
  document.documentElement.classList.add('js');
  var io = new IntersectionObserver(function (es) {{
    es.forEach(function (e) {{ if (e.isIntersecting) {{ e.target.setAttribute('data-in', ''); io.unobserve(e.target); }} }});
  }}, {{ rootMargin: '0px 0px -8% 0px', threshold: 0.12 }});
  document.querySelectorAll('[data-reveal]').forEach(function (el) {{ io.observe(el); }});
}})();
</script>
</body>
</html>
'''


for p in PARTNERS:
    d = ROOT / p['slug']
    d.mkdir(exist_ok=True)
    (d / 'index.html').write_text(page(p), encoding='utf-8', newline='\n')
    print('wrote', d.relative_to(ROOT.parent) / 'index.html')
