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
  const menu = document.querySelector('header details')
  document.addEventListener('keydown', event => {
    if (event.key === 'Escape' && menu.open) {
      menu.open = false
      menu.querySelector('summary').focus()
    }
  })
  document.addEventListener('click', event => {
    if (!menu.contains(event.target)) menu.open = false
  })
  document.querySelectorAll('.block').forEach(block => {
    const tabs = block.querySelectorAll('.tab')
    function select(button) {
      tabs.forEach(tab => {
        tab.setAttribute('aria-pressed', tab === button)
        document.getElementById(tab.getAttribute('aria-controls')).hidden = tab !== button
      })
    }
    tabs.forEach(tab => { tab.onclick = () => select(tab) })
    if (tabs.length) select(tabs[0])
    const copy = block.querySelector('.copy')
    let timer
    copy.onclick = async () => {
      const code = block.querySelector('pre:not([hidden])')
      try {
        await navigator.clipboard.writeText(code.textContent)
        copy.textContent = 'Copied'
      } catch {
        window.getSelection().selectAllChildren(code)
        copy.textContent = 'Selected'
      }
      clearTimeout(timer)
      timer = setTimeout(() => { copy.textContent = 'Copy' }, 2000)
    }
  })
  root.classList.add('js')
})
