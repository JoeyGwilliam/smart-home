import { generateOrder, getShopperStatus, logInToMorrisons, stopGeneratingOrder } from '@/shopper/shopperApi'

afterEach(() => {
  vi.unstubAllGlobals()
})

test('converts the status from the API format, with amounts as numbers of pounds, when getting it', async () => {
  vi.stubGlobal('fetch', vi.fn().mockResolvedValue(Response.json({
    state: 'idle',
    is_logged_in: true,
    login_failure: null,
    trip: {
      shopping_list: [{ name: 'Milk', quantity: 1, needed_for: [] }],
      model: 'sonnet',
      effort: 'medium',
      events: [{ kind: 'activity', text: 'Searching for milk' }],
      draft_order: {
        summary: 'All found.',
        item_choices: [{ item: 'Milk', products: ['1 × Morrisons Milk 2L'], note: 'Cheapest.' }],
        delivery_slot: 'Friday 20 November, 10:00 to 11:00, £3.50',
        trolley: {
          lines: [{ name: 'Morrisons Milk 2L', quantity: 1, price: '1.55', offer: null }],
          total: '1.55',
          savings: '0',
          shortfall_to_minimum_spend: '23.45',
        },
      },
    },
  })))

  const status = await getShopperStatus()

  expect(status).toEqual({
    state: 'idle',
    isLoggedIn: true,
    loginFailure: null,
    trip: {
      shoppingList: [{ name: 'Milk', quantity: 1, neededFor: [] }],
      model: 'sonnet',
      effort: 'medium',
      events: [{ kind: 'activity', text: 'Searching for milk' }],
      draftOrder: {
        summary: 'All found.',
        itemChoices: [{ item: 'Milk', products: ['1 × Morrisons Milk 2L'], note: 'Cheapest.' }],
        deliverySlot: 'Friday 20 November, 10:00 to 11:00, £3.50',
        trolley: {
          lines: [{ name: 'Morrisons Milk 2L', quantity: 1, price: 1.55, offer: null }],
          total: 1.55,
          savings: 0,
          shortfallToMinimumSpend: 23.45,
        },
      },
    },
  })
})

test('posts the chosen model, effort, preferences and number of past orders when generating an order', async () => {
  const fetch = vi.fn().mockResolvedValue(Response.json(null, { status: 202 }))
  vi.stubGlobal('fetch', fetch)

  await generateOrder({
    model: 'opus',
    effort: 'high',
    preferences: 'Organic milk',
    pastOrderCount: 10,
    startsFromCurrentTrolley: true,
    deliveryWindow: null,
  })

  const [url, request] = fetch.mock.calls[0]
  expect(url).toBe('/api/shopper/trip')
  expect(request.method).toBe('POST')
  expect(JSON.parse(request.body)).toEqual({
    model: 'opus',
    effort: 'high',
    preferences: 'Organic milk',
    past_order_count: 10,
    starts_from_current_trolley: true,
  })
})

test('posts the delivery times when generating an order that is to book a slot', async () => {
  const fetch = vi.fn().mockResolvedValue(Response.json(null, { status: 202 }))
  vi.stubGlobal('fetch', fetch)

  await generateOrder({
    model: 'sonnet',
    effort: 'medium',
    preferences: '',
    pastOrderCount: 5,
    startsFromCurrentTrolley: false,
    deliveryWindow: { from: '2026-11-20T10:00', until: '2026-11-20T14:00' },
  })

  expect(JSON.parse(fetch.mock.calls[0][1].body)).toMatchObject({
    deliver_from: '2026-11-20T10:00',
    deliver_until: '2026-11-20T14:00',
  })
})

test('posts no delivery times when generating an order that is to book no slot', async () => {
  const fetch = vi.fn().mockResolvedValue(Response.json(null, { status: 202 }))
  vi.stubGlobal('fetch', fetch)

  await generateOrder({
    model: 'sonnet',
    effort: 'medium',
    preferences: '',
    pastOrderCount: 5,
    startsFromCurrentTrolley: false,
    deliveryWindow: null,
  })

  expect(JSON.parse(fetch.mock.calls[0][1].body)).not.toHaveProperty('deliver_from')
})

test('posts to the stop address when stopping an order being generated', async () => {
  const fetch = vi.fn().mockResolvedValue(new Response(null, { status: 204 }))
  vi.stubGlobal('fetch', fetch)

  await stopGeneratingOrder()

  expect(fetch).toHaveBeenCalledWith('/api/shopper/trip/stop', expect.objectContaining({ method: 'POST' }))
})

test('posts to the log-in address when logging in to Morrisons', async () => {
  const fetch = vi.fn().mockResolvedValue(Response.json(null, { status: 202 }))
  vi.stubGlobal('fetch', fetch)

  await logInToMorrisons()

  expect(fetch).toHaveBeenCalledWith('/api/shopper/account/log-in', expect.objectContaining({ method: 'POST' }))
})
