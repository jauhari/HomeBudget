<script setup lang="ts">
import { digits } from '../lib/money'
const model = defineModel<number>({ required: true })
defineProps<{ placeholder?: string }>()
function input(e: Event): void {
  const el = e.target as HTMLInputElement
  model.value = Number(el.value.replace(/\D/g, '').slice(0, 12))
  el.value = model.value ? digits(model.value) : ''
}
</script>

<template>
  <div class="money">
    <span aria-hidden="true">Rp</span>
    <input class="input" inputmode="numeric" autocomplete="off" :value="model ? digits(model) : ''" :placeholder="placeholder ?? '0'" @input="input" />
  </div>
</template>

<style scoped>
.money { position: relative; }
.money span { position: absolute; left: 14px; top: 12px; color: var(--ink-2); }
.money .input { padding-left: 42px; font-weight: 600; }
</style>
