<script setup lang="ts">
import type { EventComment } from '~/types/events'

const props = defineProps<{ eventId: string }>()
const { t } = useI18n()
const api = useApi()

const comments = ref<EventComment[]>([])
const draft = ref('')
const loading = ref(true)
const busy = ref(false)
const failed = ref(false)

async function load() {
  try {
    comments.value = await api<EventComment[]>(`/events/${props.eventId}/comments`)
  } catch {
    failed.value = true
  } finally {
    loading.value = false
  }
}
onMounted(load)

async function send() {
  const body = draft.value.trim()
  if (!body || busy.value) return
  busy.value = true
  failed.value = false
  try {
    const created = await api<EventComment>(`/events/${props.eventId}/comments`, {
      method: 'POST',
      body: { body },
    })
    comments.value.push(created)
    draft.value = ''
  } catch {
    failed.value = true
  } finally {
    busy.value = false
  }
}

async function remove(id: string) {
  failed.value = false
  try {
    await api(`/events/${props.eventId}/comments/${id}`, { method: 'DELETE' })
    comments.value = comments.value.filter((c) => c.id !== id)
  } catch {
    failed.value = true
  }
}

function stamp(iso: string) {
  const d = new Date(iso)
  const time = `${String(d.getHours()).padStart(2, '0')}:${String(d.getMinutes()).padStart(2, '0')}`
  return `${d.getDate()} ${monthShort(d.getMonth()).toLowerCase()} · ${time}`
}
</script>

<template>
  <div class="comments">
    <p v-if="!loading && !comments.length" class="note-italic">{{ t('comments.none') }}</p>
    <ul v-if="comments.length" class="list">
      <li v-for="c in comments" :key="c.id">
        <UserAvatar :name="`${c.first_name} ${c.last_name}`" size="sm" />
        <div class="body">
          <div class="head">
            <b>{{ c.first_name }} {{ c.last_name }}</b>
            <time :datetime="c.created_at">{{ stamp(c.created_at) }}</time>
          </div>
          <p>{{ c.body }}</p>
        </div>
        <button
          v-if="c.can_delete"
          class="rm"
          type="button"
          :aria-label="t('comments.remove')"
          @click="remove(c.id)"
        >
          ×
        </button>
      </li>
    </ul>

    <form class="form" @submit.prevent="send">
      <FormField
        id="comment"
        v-model="draft"
        multiline
        :label="t('comments.write')"
        :placeholder="t('comments.placeholder')"
      />
      <BaseButton type="submit" :disabled="busy || !draft.trim()">{{ t('comments.send') }}</BaseButton>
    </form>
    <p v-if="failed" role="alert" class="note-italic">{{ t('common.error') }}</p>
  </div>
</template>

<style scoped>
.list li {
  display: flex;
  align-items: flex-start;
  gap: 12px;
  padding: 14px 16px;
  margin-bottom: 10px;
  background: var(--color-card);
  border: 1px solid var(--color-ochre-dark);
}
.body {
  flex: 1 1 auto;
  min-width: 0;
}
.head {
  display: flex;
  flex-wrap: wrap;
  align-items: baseline;
  gap: 4px 12px;
}
.head time {
  font-size: 14px;
  color: var(--color-muted);
}
.body p {
  margin: 4px 0 0;
  white-space: pre-line;
  overflow-wrap: anywhere;
}
.rm {
  flex: none;
  width: 32px;
  height: 32px;
  font-size: 20px;
  line-height: 1;
  color: var(--color-crimson);
  background: none;
  border: var(--border);
  cursor: pointer;
}
.form {
  display: flex;
  flex-direction: column;
  align-items: flex-start;
  gap: 12px;
  margin-top: 18px;
}
.form :deep(.field) {
  align-self: stretch;
}
</style>
