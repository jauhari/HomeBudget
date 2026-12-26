<script setup lang="ts">
import { computed, ref } from 'vue'
import { negotiationScript } from '../lib/calc'
import { rupiah } from '../lib/money'
import { balance, leaks, need, now, saveBook, saveSettings, say } from '../lib/store'
import MoneyInput from '../ui/MoneyInput.vue'
import Sheet from '../ui/Sheet.vue'

const props = defineProps<{ of: 'script' | 'balance' | 'rules' }>()
defineEmits<{ closed: [] }>()
const sheet = ref<InstanceType<typeof Sheet>>()
const title = { script: 'Naskah menawar', balance: 'Saldo rekening sekarang', rules: 'Kamus kata kunci' }[props.of]
const amount = ref(Math.max(0, Math.round(balance.value ?? 0)))
function saveBalance(): void {
  saveSettings({ balance: { amount: amount.value, date: now.value, at: new Date().toISOString() } })
  say('Saldo disamakan.')
  sheet.value!.close()
}
const find = ref('')
const rules = computed(() => need.value.rules.map((r, i) => ({ r, i })).filter(({ r }) => `${r.keyword} ${r.merchant} ${r.category}`.toLowerCase().includes(find.value.toLowerCase())))
function removeRule(i: number): void {
  const before = need.value.rules
  saveBook({ rules: before.filter((_, j) => j !== i) })
  say(`${before[i]!.keyword} dihapus dari kamus.`, () => saveBook({ rules: before }))
}
</script>

<template>
  <Sheet ref="sheet" :title="title" :tall="of === 'rules'" @closed="$emit('closed')">
    <template v-if="of === 'script'">
      <p class="soft small">Target 15% lebih murah adalah angka pembuka, bukan janji.</p>
      <section v-for="n in leaks.nego" :key="n.merchant">
        <h3>{{ n.merchant }}, sekarang {{ rupiah(n.amount) }}</h3>
        <dl><div v-for="s in negotiationScript(n)" :key="s.step"><dt class="small soft">{{ s.step }}</dt><dd>{{ s.say }}</dd></div></dl>
      </section>
    </template>
    <form v-else-if="of === 'balance'" class="form" @submit.prevent="saveBalance">
      <label class="field"><span>Saldo di aplikasi bank</span><MoneyInput v-model="amount" /></label>
      <p class="soft small">Catatan setelah ini mengubah saldo otomatis. Samakan lagi kapan saja kalau berbeda.</p>
    </form>
    <template v-else>
      <p class="soft small">Kalau keterangan mengandung kata kunci, toko dan kategorinya terisi sendiri. Kata kunci terpanjang menang. Kata baru bertambah saat Anda membetulkan kategori.</p>
      <input v-model="find" class="input" type="search" placeholder="Cari kata kunci" aria-label="Cari kata kunci" />
      <ul class="rows">
        <li v-for="{ r, i } in rules" :key="r.keyword + i" class="rule"><span><b>{{ r.keyword }}</b><br /><span class="soft small">{{ r.merchant }}, {{ r.category }}</span></span><button type="button" class="link" :aria-label="`Hapus ${r.keyword}`" @click="removeRule(i)">Hapus</button></li>
      </ul>
    </template>
    <template v-if="of === 'balance'" #foot><button type="button" class="btn wide" @click="saveBalance">Simpan saldo</button></template>
  </Sheet>
</template>

<style scoped>
section { margin-top: 18px; }
dl div { padding: 8px 0; border-top: 1px solid var(--line); }
h3 { margin-bottom: 8px; }
.input { margin: 12px 0 4px; }
.rule { display: flex; justify-content: space-between; align-items: center; padding: 8px 0; content-visibility: auto; contain-intrinsic-size: auto 62px; }
</style>
