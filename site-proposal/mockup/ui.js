const root=document.documentElement
let theme=matchMedia('(prefers-color-scheme: dark)').matches?'dark':'light'
try{theme=localStorage.getItem('theme')||theme}catch{}
root.dataset.theme=theme
document.addEventListener('DOMContentLoaded',()=>{
 const switcher=document.querySelector('#theme')
 switcher.onclick=()=>{
   root.dataset.theme=root.dataset.theme==='dark'?'light':'dark'
   try{localStorage.setItem('theme',root.dataset.theme)}catch{}
 }
 document.querySelectorAll('.tab').forEach(button=>button.onclick=()=>{
   document.querySelectorAll('.tab').forEach(tab=>{
     tab.setAttribute('aria-pressed',tab===button)
     document.getElementById(tab.getAttribute('aria-controls')).hidden=tab!==button
   })
 })
 document.querySelectorAll('.copy').forEach(button=>button.onclick=async()=>{
   const code=button.closest('.block').querySelector('pre:not([hidden])')
   try{await navigator.clipboard.writeText(code.textContent);button.textContent='Copied'}
   catch{window.getSelection().selectAllChildren(code);button.textContent='Selected'}
   setTimeout(()=>button.textContent='Copy',2000)
 })
})
