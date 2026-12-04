import { mount } from '@vue/test-utils'
import { afterEach, describe, expect, it, vi } from 'vitest'

const access = vi.hoisted(() => ({ scopes: ['people-gator:annotate', 'people-gator:admin'] }))
vi.mock('@/composables/can-annotate', async () => {
  const { ref } = await import('vue')
  const useHasScope = (scope: string) => ref(access.scopes.includes(scope))
  return { useHasScope, useCanAnnotate: () => useHasScope('people-gator:annotate') }
})

import PersonEditableDetails from '@/components/custom/PersonEditableDetails.vue'
import { Select } from '@/components/ui/select'

afterEach(() => {
  access.scopes = ['people-gator:annotate', 'people-gator:admin']
})

describe('PersonEditableDetails', () => {
  it('edits identity authority IDs in the person header', async () => {
    const wrapper = mount(PersonEditableDetails, {
      global: { stubs: { PersonPortrait: true } },
      props: {
        modelValue: {
          name: 'Ada Lovelace',
          shortDescription: 'Mathematician',
          article: '',
          aliases: [],
        },
        personId: 'ada-lovelace',
        faceCount: 1,
        mentionCount: 2,
        libraryCount: 1,
        wikidataId: 'https://www.wikidata.org/wiki/Q7259',
        nationalLibraryAuthorityId: 'xx0000000',
      },
    })

    expect(wrapper.get('header').text()).toContain('https://www.wikidata.org/wiki/Q7259')
    expect(wrapper.get('a').attributes('href')).toBe('https://www.wikidata.org/wiki/Q7259')
    expect(wrapper.get('header').text()).toContain('xx0000000')
    expect(wrapper.find('section').text()).not.toContain('Wikidata')

    await wrapper.get('[aria-label="Edit Wikidata ID"]').trigger('click')
    const editable = wrapper.get('[role="textbox"]')
    editable.element.textContent = ' https://www.wikidata.org/wiki/Q123 '
    await editable.trigger('input')
    await wrapper.get('[aria-label="Save Wikidata ID"]').trigger('click')

    expect(wrapper.emitted('update:identifiers')?.[0]?.[0]).toEqual({
      wikidataId: 'https://www.wikidata.org/wiki/Q123',
      nationalLibraryAuthorityId: 'xx0000000',
    })
  })

  const base = {
    modelValue: { name: 'Karel Vrba', shortDescription: '', article: '', aliases: [] },
    personId: 'karel',
    faceCount: 0,
    mentionCount: 0,
    libraryCount: 0,
    wikidataId: '',
    nationalLibraryAuthorityId: '',
  }
  const nameDates = {
    firstName: 'Karel',
    middleNames: '',
    surname: 'Vrba',
    birthDate: '1890-03-14',
    deathDate: '',
  }

  it('shows details without edit controls to viewers lacking the annotate scope', () => {
    access.scopes = []
    const wrapper = mount(PersonEditableDetails, {
      global: { stubs: { PersonPortrait: true } },
      props: { ...base, nameDates },
    })
    expect(wrapper.text()).toContain('Karel Vrba')
    expect(wrapper.get('[aria-label="Name and life dates"]').text()).toContain('1890')
    expect(wrapper.find('[aria-label^="Edit "]').exists()).toBe(false)
  })

  it('shows and edits structured names and life dates', async () => {
    const wrapper = mount(PersonEditableDetails, {
      global: { stubs: { PersonPortrait: true } },
      props: { ...base, nameDates },
    })
    const section = () => wrapper.get('[aria-label="Name and life dates"]')
    expect(section().text()).toContain('Karel')
    expect(section().text()).toContain('Vrba')
    expect(section().text()).toContain('1890')
    expect(section().text()).toContain('Died—')

    await wrapper.get('[aria-label="Edit name and life dates"]').trigger('click')
    await wrapper.get('input[aria-label="Middle names"]').setValue('  Jan   Maria ')
    await wrapper.get('input[aria-label="Died"]').setValue('1962-11-02')
    await wrapper.get('input[aria-label="First name"]').setValue('')
    await wrapper.get('[aria-label="Save name and life dates"]').trigger('click')

    expect(wrapper.emitted('update:nameDates')?.[0]?.[0]).toEqual({
      firstName: '',
      middleNames: 'Jan Maria',
      surname: 'Vrba',
      birthDate: '1890-03-14',
      deathDate: '1962-11-02',
    })
    expect(wrapper.find('input[aria-label="Died"]').exists()).toBe(false)
  })

  it('keeps editing and explains a death date before the birth date', async () => {
    const wrapper = mount(PersonEditableDetails, {
      global: { stubs: { PersonPortrait: true } },
      props: { ...base, nameDates },
    })
    await wrapper.get('[aria-label="Edit name and life dates"]').trigger('click')
    await wrapper.get('input[aria-label="Died"]').setValue('1880-01-01')
    await wrapper.get('[aria-label="Save name and life dates"]').trigger('click')

    expect(wrapper.emitted('update:nameDates')).toBeUndefined()
    expect(wrapper.get('[role="alert"]').text()).toBe('Death date must not be before birth date.')
    expect(wrapper.get('input[aria-label="Died"]').attributes('aria-invalid')).toBe('true')

    await wrapper.get('[aria-label="Cancel name and life dates editing"]').trigger('click')
    expect(wrapper.find('[role="alert"]').exists()).toBe(false)
    expect(wrapper.text()).not.toContain('1880')
  })

  it('keeps a year or month at its precision instead of inventing a day (#213)', async () => {
    const wrapper = mount(PersonEditableDetails, {
      global: { stubs: { PersonPortrait: true } },
      props: { ...base, nameDates },
    })
    await wrapper.get('[aria-label="Edit name and life dates"]').trigger('click')
    expect(wrapper.get('input[aria-label="Born"]').attributes('type')).toBe('text')
    await wrapper.get('input[aria-label="Died"]').setValue('1962')
    await wrapper.get('input[aria-label="Born"]').setValue('800')
    await wrapper.get('[aria-label="Save name and life dates"]').trigger('click')
    expect(wrapper.emitted('update:nameDates')?.[0]?.[0]).toMatchObject({
      birthDate: '0800',
      deathDate: '1962',
    })
  })

  it('shows dates at their precision and shortens the date when a coarser precision is chosen (#213)', async () => {
    const wrapper = mount(PersonEditableDetails, {
      global: { stubs: { PersonPortrait: true } },
      props: { ...base, nameDates: { ...nameDates, birthDate: '1868', deathDate: '1921-07' } },
    })
    const section = () => wrapper.get('[aria-label="Name and life dates"]')
    expect(section().text()).toContain('Born1868')
    expect(section().text()).toMatch(/Died\S*Jul\S* 1921/)
    expect(section().text()).not.toMatch(/Jul\S* \d{1,2},? 1921/)

    await wrapper.get('[aria-label="Edit name and life dates"]').trigger('click')
    expect(wrapper.get<HTMLInputElement>('input[aria-label="Died"]').element.value).toBe('1921-07')
    const precision = (label: string) =>
      wrapper
        .findAllComponents(Select)
        .find((select) => select.find(`[aria-label="${label} precision"]`).exists())!
    const input = (label: string) =>
      wrapper.get<HTMLInputElement>(`input[aria-label="${label}"]`).element.value
    // An unknown date claims no precision.
    expect(precision('Born').props('modelValue')).toBe(9)
    await wrapper.get('input[aria-label="Born"]').setValue('')
    expect(precision('Born').props('modelValue')).toBeUndefined()
    expect(precision('Born').get('[aria-label="Born precision"]').text()).toBe('—')
    // The precision follows the typed format both ways: typing sets it, and
    // choosing a coarser one shortens the typed date.
    expect(precision('Died').props('modelValue')).toBe(10)
    await wrapper.get('input[aria-label="Born"]').setValue('1868-04-12')
    expect(precision('Born').props('modelValue')).toBe(11)
    precision('Born').vm.$emit('update:modelValue', 10)
    precision('Died').vm.$emit('update:modelValue', 9)
    await wrapper.vm.$nextTick()
    expect([input('Born'), input('Died')]).toEqual(['1868-04', '1921'])
    expect(precision('Born').props('modelValue')).toBe(10)
    expect(precision('Died').props('modelValue')).toBe(9)
    // Typing more detail raises it again.
    await wrapper.get('input[aria-label="Died"]').setValue('1921-07-14')
    expect(precision('Died').props('modelValue')).toBe(11)
    precision('Died').vm.$emit('update:modelValue', 10)
    await wrapper.vm.$nextTick()
    expect(input('Died')).toBe('1921-07')
    await wrapper.get('[aria-label="Save name and life dates"]').trigger('click')
    expect(wrapper.emitted('update:nameDates')?.[0]?.[0]).toMatchObject({
      birthDate: '1868-04',
      deathDate: '1921-07',
    })
  })

  it('accepts a death period that contains the birth day', async () => {
    const wrapper = mount(PersonEditableDetails, {
      global: { stubs: { PersonPortrait: true } },
      props: { ...base, nameDates: { ...nameDates, birthDate: '1890-05-03' } },
    })
    await wrapper.get('[aria-label="Edit name and life dates"]').trigger('click')
    await wrapper.get('input[aria-label="Died"]').setValue('1890-04')
    await wrapper.get('[aria-label="Save name and life dates"]').trigger('click')
    expect(wrapper.get('[role="alert"]').text()).toBe('Death date must not be before birth date.')
    await wrapper.get('input[aria-label="Died"]').setValue('1890')
    await wrapper.get('[aria-label="Save name and life dates"]').trigger('click')
    expect(wrapper.emitted('update:nameDates')?.[0]?.[0]).toMatchObject({ deathDate: '1890' })
  })

  it.each(['1890-13', '1890-03-', '0', '14.3.1890'])(
    'rejects the incomplete date %s without sending or clearing the stored one',
    async (input) => {
      const wrapper = mount(PersonEditableDetails, {
        global: { stubs: { PersonPortrait: true } },
        props: { ...base, nameDates },
      })
      await wrapper.get('[aria-label="Edit name and life dates"]').trigger('click')
      await wrapper.get('input[aria-label="Born"]').setValue(input)
      await wrapper.get('input[aria-label="Born"]').trigger('keydown', { key: 'Enter' })
      expect(wrapper.emitted('update:nameDates')).toBeUndefined()
      const alert = wrapper.get('[role="alert"]')
      expect(alert.text()).toBe('Enter a date as YYYY, YYYY-MM or YYYY-MM-DD.')
      expect(alert.element.closest('dl')).toBeNull()
      expect(wrapper.get('input[aria-label="Born"]').attributes('aria-invalid')).toBe('true')
      await wrapper.get('[aria-label="Cancel name and life dates editing"]').trigger('click')
      expect(wrapper.text()).toContain('1890')
    },
  )
})
