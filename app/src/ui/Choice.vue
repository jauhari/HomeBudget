<script setup lang="ts" generic="T extends string | boolean | null">
const model = defineModel<T>({ required: true })
const props = defineProps<{ label: string; options: { value: T; text: string }[] }>()
const emit = defineEmits<{ pick: [T] }>()
function pick(v: T): void { model.value = v; emit('pick', v) }
function arrow(e: KeyboardEvent, step: number): void {
  const n = props.options.length, i = props.options.findIndex((o) => o.value === model.value)
  const next = (Math.max(0, i) + step + n) % n
  pick(props.options[next]!.value)
  ;((e.currentTarget as HTMLElement).children[next] as HTMLElement).focus()
}
</script>

<template>
  <div class="chips" role="radiogroup" :aria-label="label" @keydown.right.prevent="arrow($event, 1)" @keydown.left.prevent="arrow($event, -1)">
    <button
      v-for="(o, i) in options" :key="String(o.value)" type="button" role="radio" class="chip" :aria-checked="o.value === model"
      :tabindex="o.value === model || (i === 0 && !options.some((x) => x.value === model)) ? 0 : -1" @click="pick(o.value)"
    >{{ o.text }}</button>
  </div>
</template>
