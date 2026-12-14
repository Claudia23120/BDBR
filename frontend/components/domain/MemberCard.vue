<script setup lang="ts">
const { t } = useI18n()
const props = defineProps<{
  name: string
  type: 'titular' | 'supporter'
  position: string | null
  joinedAt: string | null
  inactive?: boolean
}>()

const roleText = computed(
  () => props.position || t(props.type === 'titular' ? 'members.roleTitular' : 'members.roleSupporter'),
)
</script>

<template>
  <article class="m">
    <span class="m__avatar-lg"><UserAvatar :name="name" /></span>
    <span class="m__avatar-sm"><UserAvatar :name="name" size="sm" /></span>
    <div class="m__text">
      <h3>{{ name }}</h3>
      <div class="m__role">{{ roleText }}</div>
    </div>
    <StatusTag class="m__type">{{ t(`memberType.${type}`) }}</StatusTag>
    <StatusTag v-if="inactive" tone="muted">{{ t('users.inactive') }}</StatusTag>
    <div v-if="joinedAt || $slots.actions" class="m__bottom">
      <div v-if="joinedAt" class="m__foot">
        <span>{{ t('members.sinceLabel') }} <b>{{ joinedAt.slice(0, 4) }}</b></span>
      </div>
      <div v-if="$slots.actions" class="m__actions"><slot name="actions" /></div>
    </div>
  </article>
</template>

<style scoped>
.m {
  height: 100%;
  display: flex;
  flex-direction: column;
  align-items: flex-start;
  gap: 6px;
  padding: 24px 22px;
  background: var(--color-card);
  border: var(--border);
}
.m__avatar-lg {
  margin-bottom: 12px;
}
.m__avatar-sm {
  display: none;
}
.m h3 {
  font-weight: 600;
  font-size: 20px;
  letter-spacing: 0.05em;
  color: var(--color-crimson);
}
.m__role {
  font-style: italic;
  color: var(--color-ink-soft);
}
.m__foot {
  padding-top: 12px;
  border-top: 1px solid var(--color-line);
  font-size: 15.5px;
  color: var(--color-muted);
}
.m__bottom {
  /* Pinned to the bottom so cards in a row line up whatever they contain */
  width: 100%;
  margin-top: auto;
  padding-top: 6px;
}
.m__actions {
  margin-top: 12px;
}
.m__foot b {
  font-family: var(--font-title);
  font-weight: 500;
  color: var(--color-crimson);
}

/* Mobile: compact row */
@media (max-width: 767px) {
  .m {
    flex-wrap: wrap;
    flex-direction: row;
    align-items: center;
    gap: 14px;
    padding: 12px 14px;
  }
  .m__avatar-lg,
  .m__foot {
    display: none;
  }
  .m__avatar-sm {
    display: block;
  }
  .m__bottom {
    flex-basis: 100%;
    margin-top: 0;
    padding-top: 0;
  }
  .m__actions {
    margin-top: 0;
  }
  .m__text {
    flex: 1;
    min-width: 0;
  }
  .m h3 {
    font-size: 15.5px;
    letter-spacing: 0.04em;
  }
  .m__role {
    font-size: 15px;
  }
}
</style>
