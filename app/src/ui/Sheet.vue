<script lang="ts">
// Tombol Kembali di Android menutup lembar teratas, bukan keluar dari aplikasi.
const open: (() => void)[] = []
window.addEventListener('popstate', () => open[open.length - 1]?.())
</script>

<script setup lang="ts">
import { onBeforeUnmount, onMounted, ref } from 'vue'
import { calm, layers } from './state'

defineProps<{ title: string; tall?: boolean }>()
const emit = defineEmits<{ closed: [] }>()
const box = ref<HTMLDialogElement>()
const EASE = 'cubic-bezier(0.2, 0.9, 0.25, 1)'
const wide = () => matchMedia('(min-width: 960px)').matches
const hidden = () => (wide() ? { transform: 'translateY(16px)', opacity: 0 } : { transform: 'translateY(100%)', opacity: 1 })
let leaving = false

async function leave(): Promise<void> {
  if (leaving) return
  leaving = true
  open.splice(open.indexOf(leave), 1)
  const el = box.value!
  layers.value = layers.value.filter((x) => x !== el)
  el.classList.add('leaving')
  if (!calm()) await el.animate([{}, hidden()], { duration: 200, easing: 'ease-in', fill: 'forwards' }).finished.catch(() => {})
  el.close()
  emit('closed')
}
/** Semua cara menutup lewat riwayat, jadi tombol Kembali dan tombol Tutup sama hasilnya. */
const close = () => { if (!leaving) history.back() }
defineExpose({ close })

onMounted(() => {
  history.pushState({ sheet: open.length + 1 }, '')
  open.push(leave)
  box.value!.showModal()
  layers.value = [...layers.value, box.value!]
  if (!calm()) box.value!.animate([hidden(), { transform: 'none', opacity: 1 }], { duration: 300, easing: EASE })
})
onBeforeUnmount(() => { const i = open.indexOf(leave); if (i >= 0) open.splice(i, 1) })

// Tarik gagang ke bawah untuk menutup.
let y0 = 0, t0 = 0, dragging = false
function down(e: PointerEvent): void {
  if (wide() || (e.target as HTMLElement).closest('button')) return
  dragging = true
  y0 = e.clientY
  t0 = e.timeStamp
  ;(e.currentTarget as HTMLElement).setPointerCapture(e.pointerId)
}
function move(e: PointerEvent): void {
  if (dragging) box.value!.style.transform = `translateY(${Math.max(0, e.clientY - y0)}px)`
}
function up(e: PointerEvent): void {
  if (!dragging) return
  dragging = false
  const dy = Math.max(0, e.clientY - y0), el = box.value!
  if (dy > 120 || (dy > 24 && dy / (e.timeStamp - t0) > 0.5)) close()
  else {
    if (!calm()) el.animate([{ transform: `translateY(${dy}px)` }, { transform: 'none' }], { duration: 220, easing: EASE })
    el.style.transform = ''
  }
}
</script>

<template>
  <dialog ref="box" class="sheet" :class="{ tall }" :aria-label="title" @cancel.prevent="close" @click.self="close">
    <header @pointerdown="down" @pointermove="move" @pointerup="up" @pointercancel="up">
      <h2>{{ title }}</h2>
      <button class="link" type="button" @click="close">Tutup</button>
    </header>
    <div class="body"><slot :close="close" /></div>
    <footer v-if="$slots.foot"><slot name="foot" :close="close" /></footer>
  </dialog>
</template>

<style scoped>
.sheet {
  width: 100%; max-width: none; max-height: calc(100dvh - 24px); margin: auto 0 0; padding: 0; border: 0;
  background: var(--paper); color: inherit; border-radius: 14px 14px 0 0; overflow: hidden; will-change: transform;
}
.sheet[open] { display: flex; flex-direction: column; }
.sheet.tall { height: calc(100dvh - 24px); }
.sheet::backdrop { background: rgb(9 18 24 / 0.5); transition: opacity 200ms; }
.sheet.leaving::backdrop { opacity: 0; }
header { display: flex; justify-content: space-between; align-items: center; padding: 14px var(--gutter) 6px; touch-action: none; position: relative; user-select: none; }
header::before { content: ''; position: absolute; top: 6px; left: 50%; width: 36px; height: 4px; margin-left: -18px; border-radius: 2px; background: var(--line); }
.body { padding: 8px var(--gutter) 20px; overflow-y: auto; overscroll-behavior: contain; flex: 1; }
footer { padding: 12px var(--gutter) calc(14px + env(safe-area-inset-bottom)); border-top: 1px solid var(--line); display: flex; gap: 10px; }
@media (min-width: 960px) {
  .sheet { width: 520px; margin: auto; border-radius: 12px; max-height: min(860px, 92dvh); }
  .sheet.tall { height: auto; }
  header::before { display: none; }
}
</style>
