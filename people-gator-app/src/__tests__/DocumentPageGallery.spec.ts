import { flushPromises, mount } from '@vue/test-utils'
import { defineComponent, nextTick } from 'vue'
import { createMemoryHistory, createRouter } from 'vue-router'
import { afterEach, describe, expect, it, vi } from 'vitest'

import DocumentPageGallery from '@/components/custom/DocumentPageGallery.vue'
import { type PageGalleryItem } from '@/viewmodels/document-page-gallery'

const item = (index: number, current = false): PageGalleryItem => ({
  sourceId: `source-${index}`,
  library: 'preview-mzk',
  documentId: 'doc',
  pageId: `page-${index}`,
  label: `page-${index}`,
  current,
  verified: index === 3,
  thumbnailUrl: index === 2 ? '' : `blob:${index}`,
  thumbnailLoading: false,
  thumbnailFailed: index === 2,
})

async function mountGallery(props: Record<string, unknown> = {}) {
  const router = createRouter({
    history: createMemoryHistory(),
    routes: [
      {
        path: '/libraries/:libraryId/documents/:documentId/pages/:pageId',
        name: 'document-page',
        component: defineComponent(() => () => null),
      },
    ],
  })
  await router.push({
    name: 'document-page',
    params: { libraryId: 'preview-mzk', documentId: 'doc', pageId: 'page-1' },
    query: { person: 'face', line: 'l1', link_state: 'manual', evidence_user: 'user' },
  })
  const wrapper = mount(DocumentPageGallery, {
    attachTo: document.body,
    props: {
      items: [item(1, true), item(2), item(3)],
      totalCount: 3,
      location: (target: PageGalleryItem) => ({
        name: 'document-page',
        params: { libraryId: target.library, documentId: target.documentId, pageId: target.pageId },
      }),
      ...props,
    },
    global: { plugins: [router] },
  })
  return { wrapper, router }
}

afterEach(() => {
  document.body.innerHTML = ''
})

describe('DocumentPageGallery', () => {
  it('links the title to the API document target, without nesting page links', async () => {
    const url = 'https://archive.example/document-from-api'
    const { wrapper } = await mountGallery({ documentUrl: url, documentName: 'Ledger' })
    const link = wrapper.get('#document-pages-title a[target="_blank"]')
    expect(link.attributes('href')).toBe(url)
    expect(link.attributes('rel')).toBe('noopener noreferrer')
    expect(link.text()).toBe('Ledger')
    expect(link.attributes('aria-label')).toBe(
      'Ledger: open document in Digitální knihovna (new tab)',
    )
    // The icon follows the title inside the link, so it takes the title's colour.
    expect(link.element.lastElementChild?.tagName.toLowerCase()).toBe('svg')
    expect(wrapper.find('a a').exists()).toBe(false)
    await wrapper.setProps({ documentUrl: undefined })
    expect(wrapper.find('a[target="_blank"]').exists()).toBe(false)
    expect(wrapper.get('#document-pages-title').text()).toBe('Ledger')
    wrapper.unmount()
  })

  it('links the page counter to the API page target', async () => {
    const url = 'https://archive.example/page-from-api'
    const { wrapper } = await mountGallery({ pageUrl: url, pageNumber: 2, documentPageCount: 3 })
    const link = wrapper.get('[data-slot="page-source-link"]')
    expect(link.attributes('href')).toBe(url)
    expect(link.attributes('target')).toBe('_blank')
    expect(link.text()).toBe(
      '2/3Page 2 of 3 registered pages: open page in Digitální knihovna (new tab)',
    )
    await wrapper.setProps({ pageUrl: null })
    expect(wrapper.find('[data-slot="page-source-link"]').exists()).toBe(false)
    expect(wrapper.text()).toContain('2/3')
    wrapper.unmount()
  })

  it('shows document-wide face and mention verification progress', async () => {
    const { wrapper } = await mountGallery()
    expect(wrapper.find('[data-link-progress]').exists()).toBe(false)
    await wrapper.setProps({
      linkStats: { faces: { verified: 2, total: 5 }, mentions: { total: 4 } },
    })
    const rings = wrapper.findAll('[data-link-progress]')
    expect(rings.map((ring) => ring.attributes('aria-label'))).toEqual([
      '2 of 5 faces verified',
      '0 of 4 mentions verified',
    ])
    expect(rings[0]!.findAll('circle')).toHaveLength(2)
    expect(rings[1]!.findAll('circle')).toHaveLength(1)
    vi.stubGlobal(
      'ResizeObserver',
      class {
        observe() {}
        unobserve() {}
        disconnect() {}
      },
    )
    // Focus explains the ring and breaks the total down by link state.
    await wrapper.setProps({
      linkStats: { faces: { verified: 2, manual: 1, automatic: 1, unassigned: 1, total: 5 } },
      documentPageCount: 4,
      verifiedPageCount: 1,
    })
    expect(wrapper.find('[data-verification-progress][title]').exists()).toBe(false)
    const [pages, faces] = wrapper.findAll('[data-verification-progress]')
    expect(pages!.attributes('tabindex')).toBe('0')
    await faces!.trigger('focus')
    await flushPromises()
    const panel = document.body.querySelector('[data-progress-breakdown]')!
    expect(panel.querySelector('div')!.textContent).toBe('Faces5')
    expect(
      [...panel.querySelectorAll('dt')].map((term) => [
        term.textContent,
        term.nextElementSibling!.textContent,
        term.nextElementSibling!.nextElementSibling!.textContent!.trim(),
      ]),
    ).toEqual([
      ['Verified', '2', '40%'],
      ['Manual', '1', '20%'],
      ['Automatic', '1', '20%'],
      ['Unassigned', '1', '20%'],
    ])
    // The gallery stops keys from reaching the viewer; Escape must still close the tooltip.
    await faces!.trigger('keydown', { key: 'Escape' })
    await flushPromises()
    expect(document.body.querySelector('[data-progress-breakdown]')).toBeNull()
    // Touch has no hover or keyboard focus: a tap opens the same panel, a second tap closes it.
    await rings[1]!.trigger('click')
    await flushPromises()
    expect(document.body.querySelector('[data-progress-breakdown] div')!.textContent).toBe(
      'Mentions0',
    )
    await rings[1]!.trigger('click')
    await flushPromises()
    expect(document.body.querySelector('[data-progress-breakdown]')).toBeNull()
    vi.unstubAllGlobals()
    wrapper.unmount()
  })

  it('names every page link and marks only the current page', async () => {
    const { wrapper } = await mountGallery()
    const nav = wrapper.get('nav')
    expect(nav.attributes('aria-label')).toBe('Document pages')
    expect(wrapper.get('#document-pages-title').text()).toContain('Document pages')
    expect(wrapper.text()).toContain('3 registered pages')
    const links = wrapper.findAll('a')
    expect(links.map((link) => link.attributes('aria-label'))).toEqual([
      'Page page-1, current page',
      'Page page-2',
      'Page page-3, verified',
    ])
    expect(links.map((link) => link.attributes('aria-current'))).toEqual([
      'page',
      undefined,
      undefined,
    ])
    expect(links[1]!.text()).toContain('No preview')
    wrapper.unmount()
  })

  it('announces selected-person membership without displaying annotation statistics', async () => {
    const { wrapper } = await mountGallery({
      items: [item(1, true), { ...item(2), matchesSelectedPerson: true }],
    })
    expect(wrapper.findAll('a')[0]!.attributes('aria-label')).not.toContain('unassigned')
    expect(wrapper.findAll('a')[1]!.attributes('aria-label')).toBe(
      'Page page-2, selected person appears on this page',
    )
    expect(wrapper.findAll('a')[1]!.find('[data-slot=badge]').exists()).toBe(false)
    expect(wrapper.findAll('a')[1]!.attributes('aria-current')).toBeUndefined()
    await wrapper.setProps({ items: [], totalCount: 0 })
    expect(wrapper.get('[role=status]').text()).toBe('No matching pages.')
    wrapper.unmount()
  })

  it('uses one compact header with the document title, position and sidebar-person toggle', async () => {
    const { wrapper } = await mountGallery({
      documentName: 'Page strip review practice',
      pageNumber: 4,
      documentPageCount: 18,
      selectedPersonId: 'nora',
      selectedPersonName: 'Nora Page',
    })
    expect(wrapper.get('#document-pages-title').text()).toBe('Page strip review practice')
    expect(wrapper.text()).toContain('4/18')
    const toggle = wrapper.get('[aria-label="Nora Page only"]')
    expect(toggle.attributes('aria-pressed')).toBe('false')
    await toggle.trigger('click')
    expect(wrapper.emitted('update:personOnly')).toEqual([[true]])
    await wrapper.setProps({ personOnly: true, totalCount: 1 })
    expect(wrapper.text()).toContain('4/18')
    expect(wrapper.text()).not.toContain('This document has one registered page.')
    expect(wrapper.find('.active-filters').exists()).toBe(false)
    expect(wrapper.find('.search-filter-panel').exists()).toBe(false)
    await wrapper.setProps({ selectedPersonId: null })
    expect(
      wrapper
        .get('[aria-label="Select a person in the right panel to filter pages"]')
        .attributes('disabled'),
    ).toBeDefined()
    wrapper.unmount()
  })

  it('opens another page in the workspace, dropping filters and page selections', async () => {
    const { wrapper, router } = await mountGallery()
    await wrapper.findAll('a')[2]!.trigger('click')
    await flushPromises()
    expect(router.currentRoute.value.params.pageId).toBe('page-3')
    expect(router.currentRoute.value.query).toEqual({})
    wrapper.unmount()
  })

  it('keeps gallery keys away from the viewer shortcuts', async () => {
    const { wrapper } = await mountGallery()
    const listener = vi.fn()
    window.addEventListener('keydown', listener)
    await wrapper.findAll('a')[1]!.trigger('keydown', { key: 'ArrowRight' })
    window.removeEventListener('keydown', listener)
    expect(listener).not.toHaveBeenCalled()
    wrapper.unmount()
  })

  it('offers more pages and a retry for a failed page list', async () => {
    const { wrapper } = await mountGallery({ hasNextPage: true })
    await wrapper.get('button[aria-label="Expand pages"]').trigger('focus')
    await wrapper
      .findAll('button')
      .find((button) => button.text() === 'More pages')!
      .trigger('click')
    expect(wrapper.emitted('load-more')).toHaveLength(1)

    await wrapper.setProps({ error: true, hasNextPage: true })
    expect(wrapper.get('[role=alert]').text()).toContain('Could not load document pages.')
    expect(wrapper.findAll('button').map((button) => button.text())).toEqual([
      'Person only',
      'Not verified only',
      'With annotations',
      'Filters',
      '',
      'Retry pages',
    ])
    await wrapper
      .findAll('button')
      .find((button) => button.text() === 'Retry pages')!
      .trigger('click')
    expect(wrapper.emitted('retry')).toHaveLength(1)
    wrapper.unmount()
  })

  it('expands into a row-first grid while retaining current and person-match states', async () => {
    const { wrapper } = await mountGallery({
      selectedPersonId: 'nora',
      selectedPersonName: 'Nora Page',
      items: [item(1, true), { ...item(2), matchesSelectedPerson: true }, item(3)],
    })
    const strip = wrapper.get('[aria-label="Document pages strip"]').element as HTMLElement
    expect(strip.style.overflowX).toBe('scroll')
    const expand = wrapper.get('button[aria-label="Expand pages"]')
    expect(expand.attributes('aria-expanded')).toBe('false')
    expect(expand.attributes('aria-controls')).toBe('document-pages-list')
    await expand.trigger('click')
    expect(wrapper.emitted('update:expanded')).toEqual([[true]])
    await wrapper.setProps({ expanded: true })
    expect(wrapper.get('nav').attributes('data-expanded')).toBe('true')
    expect(wrapper.get('ol').classes()).toContain('grid')
    expect(wrapper.get('ol').classes()).not.toContain('w-max')
    expect(wrapper.findAll('ol a').map((link) => link.attributes('href'))).toEqual([
      '/libraries/preview-mzk/documents/doc/pages/page-1',
      '/libraries/preview-mzk/documents/doc/pages/page-2',
      '/libraries/preview-mzk/documents/doc/pages/page-3',
    ])
    expect(wrapper.get('a[aria-current="page"] [data-page-thumbnail]').classes()).toContain(
      'border-2',
    )
    expect(wrapper.get('[data-person-match="true"]').classes()).toContain('border-0')
    const grid = wrapper.get('[aria-label="Document pages grid"]')
    expect(grid.attributes('tabindex')).toBe('0')
    expect((grid.element as HTMLElement).style.overflowY).toBe('scroll')
    await wrapper.get('button[aria-label="Collapse pages"]').trigger('click')
    expect(wrapper.emitted('update:expanded')).toEqual([[true], [false]])
    await wrapper.setProps({ expanded: false })
    expect(wrapper.get('ol').classes()).toContain('w-max')
    const collapsed = wrapper.get('[aria-label="Document pages strip"]').element as HTMLElement
    expect(collapsed.style.overflowX).toBe('scroll')
    wrapper.unmount()
  })

  it('scrolls the collapsed strip sideways with a plain up/down wheel', async () => {
    const { wrapper } = await mountGallery()
    const viewport = wrapper.get('[aria-label="Document pages strip"]').element as HTMLElement
    Object.defineProperty(viewport, 'clientWidth', { configurable: true, value: 200 })
    Object.defineProperty(viewport, 'scrollWidth', { configurable: true, value: 600 })
    const wheel = (init: WheelEventInit) => {
      const event = new WheelEvent('wheel', { bubbles: true, cancelable: true, ...init })
      viewport.dispatchEvent(event)
      return event
    }

    expect(wheel({ deltaY: 120 }).defaultPrevented).toBe(true)
    expect(viewport.scrollLeft).toBe(120)
    expect(wheel({ deltaY: -3, deltaMode: WheelEvent.DOM_DELTA_LINE }).defaultPrevented).toBe(true)
    expect(viewport.scrollLeft).toBe(72)
    // Native horizontal and pinch-zoom input are left alone.
    expect(wheel({ deltaX: 50, deltaY: 10 }).defaultPrevented).toBe(false)
    expect(wheel({ deltaY: 50, ctrlKey: true }).defaultPrevented).toBe(false)
    expect(viewport.scrollLeft).toBe(72)
    // At the ends the wheel passes on to the page.
    viewport.scrollLeft = 0
    expect(wheel({ deltaY: -120 }).defaultPrevented).toBe(false)
    viewport.scrollLeft = 400
    expect(wheel({ deltaY: 120 }).defaultPrevented).toBe(false)

    await wrapper.setProps({ expanded: true })
    const grid = wrapper.get('[aria-label="Document pages grid"]').element
    const vertical = new WheelEvent('wheel', { bubbles: true, cancelable: true, deltaY: 120 })
    grid.dispatchEvent(vertical)
    expect(vertical.defaultPrevented).toBe(false)
    wrapper.unmount()
  })

  it('shows loading placeholders and announces a single-page document', async () => {
    const { wrapper } = await mountGallery({ items: [], totalCount: null, loading: true })
    expect(wrapper.text()).toContain('Loading document pages…')
    expect(wrapper.findAll('li[aria-hidden=true]')).toHaveLength(3)
    await wrapper.setProps({ items: [item(1, true)], totalCount: 1, loading: false })
    expect(wrapper.text()).toContain('1 registered pages')
    expect(wrapper.text()).toContain('This document has one registered page.')
    wrapper.unmount()
  })

  it.each([false, true])(
    'shows progress and verified badges with expanded=%s',
    async (expanded) => {
      const { wrapper } = await mountGallery({
        documentName: 'Verification in progress',
        documentPageCount: 3,
        verifiedPageCount: 1,
        expanded,
      })
      const title = wrapper.get('#document-pages-title')
      const ring = wrapper.get('[data-verification-progress]')
      expect(ring.element.nextElementSibling).toBe(title.element)
      expect(ring.text()).toBe('')
      expect(ring.attributes('aria-label')).toBe('1 of 3 pages verified')
      const links = wrapper.findAll('ol a')
      expect(links[2]!.attributes('aria-label')).toContain(', verified')
      expect(links[0]!.attributes('aria-label')).not.toContain('verified')
      expect(wrapper.findAll('[data-verification-badge]')).toHaveLength(1)
      const badge = links[2]!.get('[data-verification-badge]')
      // Above the page, not over it.
      expect(links[2]!.find('[data-page-thumbnail] [data-verification-badge]').exists()).toBe(false)
      expect(badge.text()).toBe('Verified')
      expect(badge.find('svg').exists()).toBe(true)
      const toggle = wrapper
        .findAll('button')
        .find((button) => button.text() === 'Not verified only')!
      expect(toggle.attributes('aria-pressed')).toBe('false')
      await toggle.trigger('click')
      expect(wrapper.emitted('update:notVerifiedOnly')).toEqual([[true]])
      wrapper.unmount()
    },
  )

  it('filters pages with annotations and counts active filters on the narrow menu', async () => {
    const { wrapper } = await mountGallery({ documentPageCount: null, totalCount: 1 })
    expect(wrapper.text()).toContain('This document has one registered page.')
    const menu = wrapper.get('[data-slot=page-filters-menu]')
    expect(menu.attributes('aria-label')).toBe('Filters')
    // Container queries pick one presentation: inline when wide, the menu otherwise.
    expect(menu.classes()).toContain('@[58rem]:hidden')
    const inline = wrapper.get('[data-slot=page-filters-inline]')
    expect(inline.classes()).toEqual(expect.arrayContaining(['hidden', '@[58rem]:contents']))
    const toggle = inline.findAll('button').find((button) => button.text() === 'With annotations')!
    expect(toggle.attributes('aria-pressed')).toBe('false')
    await toggle.trigger('click')
    expect(wrapper.emitted('update:annotatedOnly')).toEqual([[true]])
    await wrapper.setProps({ annotatedOnly: true, notVerifiedOnly: true, personOnly: true })
    // Person-only without a selected person narrows nothing, so it is not counted.
    expect(menu.attributes('aria-label')).toBe('Filters, 2 active')
    expect(menu.text()).toBe('Filters 2')
    // A filtered total says nothing about the size of the document.
    expect(wrapper.text()).not.toContain('This document has one registered page.')
    wrapper.unmount()
  })

  it('offers every filter in the menu and keeps it open while choosing', async () => {
    const { wrapper } = await mountGallery({
      selectedPersonId: 'nora',
      selectedPersonName: 'Nora Page',
      notVerifiedOnly: true,
    })
    const trigger = wrapper.get('[data-slot=page-filters-menu]')
    await trigger.trigger('keydown', { key: 'Enter' })
    await nextTick()
    const items = [...document.querySelectorAll<HTMLElement>('[role=menuitemcheckbox]')]
    expect(
      items.map((item) => [item.textContent?.trim(), item.getAttribute('aria-checked')]),
    ).toEqual([
      ['Nora Page only', 'false'],
      ['Not verified only', 'true'],
      ['With annotations', 'false'],
    ])
    items[2]!.click()
    items[0]!.click()
    await nextTick()
    expect(wrapper.emitted('update:annotatedOnly')).toEqual([[true]])
    expect(wrapper.emitted('update:personOnly')).toEqual([[true]])
    expect(document.querySelector('[role=menu]')).not.toBeNull()
    // Each option carries its icon in the menu and inline, hidden from the name.
    const inline = wrapper.get('[data-slot=page-filters-inline]').findAll('button')
    expect(inline).toHaveLength(3)
    for (const option of [...items, ...inline.map((button) => button.element)])
      expect(option.querySelectorAll('svg[aria-hidden=true]').length).toBeGreaterThan(0)
    wrapper.unmount()
  })
})
