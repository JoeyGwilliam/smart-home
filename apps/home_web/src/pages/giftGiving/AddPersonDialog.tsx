import { useState } from 'react'

import { Button } from '@/components/ui/button'
import { Dialog, DialogContent, DialogDescription, DialogHeader, DialogTitle } from '@/components/ui/dialog'
import { Input } from '@/components/ui/input'

interface AddPersonDialogProps {
  isOpen: boolean
  onOpenChange: (isOpen: boolean) => void
  /** Called with the trimmed name when the person is added. The dialog closes by itself. */
  onAdd: (name: string) => void
}

/** Asks for the name of a friend or family member to add. */
export function AddPersonDialog({ isOpen, onOpenChange, onAdd }: AddPersonDialogProps) {
  const [name, setName] = useState('')

  return (
    <Dialog open={isOpen} onOpenChange={onOpenChange}>
      <DialogContent className="rounded-4xl border-[3px] border-panel-edge bg-popover/95 p-6 shadow-2xl shadow-shade">
        <DialogHeader>
          <DialogTitle className="text-2xl font-semibold">Add a person</DialogTitle>
          <DialogDescription>You can add what they like and dislike once they're in the list.</DialogDescription>
        </DialogHeader>
        <form
          className="grid gap-4"
          onSubmit={(event) => {
            event.preventDefault()
            if (name.trim() === '') return
            onAdd(name.trim())
            setName('')
            onOpenChange(false)
          }}
        >
          <Input value={name} onChange={(event) => setName(event.target.value)} placeholder="Their name" aria-label="Name" autoFocus className="h-11 rounded-full px-4" />
          <Button type="submit" disabled={name.trim() === ''} className="h-11 rounded-full text-base font-bold">
            Add
          </Button>
        </form>
      </DialogContent>
    </Dialog>
  )
}
