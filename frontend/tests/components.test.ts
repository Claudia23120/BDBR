import { mount } from '@vue/test-utils'
import { describe, expect, it } from 'vitest'

import BaseModal from '../components/ui/BaseModal.vue'
import BaseToggle from '../components/ui/BaseToggle.vue'
import ProgressBar from '../components/ui/ProgressBar.vue'
import SkeletonBlock from '../components/ui/SkeletonBlock.vue'
import StatusTag from '../components/ui/StatusTag.vue'
import UserAvatar from '../components/ui/UserAvatar.vue'

describe('StatusTag', () => {
  it('is plain text, not a button', () => {
    const wrapper = mount(StatusTag, { slots: { default: 'Obert' } })
    expect(wrapper.element.tagName).toBe('SPAN')
    expect(wrapper.find('button').exists()).toBe(false)
    expect(wrapper.text()).toBe('Obert')
  })
})

describe('BaseToggle', () => {
  it('exposes switch semantics and emits the new value', async () => {
    const wrapper = mount(BaseToggle, { props: { modelValue: false, label: 'Avisos' } })
    const button = wrapper.get('button')
    expect(button.attributes('role')).toBe('switch')
    expect(button.attributes('aria-checked')).toBe('false')
    await button.trigger('click')
    expect(wrapper.emitted('update:modelValue')?.[0]).toEqual([true])
  })
})

describe('ProgressBar', () => {
  it('reports ARIA values and clamps the width', () => {
    const wrapper = mount(ProgressBar, { props: { value: 30, max: 26, label: 'x' } })
    expect(wrapper.attributes('role')).toBe('progressbar')
    expect(wrapper.attributes('aria-valuenow')).toBe('30')
    expect(wrapper.get('.bar__fill').attributes('style')).toContain('100%')
  })
})

describe('UserAvatar', () => {
  it('shows up to two initials', () => {
    const wrapper = mount(UserAvatar, { props: { name: 'maria del mar soler' } })
    expect(wrapper.text()).toBe('MD')
  })
})

describe('BaseModal', () => {
  it('renders an accessible dialog and emits close', async () => {
    const wrapper = mount(BaseModal, {
      props: { open: true, title: 'Passa llista', closeLabel: 'Tanca' },
      attachTo: document.body,
    })
    const dialog = document.body.querySelector('[role="dialog"]')
    expect(dialog?.getAttribute('aria-modal')).toBe('true')
    ;(document.body.querySelector('.modal__close') as HTMLElement).click()
    expect(wrapper.emitted('close')).toBeTruthy()
    wrapper.unmount()
  })
})

describe('SkeletonBlock', () => {
  it('is decorative and takes its size from props', () => {
    const wrapper = mount(SkeletonBlock, { props: { width: '40%', height: '24px' } })
    expect(wrapper.attributes('aria-hidden')).toBe('true')
    expect(wrapper.attributes('style')).toContain('width: 40%')
    expect(wrapper.attributes('style')).toContain('height: 24px')
  })
})
