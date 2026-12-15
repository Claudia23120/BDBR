<script setup lang="ts">
import type { RollCall } from '~/types/music'

const props = defineProps<{ rehearsalId: string | null }>()
const emit = defineEmits<{ close: []; changed: [] }>()

const { t } = useI18n()
const api = useApi()

const data = ref<RollCall | null>(null)
const everyone = ref<{ id: string; first_name: string; last_name: string }[]>([])
const search = ref('')
const error = ref('')
const busy = ref(false)

watch(
  () => props.rehearsalId,
  async (id) => {
    data.value = null
    error.value = ''
    search.value = ''
    if (!id) return
    ;[data.value, everyone.value] = await Promise.all([
      api<RollCall>(`/rehearsals/${id}/roll-call`),
      api<typeof everyone.value>('/members'),
    ]).catch(() => {
      error.value = t('common.error')
      return [null, []] as [null, never[]]
    })
  },
  { immediate: true },
)

const rehearsal = computed(() => data.value?.rehearsal)
const started = computed(() => !!rehearsal.value && hasStarted(rehearsal.value.rehearsal_date))
const title = computed(() => {
  if (!rehearsal.value) return t('music.rollCall')
  const d = parseIso(rehearsal.value.rehearsal_date)
  const weekday = longDate(rehearsal.value.rehearsal_date).split(',')[0]
  return `${t('music.rollCall')} · ${weekday} ${d.day} ${monthShort(d.monthIndex)} · ${hhmm(rehearsal.value.start_time)}`
})

const errorFor = (e: any) => {
  const code = e?.data?.detail
  const known = [
    'rehearsal_full',
    'rehearsal_priority_only',
    'pending_attendance',
    'rehearsal_cancelled',
    'rehearsal_validated',
  ]
  return known.includes(code) ? t(`music.error.${code}`) : t('common.error')
}

async function run(request: () => Promise<RollCall>) {
  busy.value = true
  error.value = ''
  try {
    data.value = await request()
    emit('changed')
  } catch (e) {
    error.value = errorFor(e)
  } finally {
    busy.value = false
  }
}

const base = computed(() => `/rehearsals/${props.rehearsalId}`)
const mark = (userId: string, attended: boolean | null) =>
  run(() => api<RollCall>(`${base.value}/signups/${userId}/attendance`, { method: 'PUT', body: { attended } }))
const walkIn = (userId: string) =>
  run(() => api<RollCall>(`${base.value}/walk-ins`, { method: 'POST', body: { user_id: userId } }))
const validate = () => run(() => api<RollCall>(`${base.value}/validate`, { method: 'POST' }))
// Before the day, a director manages the sign-ups instead (same seat rules as for members)
const addSignup = (userId: string) =>
  run(async () => {
    await api(`${base.value}/signups/${userId}`, { method: 'PUT' })
    return api<RollCall>(`${base.value}/roll-call`)
  })
const removeSignup = (userId: string) =>
  run(async () => {
    await api(`${base.value}/signups/${userId}`, { method: 'DELETE' })
    return api<RollCall>(`${base.value}/roll-call`)
  })

const cancelled = computed(() => !!rehearsal.value?.cancelled)
const confirmingDelete = ref(false)
watch(
  () => props.rehearsalId,
  () => (confirmingDelete.value = false),
)
const toggleCancelled = () =>
  run(async () => {
    await api(`${base.value}/cancel`, { method: cancelled.value ? 'DELETE' : 'PUT' })
    return api<RollCall>(`${base.value}/roll-call`)
  })
async function removeRehearsal() {
  busy.value = true
  error.value = ''
  try {
    await api(base.value, { method: 'DELETE' })
    emit('changed')
    emit('close')
  } catch (e) {
    confirmingDelete.value = false
    error.value = errorFor(e)
  } finally {
    busy.value = false
  }
}

const candidates = computed(() => {
  const inList = new Set(data.value?.people.map((p) => p.id))
  const needle = search.value.trim().toLowerCase()
  return everyone.value.filter(
    (p) => !inList.has(p.id) && (!needle || `${p.first_name} ${p.last_name}`.toLowerCase().includes(needle)),
  )
})

const tags = (p: RollCall['people'][number]) =>
  [
    p.member_type === 'supporter' ? t('memberType.supporter') : p.priority ? t('music.priority') : '',
    p.walk_in ? t('music.added') : '',
  ]
    .filter(Boolean)
    .join(' · ')
const summary = computed(() =>
  data.value
    ? t('music.summary', { came: data.value.came, absent: data.value.absent, pending: data.value.pending })
    : '',
)
</script>

<template>
  <BaseModal :open="!!rehearsalId" :title="title" :close-label="t('common.close')" @close="emit('close')">
    <p v-if="!data && !error" role="status" class="note-italic">{{ t('common.loading') }}</p>
    <p v-if="error" role="alert" class="err">{{ error }}</p>

    <template v-if="data && rehearsal">
      <p v-if="cancelled" class="note-italic">{{ t('music.cancelledNote') }}</p>
      <p v-if="!data.people.length" class="note-italic">{{ t('music.nobodyYet') }}</p>
      <ul class="people">
        <li v-for="p in data.people" :key="p.id" class="at">
          <span class="nm">
            {{ p.first_name }} {{ p.last_name }}<em v-if="tags(p)" class="pt">{{ tags(p) }}</em>
          </span>
          <div v-if="started && !cancelled" class="seg" role="group" :aria-label="`${p.first_name} ${p.last_name}`">
            <button
              type="button"
              class="sg"
              :class="{ 'sg--yes': p.attended === true }"
              :aria-pressed="p.attended === true"
              :disabled="busy"
              @click="mark(p.id, p.attended === true ? null : true)"
            >
              {{ t('music.came') }}
            </button>
            <button
              type="button"
              class="sg"
              :class="{ 'sg--no': p.attended === false }"
              :aria-pressed="p.attended === false"
              :disabled="busy"
              @click="mark(p.id, p.attended === false ? null : false)"
            >
              {{ t('music.didNotCome') }}
            </button>
          </div>
          <BaseButton v-else-if="!started && !cancelled" variant="ghost" size="sm" :disabled="busy" @click="removeSignup(p.id)">
            {{ t('groups.remove') }}
          </BaseButton>
        </li>
      </ul>

      <div v-if="!cancelled" class="add">
        <div class="ak">{{ t(started ? 'music.walkInQuestion' : 'music.addSomeone') }}</div>
        <FormField id="rc-search" v-model="search" type="search" :label="t('groups.search')" />
        <div class="pills">
          <button
            v-for="c in candidates.slice(0, 24)"
            :key="c.id"
            type="button"
            class="pill"
            :disabled="busy"
            @click="started ? walkIn(c.id) : addSignup(c.id)"
          >
            + {{ c.first_name }} {{ c.last_name }}
          </button>
        </div>
      </div>

      <div v-if="started && !cancelled" class="foot">
        <span class="summary">{{ summary }}</span>
        <BaseButton
          size="sm"
          :variant="rehearsal.validated ? 'ghost' : 'primary'"
          :disabled="busy || data.pending > 0 || rehearsal.validated"
          @click="validate"
        >
          {{ t(rehearsal.validated ? 'music.validated' : 'music.validate') }}
        </BaseButton>
      </div>
      <p v-if="started && !cancelled && data.pending > 0" class="note-italic hint">{{ t('music.markEveryone') }}</p>

      <div v-if="!rehearsal.validated" class="danger">
        <template v-if="!confirmingDelete">
          <BaseButton variant="ghost" size="sm" :disabled="busy" @click="toggleCancelled">
            {{ t(cancelled ? 'music.reopen' : 'music.cancelDay') }}
          </BaseButton>
          <BaseButton variant="ghost" size="sm" :disabled="busy" @click="confirmingDelete = true">
            {{ t('music.deleteDay') }}
          </BaseButton>
        </template>
        <template v-else>
          <span class="ask">{{ t('music.deleteAsk') }}</span>
          <BaseButton variant="ghost" size="sm" :disabled="busy" @click="confirmingDelete = false">
            {{ t('common.cancel') }}
          </BaseButton>
          <BaseButton size="sm" :disabled="busy" @click="removeRehearsal">
            {{ t('music.deleteConfirm') }}
          </BaseButton>
        </template>
      </div>
    </template>
  </BaseModal>
</template>

<style scoped>
.err {
  color: #a3410a;
}
.at {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 8px 16px;
  padding: 9px 0;
  border-bottom: 1px solid var(--color-ochre-dark);
}
.nm {
  flex: 1 1 180px;
  font-weight: 600;
}
.pt {
  margin-left: 8px;
  font-style: normal;
  font-family: var(--font-title);
  font-size: 10px;
  letter-spacing: 0.14em;
  text-transform: uppercase;
  color: var(--color-crimson-accent);
}
.seg {
  display: flex;
}
.sg {
  min-height: 44px;
  padding: 8px 16px;
  margin-right: -1px;
  background: var(--color-card);
  border: var(--border);
  color: var(--color-crimson);
  font-family: var(--font-title);
  font-size: 11.5px;
  letter-spacing: 0.1em;
  text-transform: uppercase;
  cursor: pointer;
}
.sg--yes {
  background: var(--color-crimson);
  color: var(--color-ochre);
}
.sg--no {
  background: #2a1311;
  border-color: #2a1311;
  color: var(--color-ochre);
}
.add {
  margin-top: 18px;
  padding-top: 14px;
  border-top: 1px solid var(--color-ochre-dark);
}
.ak {
  margin-bottom: 8px;
  font-family: var(--font-title);
  font-size: 11px;
  letter-spacing: 0.16em;
  text-transform: uppercase;
  color: var(--color-crimson);
}
.pills {
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
  max-height: 180px;
  overflow-y: auto;
}
.pill {
  min-height: 40px;
  padding: 6px 12px;
  background: transparent;
  border: 1px dashed var(--color-crimson-accent);
  color: var(--color-crimson);
  font-size: 16px;
  cursor: pointer;
}
.foot {
  display: flex;
  flex-wrap: wrap;
  justify-content: space-between;
  align-items: center;
  gap: 10px 16px;
  margin-top: 18px;
  padding-top: 14px;
  border-top: var(--border);
}
.summary {
  font-style: italic;
  font-size: 15.5px;
  color: var(--color-ink-soft);
}
.danger {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 10px;
  margin-top: 18px;
  padding-top: 14px;
  border-top: 1px solid var(--color-ochre-dark);
}
.ask {
  flex: 1 1 100%;
  font-style: italic;
}
.hint {
  margin-top: 8px;
  font-size: 15px;
}
@media (max-width: 767px) {
  .seg {
    width: 100%;
  }
  .sg {
    flex: 1;
    padding: 8px 6px;
    font-size: 11px;
  }
}
</style>
