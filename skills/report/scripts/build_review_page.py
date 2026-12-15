"""Build one HTML review page from a filled /report deck folder (Review-page flow).

The page shows every slide at half size in deck order, each with its speaker notes, an
Approve / Change choice and a comment box, plus "Approve all" and "Copy my review". It is one
self-contained file: slides render from the deck's own deck.css and slide HTML inside sandboxed
frames, so it works opened locally or published as a private Claude artifact page. The only
outside request is the DM Sans stylesheet from Google Fonts.

Usage:
  python3 scripts/build_review_page.py <deck_root> <out.html> [--title "..."] [--test-label "..."]
           [--note "a call you made, for the researcher to check"] ...

<deck_root> is the folder that holds project/deck.json, project/deck.css and project/slides/.
"""
import argparse
import html
import json
import re
from pathlib import Path

FONT = "https://fonts.googleapis.com/css2?family=DM+Sans:wght@400;500;700&display=swap"


def load_deck(root):
    project = Path(root) / "project"
    index = json.loads((project / "deck.json").read_text(encoding="utf-8"))
    css = (project / "deck.css").read_text(encoding="utf-8")
    slides = []
    for sid in index.get("order") or []:
        if not re.fullmatch(r"[A-Za-z0-9_-]{1,64}", sid):
            raise ValueError(f"bad slide id: {sid!r}")
        src = (project / "slides" / f"{sid}.html").read_text(encoding="utf-8")
        notes = re.search(r"<aside>(.*?)</aside>", src, re.S)
        body = re.sub(r"<aside>.*?</aside>", "", src, flags=re.S)
        title = re.search(r"<h[12][^>]*>(.*?)</h[12]>", body, re.S)
        slides.append({
            "id": sid,
            "html": body,
            "title": html.unescape(re.sub(r"<[^>]+>", "", title.group(1))).strip() if title else sid,
            "notes": html.unescape(notes.group(1)).strip() if notes else "",
        })
    return index, css, slides


def build(root, out, title=None, test_label=None, notes=()):
    index, css, slides = load_deck(root)
    title = title or index.get("title") or "Report deck"
    data = json.dumps({"css": css, "slides": slides, "font": FONT}, ensure_ascii=False).replace("</", "<\\/")
    calls = "".join(f"<li>{html.escape(n)}</li>" for n in notes)
    test = f'<p class="test">{html.escape(test_label)}</p>' if test_label else ""
    page = f"""<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Review: {html.escape(title)}</title>
<meta name="claude:search" content="A one-page review of a research report slide deck before it is built. Each slide is shown with its speaker notes and an approve or change choice; the reviewer copies one summary back to the chat.">
<style>
:root{{color-scheme:light}}*{{box-sizing:border-box;min-width:0}}
body{{margin:0;background:#F6F4EF;color:#1A1A1A;font:15px/1.5 'DM Sans',Arial,sans-serif}}
.wrap{{max-width:1500px;margin:0 auto;padding:24px 20px 120px}}
h1{{font-size:24px;line-height:1.2;margin:0 0 6px;color:#003D29}} .sub{{color:#555;margin:0 0 14px}}
.test{{background:#FFF2CC;color:#6F4A00;border-radius:8px;padding:8px 12px;font-weight:700;margin:0 0 14px}}
.box{{background:#fff;border:1px solid #E3DED3;border-radius:10px;padding:14px 16px;margin:0 0 12px}}
.box h2{{font-size:15px;margin:0 0 6px;color:#003D29}} .box ul{{margin:0;padding-left:18px}}
.slide{{display:grid;grid-template-columns:minmax(0,960px) minmax(0,1fr);gap:18px;background:#fff;border:1px solid #E3DED3;border-radius:12px;padding:14px;margin:0 0 14px}}
.slide.ok{{box-shadow:inset 4px 0 0 #2E7D32}} .slide.chg{{box-shadow:inset 4px 0 0 #ECAA01}}
.frame{{position:relative;width:100%;aspect-ratio:16/9;overflow:hidden;border-radius:6px;border:1px solid #E3DED3}}
.frame iframe{{position:absolute;left:0;top:0;width:1920px;height:1080px;border:0;transform-origin:0 0}}
.hd{{display:flex;gap:8px;align-items:center;margin:0 0 6px}} .n{{background:#003D29;color:#FAF1E5;border-radius:999px;min-width:26px;height:26px;display:inline-flex;align-items:center;justify-content:center;font-weight:700;font-size:12px}}
.name{{font-weight:700}} .st{{margin-left:auto;font-size:13px;font-weight:700}}
.lbl{{font-size:12px;color:#777;margin:10px 0 2px}} .notes{{margin:0}}
.btns{{display:flex;gap:8px;margin:12px 0 8px;flex-wrap:wrap}}
button{{font:inherit;font-weight:700;border:1px solid #CFC8BA;background:#fff;border-radius:8px;padding:8px 14px;min-height:44px;cursor:pointer}}
button.on.okb{{background:#E3F4E6;border-color:#2E7D32}} button.on.chb{{background:#FFF3CF;border-color:#ECAA01}}
button:focus-visible,textarea:focus-visible{{outline:3px solid #003D29;outline-offset:2px}}
textarea{{width:100%;min-height:70px;font:16px/1.4 'DM Sans',Arial,sans-serif;border:1px solid #CFC8BA;border-radius:8px;padding:8px}}
.bar{{position:fixed;left:0;right:0;bottom:0;background:#fff;border-top:1px solid #E3DED3;padding:10px 20px;display:flex;gap:12px;align-items:center;flex-wrap:wrap}}
.bar .primary{{background:#003D29;color:#FAF1E5;border-color:#003D29}} #out{{width:100%;display:none}}
@media(max-width:1000px){{.slide{{grid-template-columns:1fr}}}}
</style></head><body><div class="wrap">
<h1>Review: {html.escape(title)}</h1>
<p class="sub">{len(slides)} slides · nothing is built until you approve</p>
{test}
<div class="box"><h2>What to do</h2><ul><li>Mark each slide Approve or Change (or use Approve all), add a note where something should change, then Copy my review and paste it in the chat.</li></ul></div>
{f'<div class="box"><h2>Calls made while drafting (say if you disagree)</h2><ul>{calls}</ul></div>' if calls else ''}
<div id="slides"></div>
</div>
<div class="bar"><button id="all">Approve all</button><button class="primary" id="copy">Copy my review</button><span id="count"></span><textarea id="out" readonly aria-label="Your review, to copy"></textarea></div>
<script type="application/json" id="deck">{data}</script>
<script>
{{
const D = JSON.parse(document.getElementById('deck').textContent);
const KEY = 'report-review:' + document.title;
let st = {{s: {{}}, c: {{}}}};
try {{ st = Object.assign(st, JSON.parse(localStorage.getItem(KEY) || '{{}}')); }} catch (e) {{}}
const save = () => {{ try {{ localStorage.setItem(KEY, JSON.stringify(st)); }} catch (e) {{}} paint(); }};
const wrap = document.getElementById('slides');
const head = '<!DOCTYPE html><html><head><meta charset="utf-8"><link rel="stylesheet" href="' + D.font + '"><style>' + D.css +
  ' html,body{{margin:0;overflow:hidden}} body>section{{width:1920px;height:1080px;overflow:hidden;box-sizing:border-box;position:relative}} .footer .mark{{visibility:hidden}} .footer .pnum::before{{content:none}}</style></head><body>';
D.slides.forEach((s, i) => {{
  const n = i + 1;
  const a = document.createElement('article');
  a.className = 'slide'; a.dataset.n = n;
  a.innerHTML = '<div class="frame"><iframe sandbox title="Slide ' + n + '" loading="lazy"></iframe></div>' +
    '<div><div class="hd"><span class="n">' + n + '</span><span class="name"></span><span class="st"></span></div>' +
    '<p class="lbl">Speaker notes</p><p class="notes"></p>' +
    '<div class="btns"><button class="okb" data-v="ok">Approve</button><button class="chb" data-v="chg">Change</button></div>' +
    '<textarea aria-label="What should change on slide ' + n + '"></textarea></div>';
  a.querySelector('.name').textContent = s.title;
  a.querySelector('.notes').textContent = s.notes;
  const blob = new Blob([head + s.html + '</body></html>'], {{type: 'text/html'}});
  a.querySelector('iframe').src = URL.createObjectURL(blob);
  a.querySelectorAll('button').forEach(b => b.onclick = () => {{ st.s[n] = b.dataset.v; save(); }});
  const ta = a.querySelector('textarea'); ta.value = st.c[n] || '';
  ta.oninput = () => {{ st.c[n] = ta.value; if (ta.value) st.s[n] = 'chg'; save(); }};
  wrap.appendChild(a);
}});
const fit = () => document.querySelectorAll('.frame').forEach(f => {{ f.querySelector('iframe').style.transform = 'scale(' + (f.clientWidth / 1920) + ')'; }});
const ro = new ResizeObserver(fit); document.querySelectorAll('.frame').forEach(f => ro.observe(f));
function paint() {{
  let ok = 0, ch = 0;
  document.querySelectorAll('.slide').forEach(a => {{
    const v = st.s[a.dataset.n];
    a.classList.toggle('ok', v === 'ok'); a.classList.toggle('chg', v === 'chg');
    a.querySelectorAll('button').forEach(b => b.classList.toggle('on', b.dataset.v === v));
    a.querySelector('.st').textContent = v === 'ok' ? 'Approved' : v === 'chg' ? 'Change' : '';
    if (v === 'ok') ok++; if (v === 'chg') ch++;
  }});
  document.getElementById('count').textContent = ok + ' approved · ' + ch + ' to change · ' + (D.slides.length - ok - ch) + ' not reviewed';
}}
document.getElementById('all').onclick = () => {{ D.slides.forEach((s, i) => {{ if (st.s[i + 1] !== 'chg') st.s[i + 1] = 'ok'; }}); save(); }};
document.getElementById('copy').onclick = async () => {{
  const ids = D.slides.map((s, i) => i + 1);
  const ok = ids.filter(n => st.s[n] === 'ok'), ch = ids.filter(n => st.s[n] === 'chg'), none = ids.filter(n => !st.s[n]);
  let t = 'Report review: ' + document.title.replace(/^Review: /, '') + '\\nApproved slides: ' + (ok.join(', ') || 'none') + '\\n';
  if (ch.length) t += 'Changes:\\n' + ch.map(n => '- Slide ' + n + ' (' + D.slides[n - 1].title + '): ' + (st.c[n] || '(no note)')).join('\\n') + '\\n';
  if (none.length) t += 'Not reviewed: ' + none.join(', ') + '\\n';
  const out = document.getElementById('out');
  try {{ await navigator.clipboard.writeText(t); document.getElementById('count').textContent = 'Copied. Paste it in the chat.'; }}
  catch (e) {{ out.style.display = 'block'; out.value = t; out.select(); }}
}};
paint();
}}
</script></body></html>
"""
    Path(out).write_text(page, encoding="utf-8")
    return len(slides)


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("deck_root"); ap.add_argument("out")
    ap.add_argument("--title"); ap.add_argument("--test-label")
    ap.add_argument("--note", action="append", default=[])
    a = ap.parse_args()
    n = build(a.deck_root, a.out, a.title, a.test_label, a.note)
    print(json.dumps({"slides": n, "page": a.out}))


if __name__ == "__main__":
    main()
