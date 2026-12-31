"""What the page of every card is put together from: used by afe/build.py and power/build.py."""
import re

HOT = """<script type="module">const h=self.claude?.hot,$=i=>document.getElementById(i),v=e=>/checkbox|radio/.test(e.type)?e.checked:e.value,was={},t={},L=new Promise(r=>addEventListener('DOMContentLoaded',r)).then(()=>document.querySelectorAll('input,textarea,select').forEach(e=>{if(/^[cr]|-o/.test(e.type)||!/[^a-z](file|select-m.*|pass(wd|words?|code|phrase|port)?|pwd|[a-z]*(secret|token)|(api|private)[\\W_]*keys?|cc(n.*)?|(credit|debit)?card(n.*)?|cv[vc]|security[\\W_]*(code|num.*)|ssn|iban|pin(code)?|t?otp|(account|routing)[\\W_]*n(um(ber)?|o)|one-time)[^a-z]/i.test(['',e.type,e.id,e.name,e.autocomplete,e.ariaLabel,e.placeholder,e.labels?.[0]?.textContent,''].join().replace(/[A-Z]+/g,c=>' '+c)))was[e.id]=v(e)}));let n=0;for(const x of['keydown','pointerdown'])addEventListener(x,e=>e.isTrusted&&(n=0),true);addEventListener('input',e=>{t[e.target.id]=1;h?.snapshot(()=>({_:Object.keys(t).filter(i=>i in was&&$(i)).map(i=>[i,was[i],v($(i))]),n:n+1}))},true);h?.ready(async d=>{await L;if((n=d.n|0)<9)d._?.forEach(([i,a,b])=>{const e=$(i),c=e&&v(e);if(e&&was[i]===a&&c!==b)if(b===!!b)e.click();else if(e.value=b,e.value!==b)e.value=c;else for(const x of['input','change'])e.dispatchEvent(new Event(x,{bubbles:true}))})})</script>"""


def nb(s):
    """Non-breaking space between a number and its unit, in text only."""
    unit = r"(мВт|мкФ|мкГн|нФ|пФ|фА|пА|нА|мкА|мА|А|мВ|В|кОм|МОм|ГОм|мОм|Ом|МГц|кГц|нс|мкс|мс|с|мм|Вт|млн|тысяч|Гбит/с|Мбит/с|Мбит|кбит|бит|дБ|%|°C|пКл|ppm/°C)"
    s = re.sub(rf"(?<=\d) (?={unit}(?![А-Яа-яA-Za-z]))", "\u00a0", s)
    s = re.sub(r"(?<=\d) × (?=[\d])", "\u00a0×\u00a0", s).replace(" шт.", "\u00a0шт.")
    return re.sub(r"(?<=\d)–(?=\d)", "–\u2060", s)


def heads(page):
    """Heading on the left, the text that follows it on the right: wraps a top-level h2/h3 and its paragraphs and lists."""
    return re.sub(r"^(<h([23])>.*?</h\2>)\n((?:<(p|ul|ol)>[^\n]*</\4>\n)+)", lambda m: f'<div class="hd">{m[1]}<div>{m[3]}</div></div>\n', page, flags=re.M)


def walk(wid, w):
    """a walk in the article: its steps as a list; the pictures are in the tab «Проходы» (app.js)"""
    o, g = [], None
    for i, s in enumerate(w["steps"]):
        if s["g"] != g:
            g = s["g"]; o.append(f"<h4>{g}</h4>" if g else "")
        what, then = s["x"][0]
        o.append(f'<details><summary>{i + 1}. {s["t"]}</summary><p>{what}</p><p>{then}</p><button type="button" data-walk="{wid}" data-i="{i}">Показать на схеме и плате</button></details>')
    return f'<div class="walk" id="w-{wid}"><header><h3>{w["title"]}</h3><button type="button" class="go" data-walk="{wid}" data-i="0">Открыть проход</button></header><div class="wg2">' + "\n".join(o) + "</div></div>"
