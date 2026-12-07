import { flushPromises, mount, RouterLinkStub } from '@vue/test-utils'
import { h } from 'vue'
import { describe, expect, it, vi } from 'vitest'
import ScanPeoplePanel from '@/components/custom/ScanPeoplePanel.vue'
import SelectedFaceItem from '@/components/custom/SelectedFaceItem.vue'
import type { Face } from '@/viewmodels/document-workspace.types'
import type { SimilarPersonCandidate } from '@/viewmodels/similar-people.types'

vi.mock('@/composables/object-url', () => ({ useObjectUrl: () => ({ value: '' }) }))
vi.mock('@/query/faces', () => ({
  useFaceAlignedCropQuery: () => ({ data: { value: undefined }, isPending: { value: false } }),
}))

const face: Face = {
  id: 'face',
  personId: 'person',
  name: 'Lina',
  embeddingModel: 'model',
  confidence: 99,
  status: 'assigned',
  position: { left: 10, top: 10, width: 20, height: 20 },
  portrait: '',
  portraitLoading: false,
  linkState: 'manual',
}
const stubs = { RouterLink: RouterLinkStub, IdentityFacePreview: true, LoadableImage: true }
const labels = (wrapper: ReturnType<typeof mount>) =>
  wrapper.findAll('button[aria-label]').map((button) => button.attributes('aria-label')!)

describe('selected face card (#103)', () => {
  it('orders actions and keeps Search apart from Link/Reassign', async () => {
    const wrapper = mount(SelectedFaceItem, {
      props: { face, canDelete: true },
      // The page passes the inline Verify control through this slot.
      slots: { actions: () => h('button', { 'aria-label': 'Verify this link' }) },
      global: { stubs },
    })
    expect(labels(wrapper)).toEqual([
      'Search people by this face',
      'Reassign to another profile',
      'Create and assign a new profile',
      'Unassign current profile',
      'Verify this link',
      'Delete detection',
      'Close',
    ])
    await wrapper.get('[aria-label="Search people by this face"]').trigger('click')
    await wrapper.get('[aria-label="Reassign to another profile"]').trigger('click')
    expect(wrapper.emitted('searchFace')).toHaveLength(1)
    expect(wrapper.emitted('findProfile')).toHaveLength(1)
  })

  it('is compact: face with a gallery button, state, and left-aligned actions', () => {
    const wrapper = mount(SelectedFaceItem, {
      props: {
        face: { ...face, shortDescription: 'Synthetic archivist', wikidataId: 'Q1' },
        canDelete: true,
      },
      global: { stubs },
    })
    const preview = wrapper.getComponent({ name: 'IdentityFacePreview' })
    expect(preview.props()).toEqual({ personId: 'person', name: 'Lina' })
    // The gallery button sits over the thumbnail, beside the name and state.
    expect(wrapper.get('[data-slot="item-media"]').element.contains(preview.element)).toBe(true)
    expect(wrapper.text()).toContain('Lina')
    expect(wrapper.text()).not.toContain('Synthetic archivist')
    expect(wrapper.text()).not.toContain('Wikidata')
    const actions = wrapper.get('[aria-label="Search people by this face"]').element.closest('div')!
    expect(actions.className).toContain('justify-start')
    expect(actions.className).not.toContain('ml-auto')
  })

  it('states an unassigned face truthfully and respects permissions', async () => {
    const wrapper = mount(SelectedFaceItem, {
      props: {
        face: { ...face, personId: null, linkState: null, embeddingModel: undefined },
        canAnnotate: false,
      },
      slots: { actions: () => h('button', { 'aria-label': 'Verify this link' }) },
      global: { stubs },
    })
    expect(wrapper.text()).toContain('Unassigned face')
    // The assignment-state badge states it; no person info is repeated.
    expect(wrapper.get('[data-face-status-badge]').text()).toBe('Unassigned')
    // Browsing keeps Search; it needs a face embedding.
    expect(labels(wrapper)).toEqual(['Search people by this face', 'Close'])
    expect(
      wrapper.get('[aria-label="Search people by this face"]').attributes('disabled'),
    ).toBeDefined()
    await wrapper.setProps({ canAnnotate: true })
    expect(labels(wrapper)).toContain('Link to an existing profile')
  })
})

describe('People panel (#103)', () => {
  const candidate: SimilarPersonCandidate = {
    id: 'ada',
    name: 'Ada',
    nerMentions: 0,
    detections: 0,
    source: 'database',
  }
  function panel(props: Record<string, unknown> = {}) {
    return mount(ScanPeoplePanel, {
      props: {
        people: [candidate],
        scored: false,
        loading: false,
        totalCount: 1,
        hasNextPage: false,
        isFetching: false,
        searchFaceId: null,
        selectedFace: null,
        viewedPersonId: null,
        text: '',
        scope: 'all',
        order: 'context',
        loadMore: vi.fn(() => Promise.resolve()),
        retry: vi.fn(),
        ...props,
      },
      global: { stubs: { ...stubs, SimilarPersonItem: false } },
    })
  }

  it('stacks Search, a one-line field, attachments, then options and the count', async () => {
    const wrapper = panel({ searchFaceId: 'face-a', scored: true, order: 'relevance' })
    const form = wrapper.get('form[role="search"]')
    expect(form.get('#people-search-title').text()).toBe('Search')
    // The bordered field holds only the text and the search button at its end.
    const group = form.get('[data-slot="input-group"]')
    expect(group.findAll('input')).toHaveLength(1)
    expect(group.find('textarea').exists()).toBe(false)
    expect(group.findAll('button').map((button) => button.text())).toEqual(['Search'])
    expect(group.find('[data-align="inline-end"] button[type="submit"]').exists()).toBe(true)
    // Below it: attachments, then the scope and model with the count at the end.
    const context = form.get('[aria-label="Search context"]')
    const options = form.get('[aria-label="Search options"]')
    const order = [group, context, options].map((part) =>
      [...form.element.children].indexOf(part.element as Element),
    )
    expect(order).toEqual([...order].sort((left, right) => left - right))
    expect(context.find('[data-search-face][data-face-id="face-a"]').exists()).toBe(true)
    expect(context.get('button').attributes('aria-label')).toBe('Add search context')
    expect(options.get('[aria-label="Scope: All people"]').text()).toBe('All people')
    expect(options.element.lastElementChild!.textContent).toBe('1 result')
    await context.get('[aria-label="Remove search face"]').trigger('click')
    expect(wrapper.emitted('removeFace')).toHaveLength(1)
    // Titles share the grouped-name heading style.
    const results = wrapper.get('#people-results-title')
    expect(results.text()).toBe('Results')
    expect(form.get('#people-search-title').classes()).toEqual(results.classes())
    expect(results.classes()).toEqual(['font-heading', 'text-lg', 'font-normal'])
    const sort = wrapper.findComponent({ name: 'SortSelect' })
    expect(form.findComponent({ name: 'SortSelect' }).exists()).toBe(false)
    expect(sort.props('strategies')).toContainEqual(
      expect.objectContaining({ value: 'relevance', label: 'Similarity' }),
    )
    await wrapper.setProps({ scored: false, order: 'context' })
    expect(sort.props('strategies').map((option: { value: string }) => option.value)).toEqual([
      'context',
      'name',
      'last_touched_at',
    ])
  })

  it("offers the attached face's embedding models after the scope", async () => {
    const wrapper = panel()
    expect(wrapper.find('[aria-label^="Face model:"]').exists()).toBe(false)
    await wrapper.setProps({
      searchFaceId: 'face-a',
      faceModels: ['model-a', 'model-b'],
      faceModel: 'model-b',
    })
    const options = wrapper.get('[aria-label="Search options"]')
    expect(options.get('[aria-label="Face model: model-b"]').text()).toBe('model-b')
    const labels = options.findAll('button[aria-label]').map((b) => b.attributes('aria-label'))
    expect(labels).toEqual(['Scope: All people', 'Face model: model-b'])
  })

  it('clears typed text at once and keeps attachments (#205)', async () => {
    const wrapper = panel({ text: 'Ada', searchTexts: ['Lina'], scored: true })
    const group = wrapper.get('[data-slot="input-group"]')
    expect(group.findAll('button').map((button) => button.text())).toEqual(['', 'Search'])
    await group.get('[aria-label="Clear search"]').trigger('click')
    expect(wrapper.emitted('update:text')).toEqual([['']])
    expect(wrapper.emitted('removeText')).toBeUndefined()
    expect(wrapper.emitted('clearAttachments')).toBeUndefined()
    await wrapper.setProps({ text: '' })
    expect(group.find('[aria-label="Clear search"]').exists()).toBe(false)
  })

  it('lists attached mention texts with their own and a shared remove action (#205)', async () => {
    const wrapper = panel({ searchTexts: ['Ada'], scored: true })
    const context = wrapper.get('[aria-label="Search context"]')
    expect(context.findAll('[data-search-text]').map((chip) => chip.text())).toEqual(['Ada'])
    // A single attachment needs no shared action.
    expect(context.text()).not.toContain('Remove all')
    await wrapper.setProps({ searchTexts: ['Ada', 'Lina Archivist'] })
    expect(context.findAll('[data-search-text]').map((chip) => chip.text())).toEqual([
      'Ada',
      'Lina Archivist',
    ])
    await context.get('[aria-label="Remove mention text Lina Archivist"]').trigger('click')
    expect(wrapper.emitted('removeText')).toEqual([['Lina Archivist']])
    const all = context.findAll('button').find((button) => button.text() === 'Remove all')!
    await all.trigger('click')
    expect(wrapper.emitted('clearAttachments')).toHaveLength(1)
    // A face and one text are two attachments.
    await wrapper.setProps({ searchTexts: ['Ada'], searchFaceId: 'face-a' })
    expect(context.text()).toContain('Remove all')
  })

  it('offers selected mentions only while one of their texts is not attached (#205)', async () => {
    const wrapper = panel({
      selectedMentions: [
        { entityId: null, text: ' Ada ' },
        { entityId: null, text: 'Lina' },
      ],
      searchTexts: ['Ada'],
    })
    async function mentionsItem() {
      await wrapper.get('[aria-label="Add search context"]').trigger('keydown', { key: 'Enter' })
      await flushPromises()
      return [...document.querySelectorAll<HTMLElement>('[role="menuitem"]')].find((item) =>
        item.textContent?.includes('Selected mentions'),
      )!
    }
    let item = await mentionsItem()
    expect(item.hasAttribute('data-disabled')).toBe(false)
    item.click()
    await flushPromises()
    expect(wrapper.emitted('attachSelectedMentions')).toHaveLength(1)
    // Once every selected text is attached, there is nothing left to add.
    await wrapper.setProps({ searchTexts: ['Ada', 'Lina'] })
    item = await mentionsItem()
    expect(item.hasAttribute('data-disabled')).toBe(true)
    wrapper.unmount()
  })

  it('keeps the attachment row without context, and wraps its tags (#205)', () => {
    const wrapper = panel()
    const context = wrapper.get('[aria-label="Search context"]')
    expect(context.classes()).toEqual(expect.arrayContaining(['min-h-8', 'flex-wrap']))
    expect(context.classes()).not.toContain('overflow-x-auto')
    expect(context.find('[data-search-face]').exists()).toBe(false)
    expect(context.find('[aria-label="Add search context"]').exists()).toBe(true)
  })

  it('shows attachments as outline tags and keeps focus in the row on removal (#205)', async () => {
    const wrapper = panel({ searchFaceId: 'face-a', searchTexts: ['Ada', 'Lina'], scored: true })
    document.body.append(wrapper.element)
    const context = wrapper.get('[aria-label="Search context"]')
    const tags = context.findAll('[data-search-attachment]')
    expect(tags.map((tag) => tag.element.tagName)).toEqual(['SMALL', 'SMALL', 'SMALL'])
    expect(tags.map((tag) => tag.attributes('data-slot'))).toEqual(['badge', 'badge', 'badge'])
    const remove = context.get('[aria-label="Remove mention text Ada"]')
    expect(remove.classes()).toContain('rounded-full')
    ;(remove.element as HTMLElement).focus()
    await remove.trigger('click')
    expect(wrapper.emitted('removeText')).toEqual([['Ada']])
    // The parent drops the text; the tag that takes its place gets focus.
    await wrapper.setProps({ searchTexts: ['Lina'] })
    expect(document.activeElement?.getAttribute('aria-label')).toBe('Remove mention text Lina')
    // Removing the last tag falls back to the tag before it.
    await context.get('[aria-label="Remove mention text Lina"]').trigger('click')
    await wrapper.setProps({ searchTexts: [] })
    expect(document.activeElement?.getAttribute('aria-label')).toBe('Remove search face')
    // Remove all leaves only the add button.
    await wrapper.setProps({ searchTexts: ['Ada'] })
    const all = context.findAll('button').find((button) => button.text() === 'Remove all')!
    await all.trigger('click')
    await wrapper.setProps({ searchFaceId: null, searchTexts: [] })
    expect(document.activeElement?.getAttribute('aria-label')).toBe('Add search context')
    wrapper.unmount()
  })

  it('reveals a newly previewed person once, not again as more results load', async () => {
    const scrolled: string[] = []
    const original = HTMLElement.prototype.scrollIntoView
    HTMLElement.prototype.scrollIntoView = function (this: HTMLElement) {
      scrolled.push(this.textContent ?? '')
    }
    try {
      const wrapper = panel({ viewedPersonId: 'ada' })
      await flushPromises()
      expect(scrolled).toHaveLength(1)
      const more = (id: string) => ({ ...candidate, id, name: id })
      await wrapper.setProps({ people: [candidate, more('b1'), more('b2')] })
      await flushPromises()
      await wrapper.setProps({ people: [candidate, more('b1'), more('b2'), more('b3')] })
      await flushPromises()
      expect(scrolled).toHaveLength(1)
      // Previewing someone else reveals them, once loaded.
      await wrapper.setProps({ viewedPersonId: 'b4' })
      await flushPromises()
      expect(scrolled).toHaveLength(1)
      await wrapper.setProps({ people: [candidate, more('b1'), more('b4')] })
      await flushPromises()
      expect(scrolled).toHaveLength(2)
    } finally {
      HTMLElement.prototype.scrollIntoView = original
    }
  })

  it('applies name text after a typing pause, or at once on Enter or Search', async () => {
    vi.useFakeTimers()
    try {
      const wrapper = panel({ text: 'Ada' })
      const field = wrapper.get('input[aria-label="Search people"]')
      const submit = wrapper.get('button[type="submit"]')
      expect(submit.text()).toBe('Search')
      expect(submit.attributes('disabled')).toBeDefined()
      await field.setValue('Nov')
      await field.setValue('Novak')
      vi.advanceTimersByTime(299)
      expect(wrapper.emitted('update:text')).toBeUndefined()
      // One search after the pause, with the latest text.
      vi.advanceTimersByTime(1)
      expect(wrapper.emitted('update:text')).toEqual([['Novak']])
      await wrapper.setProps({ text: 'Novak' })
      // Enter in the one-line field submits its form.
      await field.setValue(' Lina ')
      await wrapper.get('form').trigger('submit')
      expect(wrapper.emitted('update:text')).toEqual([['Novak'], ['Lina']])
      await wrapper.setProps({ text: 'Lina' })
      await field.setValue('Ida')
      await wrapper.get('form').trigger('submit')
      expect(wrapper.emitted('update:text')).toEqual([['Novak'], ['Lina'], ['Ida']])
      // The pending pause finds nothing left to apply.
      await wrapper.setProps({ text: 'Ida' })
      vi.advanceTimersByTime(300)
      expect(wrapper.emitted('update:text')).toHaveLength(3)
      // A restored or cleared applied text replaces the draft.
      await wrapper.setProps({ text: '' })
      expect((field.element as HTMLInputElement).value).toBe('')
    } finally {
      vi.useRealTimers()
    }
  })

  it('shows one Page context tag below the portrait rather than redundant containing scopes', () => {
    const wrapper = panel({
      people: [
        {
          ...candidate,
          source: 'page',
          matchSources: [{ type: 'scan-text' }, { type: 'scan-face' }, { type: 'in-document' }],
        },
      ],
    })
    const media = wrapper.get('[data-slot="item-media"]')
    expect(media.get('[data-source="page"]').text()).toBe('Page')
    expect(media.findAll('[data-source]')).toHaveLength(1)
    expect(media.get('[data-source="page"]').attributes('aria-label')).toBe('Evidence on this page')
    expect(wrapper.find('[aria-label="Match sources"]').exists()).toBe(false)
    expect(wrapper.find('[aria-label="Similarity scores"]').exists()).toBe(false)
  })

  it.each([
    ['page', 'Page'],
    ['document', 'Document'],
    ['database', 'DB'],
    ['unknown', 'Unknown'],
  ] as const)('renders the %s source with text and separate face/text scores', (source, label) => {
    const wrapper = panel({
      people: [
        {
          ...candidate,
          source,
          matchSources: [
            { type: 'text-search', score: 80 },
            { type: 'face-match', distance: 0.15 },
          ],
        },
      ],
    })
    const media = wrapper.get('[data-slot="item-media"]')
    expect(media.get(`[data-source="${source}"]`).text()).toBe(label)
    expect(media.get('[aria-label="Similarity scores"]').text()).toContain('80')
    expect(media.get('[aria-label="Face similarity 85%"]').text()).toBe('85%')
    expect(media.get('[aria-label="Text search score 80"]').text()).toBe('80')
    expect(wrapper.find('[aria-label*="cosine distance"]').exists()).toBe(false)
  })

  it('shows more faces from the same gallery button over the result portrait', () => {
    const wrapper = panel()
    const media = wrapper.get('[data-slot="item-media"]')
    expect(media.findComponent({ name: 'IdentityFacePreview' }).props()).toEqual({
      personId: 'ada',
      name: 'Ada',
    })
    // No separate labelled button remains in the card footer.
    expect(wrapper.findAllComponents({ name: 'IdentityFacePreview' })).toHaveLength(1)
    // With nothing to link or assign, the card has no empty footer.
    expect(wrapper.find('[data-slot="item-footer"]').exists()).toBe(false)
  })

  it('hides the gallery button for a person without linked faces', () => {
    const wrapper = panel({
      people: [
        { ...candidate, id: 'tomas', name: 'Tomas', linkedFaces: 0 },
        { ...candidate, id: 'hana', name: 'Hana', linkedFaces: 2 },
      ],
    })
    expect(wrapper.find('[aria-label="View faces of Tomas"]').exists()).toBe(false)
    expect(wrapper.findAllComponents({ name: 'IdentityFacePreview' })).toHaveLength(1)
    expect(wrapper.findComponent({ name: 'IdentityFacePreview' }).props('name')).toBe('Hana')
  })

  it('shows All people and locks the scope while searching', async () => {
    const wrapper = panel({ scope: 'document', scored: false })
    const scope = () => wrapper.get('button[aria-label^="Scope:"]')
    expect(scope().attributes('disabled')).toBeUndefined()
    await wrapper.setProps({ scored: true, scope: 'all' })
    expect(scope().attributes('aria-label')).toBe('Scope: All people')
    expect(scope().attributes('disabled')).toBeDefined()
  })

  it('assigns only a selected face, separately from preview', async () => {
    const wrapper = panel({ canAssign: true })
    const faceButton = () => wrapper.get('button[aria-label*="ace "][aria-label$=" to Ada"]')
    // Without a selected face its button stays, greyed out.
    expect(faceButton().attributes('disabled')).toBeDefined()
    await wrapper.setProps({ selectedFace: { ...face, personId: null } })
    await wrapper.get('button[aria-label="Preview Ada on this page"]').trigger('click')
    expect(wrapper.emitted('preview')).toHaveLength(1)
    expect(wrapper.emitted('assign')).toBeUndefined()
    await wrapper.get('button[aria-label="Assign face to Ada"]').trigger('click')
    expect(wrapper.emitted('assign')).toHaveLength(1)
    expect(wrapper.emitted('assignMentions')).toBeUndefined()
  })

  it('assigns selected mentions and the face with separate buttons (#176)', async () => {
    const wrapper = panel({ canAssign: true })
    const mentions = () => wrapper.get('button[aria-label*="ention"]')
    const faceButton = () => wrapper.get('button[aria-label*="ace "][aria-label$=" to Ada"]')
    expect(mentions().attributes('aria-label')).toBe('Assign mentions to Ada')
    expect(mentions().attributes('disabled')).toBeDefined()
    expect(faceButton().attributes('disabled')).toBeDefined()

    await wrapper.setProps({
      selectedMentions: [{ entityId: null }, { entityId: 'ada' }, { entityId: 'x' }],
    })
    expect(mentions().attributes('aria-label')).toBe('Assign 3 mentions to Ada')
    expect(mentions().text()).toBe('Assign to mentions')
    expect(faceButton().attributes('disabled')).toBeDefined()
    await mentions().trigger('click')
    expect(wrapper.emitted('assignMentions')).toEqual([[expect.objectContaining({ id: 'ada' })]])
    expect(wrapper.emitted('assign')).toBeUndefined()

    // Each target shows its own Assigned state.
    await wrapper.setProps({
      selectedMentions: [{ entityId: 'ada' }],
      selectedFace: { ...face, personId: 'other' },
    })
    expect(mentions().attributes('aria-label')).toBe('Mentions assigned to Ada')
    expect(mentions().attributes('aria-pressed')).toBe('true')
    expect(mentions().attributes('disabled')).toBeDefined()
    expect(faceButton().attributes('aria-label')).toBe('Reassign face to Ada')
    expect(faceButton().attributes('disabled')).toBeUndefined()
    await wrapper.setProps({ selectedFace: { ...face, personId: 'ada' } })
    expect(faceButton().attributes('aria-label')).toBe('Face assigned to Ada')
    expect(faceButton().attributes('disabled')).toBeDefined()
    // Pending work disables both.
    await wrapper.setProps({ selectedMentions: [{ entityId: null }], assignmentPending: true })
    expect(mentions().attributes('disabled')).toBeDefined()
  })

  it('offers no assignment without annotate permission', () => {
    const wrapper = panel({ selectedMentions: [{ entityId: null }], selectedFace: face })
    expect(wrapper.find('button[aria-label*="to Ada"]').exists()).toBe(false)
  })
})
