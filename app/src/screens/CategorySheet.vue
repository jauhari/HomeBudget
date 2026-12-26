<script setup lang="ts">
import { computed, reactive, ref } from 'vue'
import { monthTitle } from '../lib/dates'
import { net } from '../lib/calc'
import { rupiah } from '../lib/money'
import { base, entries, ledger, need, renameCategory, saveBook, say, suggestions } from '../lib/store'
import { KINDS, type Category, type Kind } from '../lib/types'
import Choice from '../ui/Choice.vue'
import MoneyInput from '../ui/MoneyInput.vue'
import Sheet from '../ui/Sheet.vue'

const props = defineProps<{ category?: Category }>()
defineEmits<{ closed: [] }>()
const sheet = ref<InstanceType<typeof Sheet>>()
const old = props.category
const f = reactive({ name: old?.name ?? '', kind: old?.kind ?? ('Keinginan' as Kind), limit: old?.limit ?? 0 })
const error = ref('')
const history = computed(() => (old ? base.value.map((m) => ({ m, v: net(ledger.value, m, old.name) })) : []))
const hint = computed(() => (old && old.kind === f.kind ? (suggestions.value.get(old.name) ?? 0) : 0))
const used = computed(() => !!old && entries.value.some((e) => e.category === old.name))

function save(): void {
  const name = f.name.trim()
  if (!name) { error.value = 'Beri nama kategorinya.'; return }
  if (need.value.categories.some((c) => c.name.toLowerCase() === name.toLowerCase() && c.name !== old?.name)) { error.value = `${name} sudah ada. Pakai nama lain.`; return }
  if (old && name !== old.name) renameCategory(old.name, name)
  const next = { name, kind: f.kind, limit: f.limit }
  saveBook({ categories: old ? need.value.categories.map((c) => (c.name === name ? next : c)) : [...need.value.categories, next] })
  say(old ? 'Kategori tersimpan.' : `${name} ditambahkan.`)
  sheet.value!.close()
}
function remove(): void {
  const before = need.value.categories
  saveBook({ categories: before.filter((c) => c.name !== old!.name) })
  say(`${old!.name} dihapus.`, () => saveBook({ categories: before }))
  sheet.value!.close()
}
</script>

<template>
  <Sheet ref="sheet" :title="old ? old.name : 'Kategori baru'" @closed="$emit('closed')">
    <form class="form" @submit.prevent="save">
      <label class="field"><span>{{ f.kind === 'Pemasukan' ? 'Pemasukan per bulan' : 'Batas per bulan' }}</span><MoneyInput v-model="f.limit" /></label>
      <button v-if="hint && hint !== f.limit" type="button" class="link" @click="f.limit = hint">Pakai saran {{ rupiah(hint) }}</button>
      <ul v-if="history.length" class="rows small">
        <li v-for="h in history" :key="h.m" class="row"><span>{{ monthTitle(h.m) }}</span><b class="num">{{ rupiah(h.v) }}</b></li>
      </ul>
      <label class="field"><span>Nama</span><input v-model="f.name" class="input" maxlength="40" autocomplete="off" /></label>
      <div class="field"><span>Sifat</span><Choice v-model="f.kind" label="Sifat" :options="KINDS.filter((k) => k === f.kind || !['Utang', 'Tabungan'].includes(k)).map((k) => ({ value: k, text: k === 'Abaikan' ? 'Tidak dihitung' : k === 'Tak Terduga' ? 'Tak terduga' : k }))" /></div>
      <p v-if="error" class="over" role="alert">{{ error }}</p>
      <button type="submit" hidden />
    </form>
    <template #foot>
      <button v-if="old && !used" type="button" class="btn danger" @click="remove">Hapus</button>
      <button type="button" class="btn wide" @click="save">Simpan</button>
    </template>
  </Sheet>
</template>

<style scoped>
.link { margin: -12px 0; justify-self: start; }
.row { padding: 8px 0; }
</style>
