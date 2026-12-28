const root = document.documentElement
const system = matchMedia('(prefers-color-scheme: dark)')
let saved
try { saved = localStorage.getItem('proof-reducer-theme') } catch {}
function applyTheme() {
  root.dataset.theme = saved || (system.matches ? 'dark' : 'light')
}
applyTheme()
system.addEventListener('change', applyTheme)
document.addEventListener('DOMContentLoaded', () => {
  const switcher = document.querySelector('#theme')
  switcher.onclick = () => {
    saved = root.dataset.theme === 'dark' ? 'light' : 'dark'
    applyTheme()
    try { localStorage.setItem('proof-reducer-theme', saved) } catch {}
  }
  const menus = document.querySelectorAll('header details')
  document.addEventListener('keydown', event => {
    if (event.key !== 'Escape') return
    for (const menu of menus) {
      if (!menu.open) continue
      menu.open = false
      menu.querySelector('summary').focus()
    }
  })
  function closeOutside(event) {
    for (const menu of menus) {
      if (!menu.contains(event.target)) menu.open = false
    }
  }
  document.addEventListener('click', closeOutside)
  document.addEventListener('focusin', closeOutside)
  document.querySelectorAll('.block').forEach(block => {
    const tabs = block.querySelectorAll('.tab')
    const copy = block.querySelector('.copy')
    const section = (block.closest('.recipe, section') || document).querySelector('h1, h2, h3').textContent
    const status = document.createElement('span')
    status.className = 'sr-only'
    status.setAttribute('role', 'status')
    copy.after(status)
    let timer
    let attempt = 0
    function reset() {
      ++attempt
      clearTimeout(timer)
      copy.textContent = 'Copy'
      status.textContent = ''
      const active = block.querySelector('[aria-pressed=true]')
      const kind = active ? active.textContent : block.querySelector('.bar').firstChild.textContent.trim()
      copy.setAttribute('aria-label', 'Copy ' + kind + ' for ' + section)
    }
    function select(button) {
      tabs.forEach(tab => {
        tab.setAttribute('aria-pressed', tab === button)
        document.getElementById(tab.getAttribute('aria-controls')).hidden = tab !== button
      })
      reset()
    }
    tabs.forEach(tab => { tab.onclick = () => select(tab) })
    select(tabs[0])
    copy.onclick = async () => {
      const code = block.querySelector('pre:not([hidden])')
      const id = ++attempt
      clearTimeout(timer)
      try {
        await navigator.clipboard.writeText(code.textContent)
        if (id !== attempt) return
        copy.textContent = 'Copied'
        status.textContent = 'Copied to clipboard'
      } catch {
        if (id !== attempt) return
        window.getSelection().selectAllChildren(code)
        copy.textContent = 'Selected'
        status.textContent = 'Clipboard unavailable. Text selected for manual copying.'
      }
      timer = setTimeout(reset, 2000)
    }
  })
  root.classList.add('js')
})

// Keep the outline in sync without changing the URL or moving keyboard focus.
document.addEventListener('DOMContentLoaded', () => {
  const items = [...document.querySelectorAll('.outline a')]
  if (!items.length) return
  const sections = items.map(item => document.getElementById(item.hash.slice(1)))
  let active, queued
  function update() {
    queued = false
    const atEnd = window.scrollY + window.innerHeight >= root.scrollHeight - 2
    const threshold = Math.min(160, window.innerHeight * .25)
    let index = sections.length - 1
    while (!atEnd && index >= 0 && sections[index].getBoundingClientRect().top > threshold) index--
    const next = items[index]
    if (active === next) return
    active?.removeAttribute('aria-current')
    next?.setAttribute('aria-current', 'location')
    active = next
  }
  function schedule() {
    if (!queued) requestAnimationFrame(update)
    queued = true
  }
  window.addEventListener('scroll', schedule, { passive: true })
  window.addEventListener('resize', schedule)
  window.addEventListener('pageshow', schedule)
  document.addEventListener('toggle', schedule, true)
  document.fonts.ready.then(schedule)
  update()
})
