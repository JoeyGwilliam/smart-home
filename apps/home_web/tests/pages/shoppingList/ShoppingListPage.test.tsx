import { QueryClient, QueryClientProvider } from '@tanstack/react-query'
import { render, screen, within } from '@testing-library/react'
import userEvent from '@testing-library/user-event'

import { ShoppingListPage } from '@/pages/shoppingList/ShoppingListPage'

const CHILLI_JSON = { id: 'chilli', name: 'Chilli', ingredients: ['Beans', 'Rice'], instructions: null, time_minutes: 45, picture_id: null, category: 'dinner' }

/**
 * Answers the recipes API with the given recipes, getting the basket with the given basket, every change to the basket
 * with an empty one, and the shopper with one that has never shopped.
 */
function stubApi({ recipesJson, basketJson, presetsJson = [] }: { recipesJson: object[]; basketJson: object; presetsJson?: object[] }) {
  const fetch = vi.fn().mockImplementation((url: string, request?: RequestInit) => {
    if (url === '/api/shopping/presets') return Promise.resolve(Response.json(presetsJson))
    if (url.startsWith('/api/shopping/presets/') && request?.method === 'POST') return Promise.resolve(Response.json({ lines: [], shopping_list: [] }))
    if (url.startsWith('/api/shopping/presets/')) return Promise.resolve(Response.json([]))
    if (url === '/api/shopping/preferences') return Promise.resolve(Response.json({ preferences: '' }))
    if (url.startsWith('/api/recipes')) return Promise.resolve(Response.json(recipesJson))
    if (url.startsWith('/api/shopper')) return Promise.resolve(Response.json({ state: 'idle', is_logged_in: false, login_failure: null, trip: null }))
    if (request?.method === 'GET') return Promise.resolve(Response.json(basketJson))
    return Promise.resolve(Response.json({ lines: [], shopping_list: [] }))
  })
  vi.stubGlobal('fetch', fetch)
  return fetch
}

function renderPage() {
  const queryClient = new QueryClient({ defaultOptions: { queries: { retry: false } } })
  render(
    <QueryClientProvider client={queryClient}>
      <ShoppingListPage />
    </QueryClientProvider>,
  )
  return userEvent.setup()
}

function findRequest(fetch: ReturnType<typeof stubApi>, method: string) {
  return fetch.mock.calls.find(([, request]) => request?.method === method)
}

afterEach(() => {
  vi.unstubAllGlobals()
})

test('adds one of the recipe with its ingredients when its tile is pressed', async () => {
  const fetch = stubApi({ recipesJson: [CHILLI_JSON], basketJson: { lines: [], shopping_list: [] } })
  const user = renderPage()

  await user.click(await screen.findByRole('button', { name: 'Add Chilli to the basket' }))

  const postRequest = findRequest(fetch, 'POST')
  expect(postRequest?.[0]).toBe('/api/shopping/basket/lines')
  expect(JSON.parse(postRequest?.[1].body)).toEqual({ name: 'Chilli', quantity: 1, recipe: { id: 'chilli', ingredients: ['Beans', 'Rice'] } })
})

test('lists recipes under their category, in the usual order of categories, when they have different ones', async () => {
  const porridgeJson = { ...CHILLI_JSON, id: 'porridge', name: 'Porridge', category: 'breakfast' }
  stubApi({ recipesJson: [CHILLI_JSON, porridgeJson], basketJson: { lines: [], shopping_list: [] } })
  renderPage()

  const breakfast = await screen.findByRole('region', { name: 'Breakfast recipes' })
  const dinner = screen.getByRole('region', { name: 'Dinner recipes' })

  expect(within(breakfast).getByRole('button', { name: 'Add Porridge to the basket' })).toBeInTheDocument()
  expect(within(dinner).getByRole('button', { name: 'Add Chilli to the basket' })).toBeInTheDocument()
  expect(breakfast.compareDocumentPosition(dinner) & Node.DOCUMENT_POSITION_FOLLOWING).toBeTruthy()
  expect(screen.queryByRole('region', { name: 'Lunch recipes' })).not.toBeInTheDocument()
})

test('shows how many of a recipe are in the basket when it is already there', async () => {
  stubApi({
    recipesJson: [CHILLI_JSON],
    basketJson: { lines: [{ id: 'line-1', name: 'Chilli', quantity: 3, recipe: { id: 'chilli', ingredients: ['Beans', 'Rice'] } }], shopping_list: [] },
  })

  renderPage()

  expect(await screen.findAllByLabelText('3 of Chilli')).toHaveLength(2)
})

test('sends the item to the basket when one of the person\'s own is added', async () => {
  const fetch = stubApi({ recipesJson: [], basketJson: { lines: [], shopping_list: [] } })
  const user = renderPage()

  await user.type(await screen.findByLabelText('Item to add'), 'Milk{Enter}')

  expect(JSON.parse(findRequest(fetch, 'POST')?.[1].body)).toEqual({ name: 'Milk', quantity: 1, recipe: null })
})

test('lowers the quantity of the line by one when its minus button is pressed', async () => {
  const fetch = stubApi({ recipesJson: [], basketJson: { lines: [{ id: 'line-1', name: 'Milk', quantity: 2, recipe: null }], shopping_list: [] } })
  const user = renderPage()

  await user.click(await screen.findByRole('button', { name: 'One fewer Milk' }))

  const patchRequest = findRequest(fetch, 'PATCH')
  expect(patchRequest?.[0]).toBe('/api/shopping/basket/lines/line-1')
  expect(JSON.parse(patchRequest?.[1].body)).toEqual({ quantity_change: -1 })
})

test('shows everything to buy and what it is for when the shopping list is opened', async () => {
  stubApi({
    recipesJson: [],
    basketJson: {
      lines: [{ id: 'line-1', name: 'Chilli', quantity: 2, recipe: { id: 'chilli', ingredients: ['Beans'] } }],
      shopping_list: [{ name: 'Beans', quantity: 2, needed_for: ['Chilli'] }],
    },
  })
  const user = renderPage()

  await user.click(await screen.findByRole('button', { name: 'Show what to buy (1 thing)' }))

  expect(screen.getByText('Beans')).toBeInTheDocument()
  expect(screen.getByText('for Chilli')).toBeInTheDocument()
})

test('empties the basket when emptying it is confirmed', async () => {
  const fetch = stubApi({ recipesJson: [], basketJson: { lines: [{ id: 'line-1', name: 'Milk', quantity: 1, recipe: null }], shopping_list: [] } })
  const user = renderPage()

  await user.click(await screen.findByRole('button', { name: 'Empty basket' }))
  await user.click(screen.getByRole('button', { name: 'Empty it' }))

  expect(fetch).toHaveBeenCalledWith('/api/shopping/basket/lines', expect.objectContaining({ method: 'DELETE' }))
})

test('explains the problem when the shopping API cannot be reached', async () => {
  vi.stubGlobal('fetch', vi.fn().mockImplementation((url: string) =>
    url.startsWith('/api/recipes') ? Promise.resolve(Response.json([])) : Promise.reject(new TypeError('Failed to fetch')),
  ))

  renderPage()

  expect(await screen.findByRole('heading', { name: "Can't reach your basket" })).toBeInTheDocument()
})

const WEEKLY_SHOP_JSON = { id: 'preset-1', name: 'Weekly shop', lines: [{ name: 'Milk', quantity: 2, recipe: null }] }
const MILK_BASKET_JSON = { lines: [{ id: 'line-1', name: 'Milk', quantity: 2, recipe: null }], shopping_list: [] }

test('saves the basket under the name that was typed when Save is pressed', async () => {
  const fetch = stubApi({ recipesJson: [], basketJson: MILK_BASKET_JSON })
  const user = renderPage()

  await user.type(await screen.findByLabelText('Preset name'), 'Weekly shop')
  await user.click(screen.getByRole('button', { name: 'Save' }))

  const postRequest = fetch.mock.calls.find(([url, request]) => url === '/api/shopping/presets' && request?.method === 'POST')
  expect(JSON.parse(postRequest![1].body)).toEqual({ name: 'Weekly shop' })
})

test('cannot save a preset when the basket is empty', async () => {
  stubApi({ recipesJson: [], basketJson: { lines: [], shopping_list: [] } })
  const user = renderPage()

  await user.type(await screen.findByLabelText('Preset name'), 'Weekly shop')

  expect(screen.getByRole('button', { name: 'Save' })).toBeDisabled()
})

test('lists the saved presets with how many things each holds', async () => {
  stubApi({ recipesJson: [], basketJson: MILK_BASKET_JSON, presetsJson: [WEEKLY_SHOP_JSON] })
  renderPage()

  const presets = await screen.findByRole('list', { name: 'Saved presets' })

  expect(presets).toHaveTextContent('Weekly shop')
  expect(presets).toHaveTextContent('1 thing')
})

test('adds the preset to the basket when its Add button is pressed', async () => {
  const fetch = stubApi({ recipesJson: [], basketJson: MILK_BASKET_JSON, presetsJson: [WEEKLY_SHOP_JSON] })
  const user = renderPage()

  await user.click(await screen.findByRole('button', { name: 'Add Weekly shop to the basket' }))

  const postRequest = fetch.mock.calls.find(([url]) => url === '/api/shopping/presets/preset-1/load')
  expect(postRequest?.[1].method).toBe('POST')
})

test('deletes the preset when its delete button is pressed', async () => {
  const fetch = stubApi({ recipesJson: [], basketJson: MILK_BASKET_JSON, presetsJson: [WEEKLY_SHOP_JSON] })
  const user = renderPage()

  await user.click(await screen.findByRole('button', { name: 'Delete Weekly shop' }))

  const deleteRequest = fetch.mock.calls.find(([url, request]) => url === '/api/shopping/presets/preset-1' && request?.method === 'DELETE')
  expect(deleteRequest).toBeDefined()
})
