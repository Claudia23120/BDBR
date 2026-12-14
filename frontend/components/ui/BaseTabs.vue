<script setup lang="ts">
const props = defineProps<{
  modelValue: string
  items: { key: string; label: string }[]
  label: string
}>()
const emit = defineEmits<{ 'update:modelValue': [value: string] }>()

function onKey(event: KeyboardEvent, index: number) {
  const last = props.items.length - 1
  let next = index
  if (event.key === 'ArrowRight') next = index === last ? 0 : index + 1
  else if (event.key === 'ArrowLeft') next = index === 0 ? last : index - 1
  else return
  event.preventDefault()
  emit('update:modelValue', props.items[next].key)
}
</script>

<template>
  <div class="tabs" role="tablist" :aria-label="label">
    <button
      v-for="(item, i) in items"
      :key="item.key"
      class="tabs__tab"
      :class="{ 'tabs__tab--active': item.key === modelValue }"
      type="button"
      role="tab"
      :aria-selected="item.key === modelValue"
      :tabindex="item.key === modelValue ? 0 : -1"
      @click="emit('update:modelValue', item.key)"
      @keydown="onKey($event, i)"
    >
      {{ item.label }}
    </button>
  </div>
</template>

<style scoped>
.tabs {
  display: flex;
  border-bottom: var(--border);
}
.tabs__tab {
  min-height: var(--tap-size);
  padding: 0 var(--space-3);
  background: none;
  border: 0;
  border-bottom: 3px solid transparent;
  font-family: var(--font-title);
  font-size: 0.78rem;
  letter-spacing: 0.16em;
  text-transform: uppercase;
  color: var(--color-ink);
  cursor: pointer;
}
.tabs__tab--active {
  color: var(--color-crimson);
  border-bottom-color: var(--color-fire);
}
</style>
