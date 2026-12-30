'use strict'
;(() => {
  const $ = selector => document.querySelector(selector)
  const {base,route,version} = document.documentElement.dataset
  const modal = $('#search'), input = $('#search input'), list = $('#matches')
  let index, fulltext, generation = 0, timer
  const fetchText = async url => {
    const response = await fetch(url)
    if (!response.ok) throw Error(response.status)
    return response.text()
  }
  function feedback(message) {
    $('#feedback').textContent = message
    clearTimeout(timer)
    timer = setTimeout(() => { $('#feedback').textContent = '' }, 2200)
  }
  async function copy(markdown) {
    try {
      const text = markdown ? await fetchText(base + route + 'index.md') : location.href
      await navigator.clipboard.writeText(text)
      feedback(markdown ? 'Markdown copied' : 'Link copied')
    } catch {
      feedback(markdown ? 'Open Markdown to copy manually' : 'Copy the link from your address bar')
    }
  }
  if ($('#edition')) {
    $('#copy-md').onclick = () => copy(true)
    $('#copy-url').onclick = () => copy(false)
    const select = $('#edition')
    const project = '/proof-reducer/'
    // The static options cannot navigate until the version list has loaded.
    select.disabled = true
    fetchText(project + 'versions.json').then(JSON.parse).then(({editions,stable}) => {
      select.replaceChildren()
      editions.latest = 'latest/'
      const chosen = base.includes('/v/') || version==='dev' ? version : 'latest'
      for (const label of Object.keys(editions)) {
        select.add(new Option(label === 'latest' ? 'Latest · ' + stable : label,label,false,label === chosen))
      }
      select.onchange = () => {
        location.assign(project + editions[select.value] + route + location.hash)
      }
      select.disabled = false
    }).catch(() => {})
  }
  function render(rows, q) {
    list.replaceChildren()
    $('#result-count').textContent = !q ? 'Common tasks' : rows.length ? 'Top matches · ↑ ↓ to navigate' : 'No matches. Try a flag, command or output field.'
    for (const row of rows.slice(0,12)) {
      const a = document.createElement('a')
      a.href = row.url
      for (const [tag,value] of [['b',row.title],['small',row.group],['span',row.text]]) {
        const el = document.createElement(tag)
        el.textContent = value.length > 135 ? value.slice(0,132).replace(/\s+\S*$/,'') + '…' : value
        a.append(el)
      }
      list.append(a)
    }
  }
  function rank(row,q) {
    const name = row.title.toLowerCase(), text = row.text.toLowerCase()
    const title = name.replace(/^--/,'')
    const aliases = {'--resume':'--resume','permission denied':'not enough disk space','disk space':'not enough disk space','out of space':'not enough disk space','resume':'resume an interrupted run','report.json':'report.json','exit code':'exit codes','out must not exist':'output already exists','unsupported compiler':'unsupported lean toolchain','unused declarations':'find unused declarations','--out must not exist':'output already exists','missing compiled targets':'missing compiled targets','automation':'ci and automation','out of memory':'lean stopped for lack of memory','theorem not found':'cannot find my theorem'}
    if (aliases[q]===name) return 110
    if (name === q || title === q) return row.url.includes('#') ? 99 : 100
    if (name.startsWith(q) || title.startsWith(q)) return 80
    if (name.includes(q)) return 70
    if (text.includes(q)) return 50
    const words = (row.group + ' ' + name + ' ' + text).toLowerCase().replace(/[-_]/g,' ')
    return q.replace(/[-_]/g,' ').split(/\s+/).every(w=>words.includes(w)) ? 25 : 0
  }
  async function search() {
    const id = ++generation, q = input.value.toLowerCase().trim()
    list.replaceChildren()
    $('#result-count').textContent = 'Searching…'
    let rows
    try {
      index ||= fetchText(base+'search.json').then(JSON.parse)
      rows = await index
    } catch {
      index = null
      $('#result-count').textContent = 'Search index unavailable. Browse Documentation or Reference.'
      return
    }
    if (id !== generation) return
    if (!q) return render(rows.filter(r=>['Quickstart','trim','report','Verify a result','Troubleshooting','report.json'].includes(r.title) && !r.url.includes('#')),q)
    const ranked = rows.map(row=>[rank(row,q),row]).filter(x=>x[0]).sort((a,b)=>b[0]-a[0]).map(x=>x[1])
    render(ranked,q)
    if (ranked.length>=6 || q.length<3 || q.startsWith('--')) return
    try {
      fulltext ||= import(base+'pagefind/pagefind.js')
      const api = await fulltext
      const hits = await api.search(q)
      const more = await Promise.all(hits.results.slice(0,6).map(hit=>hit.data()))
      if (id !== generation || list.contains(document.activeElement)) return
      for (const hit of more) {
        const url = new URL(hit.url,location.origin)
        if (!url.pathname.startsWith(base) || ranked.some(r=>r.url===url.pathname)) continue
        ranked.push({url:url.pathname,title:hit.meta.title,group:'Full text',text:hit.excerpt.replace(/<[^>]+>/g,'')})
      }
      render(ranked,q)
    } catch { /* Exact, task and field searches also work without Pagefind. */ }
  }
  function open() {
    if (!modal.open) modal.showModal()
    input.value = ''
    input.focus()
    search()
  }
  $('#open-search').onclick = open
  // A link to a folded option opens its list first.
  function reveal() {
    const target = location.hash && document.getElementById(location.hash.slice(1))
    const folded = target && target.closest('details:not([open])')
    if (!folded) return
    folded.open = true
    target.scrollIntoView()
  }
  addEventListener('hashchange', reveal)
  reveal()
  modal.addEventListener('click',e=>{
    const box = modal.getBoundingClientRect()
    if (e.target.closest('a') || e.clientX < box.left || e.clientX > box.right || e.clientY < box.top || e.clientY > box.bottom) modal.close()
  })
  modal.addEventListener('close',()=>{ generation++ })
  input.oninput = search
  document.addEventListener('keydown',e=>{
    if ((e.key==='/' && !e.metaKey && !e.ctrlKey && !e.altKey && !e.target.closest('input,textarea,select,[contenteditable]')) ||
        ((e.metaKey || e.ctrlKey) && e.key.toLowerCase()==='k')) {
      e.preventDefault()
      open()
    } else if (modal.open) {
      if (e.key==='Escape') {
        // Chromium otherwise consumes the first Escape to clear a search input.
        e.preventDefault()
        modal.close()
      } else if (e.key==='Enter' && e.target===input) {
        e.preventDefault()
        list.firstElementChild?.click()
      } else if (['ArrowUp','ArrowDown'].includes(e.key)) {
        e.preventDefault()
        const items=[input,...list.children]
        items[(items.indexOf(e.target)+(e.key==='ArrowUp'?-1:1)+items.length)%items.length].focus()
      }
    }
  })
})()
