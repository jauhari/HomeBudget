<script setup lang="ts">
import { defineAsyncComponent, onErrorCaptured } from 'vue'
import { book, need, now, ready, say, toast } from './lib/store'
import { addDays } from './lib/dates'
import Home from './screens/Home.vue'
import EntrySheet from './screens/EntrySheet.vue'
import { go, layers, panels, show, tab, TABS, type Panel, type Tab } from './ui/state'

const Budget = defineAsyncComponent(() => import('./screens/Budget.vue'))
const Planner = defineAsyncComponent(() => import('./screens/Planner.vue'))
const Report = defineAsyncComponent(() => import('./screens/Report.vue'))
const Welcome = defineAsyncComponent(() => import('./screens/Welcome.vue'))
const ImportSheet = defineAsyncComponent(() => import('./screens/ImportSheet.vue'))
const SettingsSheet = defineAsyncComponent(() => import('./screens/SettingsSheet.vue'))
const CategorySheet = defineAsyncComponent(() => import('./screens/CategorySheet.vue'))
const ItemSheet = defineAsyncComponent(() => import('./screens/ItemSheet.vue'))
const SmallSheets = defineAsyncComponent(() => import('./screens/SmallSheets.vue'))

const screens = { kalender: Home, anggaran: Budget, rencana: Planner, laporan: Report }
const tabs = Object.entries(TABS) as [Tab, string][]
const closed = (p: Panel) => { panels.value = panels.value.filter((x) => x !== p) }

if (new URLSearchParams(location.search).get('buka') === 'catat') {
  history.replaceState(null, '', location.pathname)
  show({ name: 'entry' })
}
const stale = () => { const s = need.value.settings; return !s.sample && (!s.lastBackup || s.lastBackup < addDays(now.value, -30)) }
onErrorCaptured((e) => { console.error(e); say('Ada yang gagal ditampilkan. Muat ulang aplikasi; data Anda tetap tersimpan.') })
</script>

<template>
  <template v-if="ready">
    <Welcome v-if="!book" />
    <template v-else>
      <nav aria-label="Menu utama">
        <button v-for="[k, name] in tabs.slice(0, 2)" :key="k" type="button" :aria-current="tab === k ? 'page' : undefined" @click="go(k)"><span>{{ name }}</span></button>
        <button type="button" class="add" @click="show({ name: 'entry' })">Catat</button>
        <button v-for="[k, name] in tabs.slice(2)" :key="k" type="button" :aria-current="tab === k ? 'page' : undefined" @click="go(k)"><span>{{ name }}</span></button>
      </nav>
      <main>
        <component :is="screens[tab]" />
        <p class="foot">
          <span v-if="need.settings.sample">Ini data contoh.</span>
          <span v-else-if="stale()">Belum dicadangkan bulan ini.</span>
          <button type="button" class="link" @click="show({ name: 'settings' })">Data dan pengaturan</button>
        </p>
      </main>
      <template v-for="(p, i) in panels" :key="i">
        <EntrySheet v-if="p.name === 'entry'" :entry="p.entry" :date="p.date" :preset="p.preset" @closed="closed(p)" />
        <ImportSheet v-else-if="p.name === 'import'" @closed="closed(p)" />
        <SettingsSheet v-else-if="p.name === 'settings'" @closed="closed(p)" />
        <CategorySheet v-else-if="p.name === 'category'" :category="p.category" @closed="closed(p)" />
        <ItemSheet v-else-if="p.name === 'item'" :of="p.of" @closed="closed(p)" />
        <SmallSheets v-else :of="p.name" @closed="closed(p)" />
      </template>
    </template>
  </template>
  <Teleport :to="layers[layers.length - 1] ?? 'body'"><Transition name="toast">
    <div v-if="toast" :key="toast.id" class="toast" role="status">
      <span>{{ toast.text }}</span>
      <button v-if="toast.action" type="button" @click="toast.action.run(); toast = null">{{ toast.action.label }}</button>
    </div>
  </Transition></Teleport>
</template>

<style scoped>
nav {
  position: fixed; z-index: 5; inset: auto 0 0; display: grid; grid-template-columns: 1fr 1fr 84px 1fr 1fr; align-items: center;
  height: var(--nav); padding: 0 6px env(safe-area-inset-bottom); background: var(--paper); border-top: 1px solid var(--line);
}
nav button { height: 56px; text-align: center; font-size: 14px; font-weight: 600; color: var(--ink-2); }
nav span { position: relative; display: inline-block; padding: 4px 0 6px; }
nav span::after { content: ''; position: absolute; left: -2px; right: -2px; bottom: 0; height: 3px; border-radius: 2px; background: var(--pen); transform: scaleX(0); transform-origin: left; transition: transform 200ms var(--ease); }
nav [aria-current] { color: var(--ink); }
nav [aria-current] span::after { transform: none; }
nav .add { height: 46px; border-radius: 8px; background: var(--pen-fill); color: var(--on-pen); font-size: 16px; font-weight: 700; margin: 0 4px; }
nav .add:active { transform: scale(0.96); }
.foot { padding: 0 var(--gutter); padding-bottom: calc(var(--nav) + 16px); display: flex; flex-wrap: wrap; align-items: center; gap: 0 10px; font-size: 14px; color: var(--ink-2); }
main { overflow-x: clip; }
.toast {
  position: fixed; z-index: 20; left: 12px; right: 12px; bottom: calc(max(var(--nav), 12px) + 12px); margin: 0 auto; max-width: 460px; min-height: 52px;
  display: flex; align-items: center; justify-content: space-between; gap: 16px; padding: 8px 8px 8px 18px; border-radius: 8px; background: var(--ink); color: var(--paper); font-size: 15px;
}
.toast button { min-height: 40px; padding: 0 12px; font-weight: 700; text-decoration: underline; text-underline-offset: 3px; }
.toast-enter-active, .toast-leave-active { transition: transform 220ms var(--ease), opacity 160ms; }
.toast-enter-from, .toast-leave-to { transform: translateY(12px); opacity: 0; }
@media (min-width: 960px) {
  nav { --ink: #fff; --ink-2: #b9d8c8; --pen: #fff; --pen-fill: #fff; --on-pen: #0b3f2e; background: var(--board);
    position: sticky; inset: 0 0 auto; height: 68px; grid-template-columns: repeat(2, auto) auto repeat(2, auto); justify-content: start; gap: 28px; padding: 0 max(24px, calc(50vw - 536px)); border: 0; }
  nav button { font-size: 16px; }
  nav .add { order: 9; padding: 0 28px; justify-self: end; margin: 0 0 0 12px; }
  .foot { max-width: 1120px; margin: 0 auto; padding: 0 24px 40px; }
}
</style>
