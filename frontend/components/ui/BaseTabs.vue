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
  flex-wrap: wrap;
}
.tabs__tab {
  min-height: var(--tap-size);
  padding: 10px 20px;
  margin-right: -1px;
  background: transparent;
  border: var(--border);
  color: var(--color-crimson);
  font-family: var(--font-title);
  font-size: 12.5px;
  letter-spacing: 0.14em;
  text-transform: uppercase;
  cursor: pointer;
}
.tabs__tab--active {
  background: var(--color-crimson);
  color: var(--color-ochre);
}
@media (max-width: 767px) {
  .tabs {
    width: 100%;
  }
  .tabs__tab {
    flex: 1;
    padding: 8px 6px;
    font-size: 11.5px;
    letter-spacing: 0.1em;
  }
}
</style>
