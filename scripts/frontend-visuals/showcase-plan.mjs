// A fallback is a different recorded action, not a retry for a bad capture.
// Only a source-proven absence in both themes permits the alternate scene.
export function resolveScenes(scenes, coverage) {
  const complete = id => ['dark', 'light'].map(theme => {
    const rows = coverage.filter(row => row.id === id && row.theme === theme)
    if (rows.length !== 1) throw new Error('Missing or ambiguous showcase coverage: ' + id)
    return rows[0]
  })
  const captured = row => row.status === 'captured' && row.required === true
  return scenes.map(({ when_unavailable: alternate, ...scene }) => {
    const rows = complete(scene.scenario)
    if (rows.every(captured)) return scene
    if (alternate && rows.every(row => row.status === 'skipped' && row.required === false && row.availability === 'unavailable')
      && complete(alternate.scenario).every(captured)) {
      return { ...alternate, id: scene.id, duration_seconds: scene.duration_seconds }
    }
    throw new Error('Showcase needs complete, source-supported captures: ' + scene.scenario)
  })
}
