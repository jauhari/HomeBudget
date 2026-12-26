import { createApp } from 'vue'
import App from './App.vue'
import { say, start } from './lib/store'
import { watchInstall } from './ui/install'
import './style.css'

watchInstall()
void start()
createApp(App).mount('#app')

if (import.meta.env.PROD && 'serviceWorker' in navigator) {
  const had = !!navigator.serviceWorker.controller
  navigator.serviceWorker.addEventListener('controllerchange', () => { if (had) location.reload() })
  window.addEventListener('load', async () => {
    const reg = await navigator.serviceWorker.register('./sw.js').catch(() => null)
    const offer = (sw: ServiceWorker | null) => { if (sw && had) say('Versi baru sudah siap.', () => sw.postMessage('skip'), 'Muat ulang') }
    offer(reg?.waiting ?? null)
    reg?.addEventListener('updatefound', () => {
      const sw = reg.installing
      sw?.addEventListener('statechange', () => { if (sw.state === 'installed') offer(sw) })
    })
  })
}
