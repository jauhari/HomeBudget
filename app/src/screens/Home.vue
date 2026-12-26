<script setup lang="ts">
import { computed, ref, watch } from 'vue'
import { addDays, addMonths, dayOf, dayShort, dayTitle, monthName, monthOf } from '../lib/dates'
import { rupiah } from '../lib/money'
import { allowance, balance, billPaid, cash, byDay, mode, month, need, now, payBill, thisMonth, unpayBill } from '../lib/store'
import type { Bill } from '../lib/types'
import Leaf from '../ui/Leaf.vue'
import MonthNav from '../ui/MonthNav.vue'
import { go, selected, show, useTween } from '../ui/state'

const today = useTween(() => allowance.value.today)

// Arah lembar dibalik: maju = lembar lama diangkat, mundur = lembar lama turun kembali.
const back = ref(false)
watch(month, (m, old) => {
  back.value = m < old
  selected.value = m === thisMonth.value ? now.value : dayOf(m, 1)
}, { flush: 'sync' })

let x0 = 0, y0 = 0
function start(e: TouchEvent): void { x0 = e.touches[0]!.clientX; y0 = e.touches[0]!.clientY }
function end(e: TouchEvent): void {
  const dx = e.changedTouches[0]!.clientX - x0, dy = e.changedTouches[0]!.clientY - y0
  if (Math.abs(dx) > 56 && Math.abs(dx) > 2 * Math.abs(dy)) month.value = addMonths(month.value, dx < 0 ? 1 : -1)
}

const entries = computed(() => byDay.value.get(selected.value) ?? [])
const dueOn = (day: string) => need.value.bills.filter((b) => dayOf(monthOf(day), b.day) === day)
const bills = computed(() => dueOn(selected.value))
const soon = computed(() => {
  if (selected.value !== now.value) return []
  const list: { bill: Bill; day: string }[] = []
  for (const b of need.value.bills) {
    const due = dayOf(thisMonth.value, b.day)
    if (due < now.value && !billPaid(b, thisMonth.value)) list.push({ bill: b, day: due })
  }
  for (let i = 1; i <= 7; i++) for (const b of dueOn(addDays(now.value, i))) if (!billPaid(b, monthOf(addDays(now.value, i)))) list.push({ bill: b, day: addDays(now.value, i) })
  return list
})
</script>

<template>
  <div class="page">
    <section class="board answer">
      <template v-if="allowance.limit > 0">
        <h1 v-if="cash?.short">Tagihan {{ dayShort(cash.shortDay) }} belum tertutup, kurang <b class="big">{{ rupiah(cash.short) }}</b></h1>
        <h1 v-else-if="allowance.left < 0">Jatah {{ monthName(thisMonth) }} sudah habis, lewat <b class="big">{{ rupiah(-allowance.left) }}</b></h1>
        <h1 v-else-if="!allowance.today">Jatah belanja hari ini habis <b class="big">{{ rupiah(0) }}</b></h1>
        <h1 v-else-if="today >= 0">Hari ini masih aman belanja <b class="big">{{ rupiah(today) }}</b></h1>
        <h1 v-else>Belanja hari ini lewat dari jatahnya <b class="big">{{ rupiah(-today) }}</b></h1>
        <p v-if="cash" class="soft">
          <template v-if="cash.short">Pemasukan bulan sepi sudah ikut dihitung. Tahan belanja dulu, atau tunda tagihan yang bisa ditunda.</template>
          <template v-else>Uang yang ada {{ rupiah(balance ?? 0) }}. {{ mode === 'campuran' ? 'Kalau hanya ada gaji' : 'Kalau tidak ada yang masuk' }}, {{ !cash.lastDay ? 'tetap cukup lebih dari 3 bulan' : cash.lastDay < now ? 'hari ini sudah kurang' : `cukup sampai ${dayShort(cash.lastDay)}` }}.</template>
        </p>
        <button v-else-if="mode !== 'tetap'" type="button" class="btn" @click="show({ name: 'balance' })">Isi uang yang ada sekarang</button>
        <p v-else class="soft">
          <template v-if="allowance.left >= 0">Sisa jatah {{ monthName(thisMonth) }} {{ rupiah(allowance.left) }} untuk {{ allowance.daysLeft }} hari.</template>
          <template v-else>Tunda belanja yang bisa menunggu sampai {{ monthName(addMonths(thisMonth, 1)) }}.</template>
        </p>
      </template>
      <template v-else>
        <h1><b class="big ask">Isi batas belanja dulu, nanti jatah harian muncul di sini</b></h1>
        <button type="button" class="btn" @click="go('anggaran')">Isi batas belanja</button>
      </template>
    </section>

    <div class="split">
      <section class="calendar" aria-label="Kalender" @touchstart.passive="start" @touchend.passive="end">
        <MonthNav class="title" />
        <div class="stack" :class="{ back }">
          <Transition name="flip"><Leaf :key="month" :month="month" /></Transition>
        </div>
      </section>

      <section class="paper day">
        <div class="head">
          <h2>{{ dayTitle(selected) }}</h2>
        </div>
        <ul class="rows">
          <li v-for="b in bills" :key="b.id" class="bill">
            <button type="button" class="row" @click="show({ name: 'item', of: { kind: 'bills', item: b } })">
              <span class="name">{{ b.name }}</span><span class="num">{{ rupiah(billPaid(b, monthOf(selected))?.amount ?? b.amount) }}</span>
              <span class="soft">{{ billPaid(b, monthOf(selected)) ? 'Lunas' : b.autopay ? 'Tagihan, dibayar otomatis' : 'Tagihan' }}</span>
            </button>
            <button v-if="billPaid(b, monthOf(selected))" type="button" class="link" @click="unpayBill(b, billPaid(b, monthOf(selected))!)">Batalkan</button>
            <button v-else type="button" class="btn plain" @click="payBill(b, monthOf(selected))">Lunas</button>
          </li>
          <li v-for="e in entries.filter((x) => !x.billId || !bills.some((b) => b.id === x.billId))" :key="e.id">
            <button type="button" class="row" @click="show({ name: 'entry', entry: e })">
              <span class="name clip">{{ e.counterparty || e.category || 'Tanpa keterangan' }}</span>
              <b class="num">{{ e.type === 'income' ? '+' : '' }}{{ rupiah(e.amount) }}</b>
              <span class="soft clip" :class="{ over: !e.category }">{{ e.category || 'Belum dikategorikan' }}</span>
            </button>
          </li>
          <li v-if="!bills.length && !entries.length" class="soft empty">{{ selected > now ? 'Belum ada tagihan di tanggal ini.' : 'Tidak ada catatan di tanggal ini.' }}</li>
        </ul>
        <button v-if="selected <= now" type="button" class="link" @click="show({ name: 'entry', date: selected })">{{ selected === now ? 'Catat belanja' : 'Catat untuk tanggal ini' }}</button>

        <template v-if="soon.length">
          <h3>Tagihan sampai {{ dayShort(addDays(now, 7)) }}</h3>
          <ul class="rows">
            <li v-for="s in soon" :key="s.bill.id + s.day" class="bill">
              <button type="button" class="row" @click="show({ name: 'item', of: { kind: 'bills', item: s.bill } })">
                <span class="name">{{ s.bill.name }}</span><span class="num">{{ rupiah(s.bill.amount) }}</span>
                <span :class="s.day < now ? 'over small' : 'soft'">{{ s.day < now ? `Terlambat, jatuh tempo ${dayShort(s.day)}` : dayShort(s.day) }}</span>
              </button>
              <button type="button" class="btn plain" @click="payBill(s.bill, monthOf(s.day))">Lunas</button>
            </li>
          </ul>
        </template>
      </section>
    </div>
  </div>
</template>

<style scoped>
.answer { display: grid; gap: 6px; justify-items: start; }
.answer h1 { font-size: 18px; font-weight: 500; line-height: 1.35; }
.answer b { display: block; font-size: clamp(52px, 17vw, 76px); line-height: 1; margin-top: 2px; }
.answer .ask { font-size: 34px; }
.answer .btn { margin-top: 8px; }
.calendar { background: var(--paper); overflow: clip; }
.title { padding: 14px 8px 10px 20px; }
.stack { display: grid; perspective: 2200px; }
.stack > * { grid-area: 1 / 1; align-self: start; backface-visibility: hidden; transform-origin: 50% 0; }
.flip-enter-active, .flip-leave-active { transition: transform 380ms cubic-bezier(0.45, 0.05, 0.3, 1), opacity 120ms linear 260ms; }
.flip-leave-active { z-index: 1; }
.flip-leave-to { transform: rotateX(88deg); opacity: 0; }
.back .flip-leave-active { z-index: 0; transition: opacity 1ms linear 380ms; }
.back .flip-leave-to { transform: none; }
.back .flip-enter-active { z-index: 1; transition: transform 380ms cubic-bezier(0.45, 0.05, 0.3, 1); }
.back .flip-enter-from { transform: rotateX(88deg); }
.day { min-height: 200px; }
.day h3 { margin-top: 18px; padding-top: 14px; border-top: 1px solid var(--ink); }
.empty { padding: 12px 0; }
.bill { display: grid; grid-template-columns: minmax(0, 1fr) auto; gap: 14px; align-items: center; }
.bill .btn { min-height: 40px; padding: 0 14px; }
.bill .link { padding: 0 4px; }
@media (min-width: 960px) {
  .title { padding: 22px 22px 14px 28px; }
  .title :deep(h1) { font-size: 46px; }
}
</style>
