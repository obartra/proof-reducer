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
    const section = block.closest('section').querySelector('h2').textContent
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
