<script setup lang="ts">
import { computed, ref } from 'vue'
import { negotiationScript } from '../lib/calc'
import { rupiah } from '../lib/money'
import { balance, incomeHistory, leaks, lean, mode, need, now, saveBook, saveSettings, say, setLean } from '../lib/store'
import MoneyInput from '../ui/MoneyInput.vue'
import Sheet from '../ui/Sheet.vue'

const props = defineProps<{ of: 'script' | 'balance' | 'lean' | 'rules' }>()
defineEmits<{ closed: [] }>()
const sheet = ref<InstanceType<typeof Sheet>>()
const title = { script: 'Naskah menawar', balance: mode.value === 'tetap' ? 'Saldo rekening sekarang' : 'Uang yang ada sekarang', lean: 'Patokan bulan sepi', rules: 'Kamus kata kunci' }[props.of]
const amount = ref(Math.max(0, Math.round(balance.value ?? 0)))
function saveBalance(): void {
  saveSettings({ balance: { amount: amount.value, date: now.value, at: new Date().toISOString() } })
  say('Saldo disamakan.')
  sheet.value!.close()
}
const low = ref(lean.value)
const lowest = computed(() => Math.floor(Math.min(...incomeHistory.value.map((x) => x.amount)) / 10_000) * 10_000)
const error = ref('')
function saveLean(): void {
  if (!low.value) { error.value = 'Isi perkiraan terendahnya. Bisa diubah kapan saja.'; return }
  const before = lean.value
  setLean(low.value)
  if (balance.value === null) saveSettings({ balance: { amount: amount.value, date: now.value, at: new Date().toISOString() } })
  say('Patokan bulan sepi disimpan.', () => setLean(before))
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
      <label class="field"><span>{{ mode === 'tetap' ? 'Saldo di aplikasi bank' : 'Jumlah di rekening, dompet, dan e-wallet' }}</span><MoneyInput v-model="amount" /></label>
      <p class="soft small">{{ mode === 'tetap' ? '' : 'Modal dan uang belanja usaha jangan ikut dihitung. ' }}Catatan setelah ini mengubah angkanya otomatis. Samakan lagi kapan saja kalau berbeda.</p>
    </form>
    <form v-else-if="of === 'lean'" class="form" @submit.prevent="saveLean">
      <label class="field"><span>{{ mode === 'campuran' ? 'Di luar gaji, bulan paling sepi dapat berapa?' : 'Bulan paling sepi, dapat berapa?' }}</span><MoneyInput v-model="low" /></label>
      <p class="soft small">Yang dihitung uang untuk rumah, sudah dikurangi modal dan belanja usaha. Kalau pernah kosong sebulan penuh, isi rata-rata dari 3 bulan tersulit.</p>
      <p v-if="incomeHistory.length > 1 && lowest > 0" class="small">Dari {{ incomeHistory.length }} bulan yang tercatat, terendah {{ rupiah(lowest) }}. <button type="button" class="link" @click="low = lowest">Pakai angka ini</button></p>
      <label v-if="balance === null" class="field"><span>Uang yang ada sekarang</span><MoneyInput v-model="amount" /></label>
      <p v-if="error" class="over small" role="alert">{{ error }}</p>
    </form>
    <template v-else>
      <p class="soft small">Kalau keterangan mengandung kata kunci, toko dan kategorinya terisi sendiri. Kata kunci terpanjang menang. Kata baru bertambah saat Anda membetulkan kategori.</p>
      <input v-model="find" class="input" type="search" placeholder="Cari kata kunci" aria-label="Cari kata kunci" />
      <ul class="rows">
        <li v-for="{ r, i } in rules" :key="r.keyword + i" class="rule"><span><b>{{ r.keyword }}</b><br /><span class="soft small">{{ r.merchant }}, {{ r.category }}</span></span><button type="button" class="link" :aria-label="`Hapus ${r.keyword}`" @click="removeRule(i)">Hapus</button></li>
      </ul>
    </template>
    <template v-if="of === 'balance' || of === 'lean'" #foot><button type="button" class="btn wide" @click="of === 'lean' ? saveLean() : saveBalance()">Simpan</button></template>
  </Sheet>
</template>

<style scoped>
section { margin-top: 18px; }
dl div { padding: 8px 0; border-top: 1px solid var(--line); }
h3 { margin-bottom: 8px; }
.input { margin: 12px 0 4px; }
.rule { display: flex; justify-content: space-between; align-items: center; padding: 8px 0; content-visibility: auto; contain-intrinsic-size: auto 62px; }
</style>
