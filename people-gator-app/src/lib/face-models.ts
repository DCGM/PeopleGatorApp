/** The face model PeopleGator stores vectors under; the API default too (#215). */
export const DEFAULT_FACE_MODEL = 'gaunernst/vit_small_patch8_gap_112.cosface_ms1mv3'

/** Prefer the default model when registered, else the first registered one. */
export function defaultFaceModel(models: readonly string[]): string {
  return models.includes(DEFAULT_FACE_MODEL) ? DEFAULT_FACE_MODEL : (models[0] ?? '')
}
