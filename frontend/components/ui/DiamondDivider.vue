<template>
  <div class="divider" role="separator">
    <span class="divider__line" />
    <span class="divider__diamond" />
    <span class="divider__line" />
  </div>
</template>

<style scoped>
.divider {
  display: flex;
  align-items: center;
  gap: var(--space-2);
  margin: var(--space-4) 0;
}
.divider__line {
  flex: 1;
  height: 1px;
  background: var(--color-crimson-accent);
}
.divider__diamond {
  width: 8px;
  height: 8px;
  background: var(--color-crimson-accent);
  transform: rotate(45deg);
}
</style>
