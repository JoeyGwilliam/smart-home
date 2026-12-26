import { Plus } from 'lucide-react'
import { useState } from 'react'

import { Button } from '@/components/ui/button'
import { Input } from '@/components/ui/input'

interface AddTextFormProps {
  /** What the text is, such as "like", for the labels. */
  subject: string
  /** Called with the trimmed text when the person adds something that isn't blank. */
  onAdd: (text: string) => void
}

/** A text box with an Add button, which empties itself after each addition. */
export function AddTextForm({ subject, onAdd }: AddTextFormProps) {
  const [text, setText] = useState('')

  return (
    <form
      className="flex gap-2"
      onSubmit={(event) => {
        event.preventDefault()
        if (text.trim() === '') return
        onAdd(text.trim())
        setText('')
      }}
    >
      <Input value={text} onChange={(event) => setText(event.target.value)} placeholder={`Add a ${subject}`} aria-label={`New ${subject}`} className="h-10 rounded-full px-4" />
      <Button type="submit" className="h-10 rounded-full px-4 font-bold">
        <Plus />
        Add
      </Button>
    </form>
  )
}
