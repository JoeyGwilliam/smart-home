import { render, screen, within } from '@testing-library/react'
import userEvent from '@testing-library/user-event'

import { GiftGivingPage } from '@/pages/giftGiving/GiftGivingPage'

afterEach(() => {
  localStorage.clear()
})

test('opens a person with their likes and dislikes, and shows gift ideas for a like', async () => {
  const user = userEvent.setup()
  render(<GiftGivingPage />)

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

  await user.click(screen.getByRole('button', { name: /Add a person/ }))
  await user.type(screen.getByLabelText('Name'), 'Ben Smith')
  await user.click(screen.getByRole('button', { name: 'Add' }))

  expect(JSON.parse(localStorage.getItem('gift-giving-people')!)).toContainEqual(expect.objectContaining({ name: 'Ben Smith' }))
})

test('shows a chosen birthday under the name in the list', async () => {
  const user = userEvent.setup()
  render(<GiftGivingPage />)

  await user.click(screen.getByRole('button', { name: /Anna Bonomi/ }))
  const dialog = screen.getByRole('dialog')
  await user.selectOptions(within(dialog).getByLabelText('Birthday day'), '11')
  await user.selectOptions(within(dialog).getByLabelText('Birthday month'), 'November')
  await user.keyboard('{Escape}')

  expect(screen.getByRole('button', { name: /Anna Bonomi/ })).toHaveTextContent('11th November')
})
