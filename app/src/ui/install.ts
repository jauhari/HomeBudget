import { shallowRef } from 'vue'

interface InstallEvent extends Event { prompt(): Promise<void> }
export const installEvent = shallowRef<InstallEvent | null>(null)
export const installed = matchMedia('(display-mode: standalone)').matches

export function watchInstall(): void {
  window.addEventListener('beforeinstallprompt', (e) => {
    e.preventDefault()
    installEvent.value = e as InstallEvent
  })
  window.addEventListener('appinstalled', () => (installEvent.value = null))
}
export async function install(): Promise<void> {
  await installEvent.value?.prompt()
  installEvent.value = null
}
