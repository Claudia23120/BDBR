<script setup lang="ts">
// Phase 0 placeholder: component showcase. Replaced by the real home in later phases.
const { t } = useI18n()

const tab = ref('upcoming')
const tabs = computed(() => [
  { key: 'upcoming', label: t('design.tabOne') },
  { key: 'past', label: t('design.tabTwo') },
  { key: 'all', label: t('design.tabThree') },
])
const name = ref('')
const notify = ref(true)
const modalOpen = ref(false)
</script>

<template>
  <div>
    <SectionHeader
      :kicker="t('design.kicker')"
      :title="t('design.title')"
      :lead="t('design.lead')"
    />
    <div class="container showcase">
      <h2>{{ t('design.buttons') }}</h2>
      <div class="row">
        <BaseButton>{{ t('design.primary') }}</BaseButton>
        <BaseButton variant="fire">{{ t('design.fire') }}</BaseButton>
        <BaseButton variant="ghost">{{ t('design.ghost') }}</BaseButton>
        <BaseButton @click="modalOpen = true">{{ t('design.modal') }}</BaseButton>
      </div>
      <DiamondDivider />

      <h2>{{ t('design.statusTags') }}</h2>
      <div class="row">
        <StatusTag>{{ t('design.statusOpen') }}</StatusTag>
        <StatusTag tone="muted">{{ t('design.statusPast') }}</StatusTag>
        <StatusTag tone="alert">{{ t('design.statusCancelled') }}</StatusTag>
      </div>
      <DiamondDivider />

      <h2>{{ t('design.tabs') }}</h2>
      <BaseTabs v-model="tab" :items="tabs" :label="t('design.tabs')" />
      <DiamondDivider />

      <h2>{{ t('design.forms') }}</h2>
      <BaseCard>
        <FormField id="name" v-model="name" :label="t('design.fieldName')" :hint="t('design.fieldHint')" />
        <BaseToggle v-model="notify" :label="t('design.notifyToggle')" />
      </BaseCard>
      <DiamondDivider />

      <h2>{{ t('design.progress') }}</h2>
      <p>{{ t('design.progressLabel') }}</p>
      <ProgressBar :value="22" :max="26" :label="t('design.progressLabel')" />
      <p><UserAvatar name="Nom Cognom" /></p>
    </div>

    <BaseModal
      :open="modalOpen"
      :title="t('design.modalTitle')"
      :close-label="t('common.close')"
      @close="modalOpen = false"
    >
      <p>{{ t('design.modalBody') }}</p>
    </BaseModal>
  </div>
</template>

<style scoped>
.showcase {
  padding-top: var(--space-4);
  padding-bottom: var(--space-5);
}
.row {
  display: flex;
  flex-wrap: wrap;
  gap: var(--space-3);
  align-items: center;
}
</style>
