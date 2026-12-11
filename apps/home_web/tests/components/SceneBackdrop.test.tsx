import { QueryClient, QueryClientProvider } from '@tanstack/react-query'
import { render } from '@testing-library/react'

import { SceneBackdrop } from '@/components/SceneBackdrop'
import { createPlacement } from '@/scenes/editScene'

/** Draws a backdrop with one of the site's own pictures over the whole screen, and gives the drawing of it. */
function renderOverWholeScreen(pictureId: string) {
  vi.stubGlobal('fetch', vi.fn().mockResolvedValue(Response.json({})))
  const placement = createPlacement({ id: 'filling', pictureId, anchor: 'top', y: 0, spread: 'screen' })
  const { container } = render(
    <QueryClientProvider client={new QueryClient()}>
      <SceneBackdrop look={{ timeOfDay: 'day', weather: 'clear' }} layers={[{ id: 'layer', design: { name: 'Layer', placements: [placement] } }]} moonPhase={0} className="" />
    </QueryClientProvider>,
  )
  return container.querySelector('svg')!
}

afterEach(() => vi.unstubAllGlobals())

test('test_pixels_are_not_distorted_when_a_drawing_fills_the_screen', () => {
  const drawing = renderOverWholeScreen('cow')

  expect(drawing).not.toHaveAttribute('preserveAspectRatio')
})

test('test_picture_is_stretched_to_fit_when_it_is_only_level_bands', () => {
  const drawing = renderOverWholeScreen('sky')

  expect(drawing).toHaveAttribute('preserveAspectRatio', 'none')
})
