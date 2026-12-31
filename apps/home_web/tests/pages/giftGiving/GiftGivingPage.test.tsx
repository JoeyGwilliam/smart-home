import { render, screen, within } from '@testing-library/react'
import userEvent from '@testing-library/user-event'

import { GiftGivingPage } from '@/pages/giftGiving/GiftGivingPage'

afterEach(() => {
  localStorage.clear()
  vi.useRealTimers()
})

async function unlockWith(user: ReturnType<typeof userEvent.setup>, password: string) {
  await user.type(screen.getByLabelText('Password'), password)
  await user.click(screen.getByRole('button', { name: 'Unlock' }))
}

test('opens a person with their likes and dislikes, and shows gift ideas for a like', async () => {
  const user = userEvent.setup()
  render(<GiftGivingPage />)
  await unlockWith(user, '2307')

  await user.click(screen.getByRole('button', { name: /Anna Bonomi/ }))
  const dialog = screen.getByRole('dialog')
  expect(within(dialog).getByText('Chocolate')).toBeInTheDocument()
  expect(within(dialog).queryByRole('button', { name: /Chocolate, see gift ideas/ })).not.toBeInTheDocument()

  await user.click(within(dialog).getByRole('button', { name: 'Crocheting, see gift ideas' }))
  expect(within(dialog).getByText('Crochet hook case')).toBeInTheDocument()
})

test('adds a new person who is remembered', async () => {
  const user = userEvent.setup()
  render(<GiftGivingPage />)
  await unlockWith(user, '2307')

  await user.click(screen.getByRole('button', { name: /Add a person/ }))
  await user.type(screen.getByLabelText('Name'), 'Ben Smith')
  await user.click(screen.getByRole('button', { name: 'Add' }))

  expect(JSON.parse(localStorage.getItem('gift-giving-people')!)).toContainEqual(expect.objectContaining({ name: 'Ben Smith' }))
})

test('shows a chosen birthday under the name in the list', async () => {
  const user = userEvent.setup()
  render(<GiftGivingPage />)
  await unlockWith(user, '2307')

  await user.click(screen.getByRole('button', { name: /Anna Bonomi/ }))
  const dialog = screen.getByRole('dialog')
  await user.selectOptions(within(dialog).getByLabelText('Birthday day'), '11')
  await user.selectOptions(within(dialog).getByLabelText('Birthday month'), 'November')
  await user.keyboard('{Escape}')

  expect(screen.getByRole('button', { name: /Anna Bonomi/ })).toHaveTextContent('11th November')
})

test('hides the list and says so when the password is wrong', async () => {
  const user = userEvent.setup()
  render(<GiftGivingPage />)

  await unlockWith(user, '1111')

  expect(screen.getByText("That isn't the password.")).toBeInTheDocument()
  expect(screen.queryByText('Anna Bonomi')).not.toBeInTheDocument()
})

test('refuses even the right password after five wrong attempts', async () => {
  const user = userEvent.setup()
  render(<GiftGivingPage />)

  for (let attempt = 0; attempt < 5; attempt++) await unlockWith(user, '1111')

  expect(screen.getByText(/Too many wrong tries/)).toBeInTheDocument()
  expect(screen.queryByLabelText('Password')).not.toBeInTheDocument()
})

test('stays locked after a reload following five wrong attempts', async () => {
  const user = userEvent.setup()
  const { unmount } = render(<GiftGivingPage />)
  for (let attempt = 0; attempt < 5; attempt++) await unlockWith(user, '1111')
  unmount()

  render(<GiftGivingPage />)

  expect(screen.getByText(/Too many wrong tries/)).toBeInTheDocument()
})

test('accepts the password again once an hour has passed since locking', async () => {
  const user = userEvent.setup()
  const { unmount } = render(<GiftGivingPage />)
  for (let attempt = 0; attempt < 5; attempt++) await unlockWith(user, '1111')
  unmount()
  vi.spyOn(Date, 'now').mockReturnValue(Date.now() + 60 * 60 * 1000 + 1)

  render(<GiftGivingPage />)
  await unlockWith(user, '2307')

  expect(screen.getByText('Anna Bonomi')).toBeInTheDocument()
  vi.restoreAllMocks()
})
