// turing-export: read-only helper snippets for Claude in Chrome's javascript_tool.
// Pass ONE numbered snippet at a time (the line(s) below its heading) as the tool's text.
// Note: do NOT return a whole page as Markdown via JavaScript – the browser extension's
// output filter blocks it ("Cookie/query string data"). Read page text with get_page_text.

// --- 1) Expand all collapsed sections (run BEFORE get_page_text) ---
// Code and lab panels are collapsed <details>, often outside <main>.
const d = document.querySelectorAll('details'); d.forEach(x => (x.open = true)); d.length

// --- 2) Part list of the current sprint from the sidebar ---
// Output: "<title> [Done] Part <m> | URL" and "<title> Project | URL"
[...document.querySelectorAll('a[href*="/hardskills/"]')].map(a=>a.innerText.replace(/\s+/g,' ').trim()+' | '+a.href).filter(s=>/Part \d|Project/.test(s)).join('\n')

// --- 3) External links of the page (query strings removed; YouTube -> youtu.be/<id>) ---
// Output is cut off at about 13 links: run with .slice(0,12), then again with .slice(12).
const cl=h=>{try{const u=new URL(h); if(/youtube\.com$/.test(u.hostname)&&u.searchParams.get('v')) return 'https://youtu.be/'+u.searchParams.get('v'); return u.origin+u.pathname}catch{return ''}}; [...new Map([...document.querySelectorAll('a[href^="http"]')].filter(a=>!/turingcollege\.com/.test(a.href)).map(a=>[cl(a.href), a.innerText.replace(/\s+/g,' ').trim().slice(0,30)])).entries()].map(([h,t])=>t+' | '+h).slice(0,12).join('\n')

// --- 4) Code blocks with correct indentation (get_page_text loses indentation) ---
// Replace python with typescript/ts if that is the chosen code variant. For many blocks
// add a filter like i>=8 and fetch in portions.
[...document.querySelectorAll('pre')].map((p,i)=>[i,p]).filter(([i,p])=>/python|bash|json/.test((p.querySelector('code')||{}).className||'')).map(([i,p])=>'### PRE '+i+'\n'+p.textContent).join('\n\n')

// --- 5) Sprint tabs of the sidebar (for the `sprint <n>` argument) ---
// Output: "Sprint <n> | URL" – each link opens an item of that sprint (often the one in progress).
[...new Map([...document.querySelectorAll('a[href*="/hardskills/"]')].map(a=>[a.innerText.replace(/\s+/g,' ').trim(),a.href]).filter(([t])=>/^Sprint \d+$/.test(t))).entries()].map(([t,h])=>t+' | '+h).join('\n')
