import { mount, flushPromises } from '@vue/test-utils'
import * as vue from 'vue'
import { beforeEach, describe, expect, it, vi } from 'vitest'

import RouteLegend from '../components/domain/RouteLegend.vue'
import RoutePointBadge from '../components/domain/RoutePointBadge.vue'
import RoutePointForm from '../components/domain/RoutePointForm.vue'
import RouteSection from '../components/domain/RouteSection.vue'

// Nuxt auto-imports these; the tests provide them by hand
const isAdmin = vue.ref(false)
const loadRoute = vi.fn()
beforeEach(() => {
  vi.stubGlobal('useI18n', () => ({ t: (key: string) => key }))
  vi.stubGlobal('useAuth', () => ({ isAdmin }))
  vi.stubGlobal('useRouteApi', () => ({ load: loadRoute, remove: vi.fn() }))
  for (const name of ['ref', 'computed', 'onMounted']) vi.stubGlobal(name, (vue as never)[name])
})

const sampleRoute = {
  id: 'r1',
  event_id: 'e1',
  city: 'Barcelona',
  start: { lat: 41.4, lng: 2.17, label: '' },
  end: { lat: 41.41, lng: 2.18, label: '' },
  streets: [],
  waypoints: [],
  geojson: { type: 'LineString', coordinates: [[2.17, 41.4], [2.18, 41.41]] },
  distance_m: 1500,
  points: [
    { kind: 'lluiment', lat: 41.4, lng: 2.17, name: 'Plaça' },
    { kind: 'carretillada', lat: 41.4, lng: 2.17, name: '' },
  ],
  updated_at: null,
}

const stubs = {
  RouteMap: { props: ['editable', 'line'], template: '<div class="map-stub" :data-editable="String(!!editable)" />' },
  RouteEditor: { template: '<div class="editor-stub" />' },
  RouteLegend: true,
  RoutePointBadge: true,
  BaseButton: { template: '<button class="btn"><slot /></button>' },
  BaseModal: true,
}

async function section() {
  const wrapper = mount(RouteSection, { props: { eventId: 'e1' }, global: { stubs } })
  await flushPromises()
  return wrapper
}

describe('RouteSection: what each role sees', () => {
  it('a normal member sees the map without any editing control', async () => {
    isAdmin.value = false
    loadRoute.mockResolvedValue(sampleRoute)
    const wrapper = await section()
    expect(wrapper.find('.map-stub').attributes('data-editable')).toBe('false')
    expect(wrapper.find('.btn').exists()).toBe(false)
    expect(wrapper.find('.editor-stub').exists()).toBe(false)
    expect(wrapper.text()).toContain('Plaça')
  })

  it('a normal member sees nothing at all when the bolo has no route', async () => {
    isAdmin.value = false
    loadRoute.mockResolvedValue(null)
    const wrapper = await section()
    expect(wrapper.find('.route').exists()).toBe(false)
  })

  it('an admin is offered to add a route when there is none', async () => {
    isAdmin.value = true
    loadRoute.mockResolvedValue(null)
    const wrapper = await section()
    const buttons = wrapper.findAll('.btn')
    expect(buttons.map((b) => b.text())).toEqual(['route.add'])
    await buttons[0].trigger('click')
    expect(wrapper.find('.editor-stub').exists()).toBe(true)
  })

  it('an admin can edit and delete an existing route', async () => {
    isAdmin.value = true
    loadRoute.mockResolvedValue(sampleRoute)
    const wrapper = await section()
    expect(wrapper.findAll('.btn').map((b) => b.text())).toEqual(['route.edit', 'route.delete'])
  })

  it('keeps the page usable if the route cannot be loaded', async () => {
    isAdmin.value = false
    loadRoute.mockRejectedValue(new Error('down'))
    const wrapper = await section()
    expect(wrapper.find('.route').exists()).toBe(false)
  })
})

describe('important points', () => {
  it('each kind has its own colour and shape', () => {
    const lluiment = mount(RoutePointBadge, { props: { kind: 'lluiment' } })
    const carretillada = mount(RoutePointBadge, { props: { kind: 'carretillada' } })
    expect(lluiment.attributes('style')).not.toEqual(carretillada.attributes('style'))
    expect(lluiment.classes()).toContain('badge--round')
    expect(carretillada.classes()).not.toContain('badge--round')
    expect(lluiment.text()).not.toEqual(carretillada.text())
  })

  it('the legend lists both kinds with their counts', () => {
    const wrapper = mount(RouteLegend, { props: { points: sampleRoute.points as never }, global: { stubs: { RoutePointBadge: true } } })
    const items = wrapper.findAll('li')
    expect(items).toHaveLength(2)
    expect(items[0].text()).toContain('route.kind.lluiment')
    expect(items[1].text()).toContain('route.kind.carretillada')
    expect(items.map((li) => li.find('b').text())).toEqual(['1', '1'])
  })

  it('the point form changes the kind and the name, and can delete the point', async () => {
    const wrapper = mount(RoutePointForm, {
      props: { point: { kind: 'lluiment', lat: 1, lng: 1, name: '' }, index: 0 },
      global: {
        stubs: {
          RoutePointBadge: true,
          BaseSelect: { props: ['modelValue', 'options'], template: '<select class="kind" @change="$emit(\'update:modelValue\', \'carretillada\')" />' },
          FormField: { props: ['modelValue'], template: '<input class="name" @input="$emit(\'update:modelValue\', \'Plaça\')" />' },
          BaseButton: { template: '<button class="btn"><slot /></button>' },
        },
      },
    })
    await wrapper.get('.kind').trigger('change')
    await wrapper.get('.name').trigger('input')
    expect(wrapper.emitted('update')).toEqual([[{ kind: 'carretillada' }], [{ name: 'Plaça' }]])
    await wrapper.findAll('.btn')[0].trigger('click')
    expect(wrapper.emitted('remove')).toHaveLength(1)
  })
})
