<script setup lang="ts">
import { nextTick, ref, watch } from 'vue'

const props = defineProps<{ open: boolean; title: string; closeLabel: string }>()
const emit = defineEmits<{ close: [] }>()

const dialog = ref<HTMLElement | null>(null)

// Move focus into the dialog when it opens.
watch(
  () => props.open,
  async (isOpen) => {
    if (!isOpen) return
    await nextTick()
    dialog.value?.focus()
  },
)
</script>

<template>
  <Teleport to="body">
    <div v-if="open" class="overlay" @click.self="emit('close')">
      <div
        ref="dialog"
        class="modal"
        role="dialog"
        aria-modal="true"
        :aria-label="title"
        tabindex="-1"
        @keydown.esc="emit('close')"
      >
        <header class="modal__head">
          <h2 class="modal__title">{{ title }}</h2>
          <button class="modal__close" type="button" :aria-label="closeLabel" @click="emit('close')">
            ×
          </button>
        </header>
        <div class="modal__body"><slot /></div>
      </div>
    </div>
  </Teleport>
</template>

<style scoped>
.overlay {
  position: fixed;
  inset: 0;
  background: rgba(18, 8, 7, 0.7);
  display: flex;
  align-items: center;
  justify-content: center;
  z-index: 100;
}
.modal {
  background: var(--color-card);
  border: var(--border);
  width: min(560px, 100%);
  max-height: 90vh;
  overflow: auto;
}
.modal__head {
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: var(--space-3);
  border-bottom: var(--border);
}
.modal__title {
  margin: 0;
  font-size: 1rem;
}
.modal__close {
  width: var(--tap-size);
  height: var(--tap-size);
  background: none;
  border: 0;
  font-size: 1.6rem;
  cursor: pointer;
  color: var(--color-crimson);
}
.modal__body {
  padding: var(--space-3);
}

/* Mobile: bottom sheet */
@media (max-width: 640px) {
  .overlay {
    align-items: flex-end;
  }
  .modal {
    width: 100%;
    max-height: 92vh;
  }
}
</style>
