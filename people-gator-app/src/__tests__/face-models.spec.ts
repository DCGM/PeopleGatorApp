import { describe, expect, it } from 'vitest'

import { DEFAULT_FACE_MODEL, defaultFaceModel } from '@/lib/face-models'

describe('default face model', () => {
  it('is the model PeopleGator sends', () => {
    expect(DEFAULT_FACE_MODEL).toBe('gaunernst/vit_small_patch8_gap_112.cosface_ms1mv3')
  })

  it('prefers the default when it is registered', () => {
    expect(
      defaultFaceModel(['a-model', 'vit_small_patch8_gap_112.cosface_ms1mv3', DEFAULT_FACE_MODEL]),
    ).toBe(DEFAULT_FACE_MODEL)
  })

  it('falls back to the first registered model', () => {
    expect(defaultFaceModel(['a-model', 'vit_small_patch8_gap_112.cosface_ms1mv3'])).toBe('a-model')
    expect(defaultFaceModel([])).toBe('')
  })
})
