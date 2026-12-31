import { ChevronRight, Plus, Users } from 'lucide-react'
import { motion } from 'motion/react'
import { useState } from 'react'

import { ConfirmDeleteDialog } from '@/components/ConfirmDeleteDialog'
import { PasswordGate } from '@/components/PasswordGate'
import { Pill } from '@/components/Pill'
import { Button } from '@/components/ui/button'
import { describeBirthday } from '@/giftGiving/person'
import { usePeople } from '@/giftGiving/usePeople'
import { AddPersonDialog } from '@/pages/giftGiving/AddPersonDialog'
import { PersonDialog } from '@/pages/giftGiving/PersonDialog'

/** The gift giving list, hidden behind a password. */
export function GiftGivingPage() {
  return (
    <PasswordGate pageName="Gift giving">
      <GiftGivingList />
    </PasswordGate>
  )
}

/** A scrollable list of friends and family. Choosing one opens what they like and dislike, and gift ideas. */
function GiftGivingList() {
  const { people, addPerson, savePerson, deletePerson } = usePeople()
  const [chosenPersonId, setChosenPersonId] = useState<string | null>(null)
  const [isAddingPerson, setIsAddingPerson] = useState(false)
  const [isConfirmingDelete, setIsConfirmingDelete] = useState(false)
  const chosenPerson = people.find((person) => person.id === chosenPersonId) ?? null

  return (
    <main className="mx-auto grid w-full max-w-2xl gap-6 px-4 pb-10 sm:pb-14">
      <motion.header
        initial={{ opacity: 0, y: -12 }}
        animate={{ opacity: 1, y: 0 }}
        transition={{ duration: 0.5 }}
        className="flex flex-wrap items-end justify-between gap-4"
      >
        <div>
          <h1 className="text-4xl leading-[1.05] font-semibold tracking-tight sm:text-6xl">Gift giving</h1>
          <div className="mt-3 flex min-h-7 items-center gap-2">
            <Pill className="bg-secondary text-secondary-foreground">{people.length === 1 ? '1 person' : `${people.length} people`}</Pill>
          </div>
        </div>
        <Button onClick={() => setIsAddingPerson(true)} className="h-11 rounded-full px-5 text-base font-bold shadow-md shadow-shade">
          <Plus />
          Add a person
        </Button>
      </motion.header>

      {people.length === 0 ? (
        <div className="grid place-items-center gap-3 rounded-3xl border border-dashed border-primary/50 bg-field/50 px-6 py-12 text-center">
          <span className="grid size-16 place-items-center rounded-full bg-primary/60 text-primary-foreground">
            <Users className="size-8" />
          </span>
          <p className="font-heading text-2xl font-semibold">No one yet</p>
          <p className="text-muted-foreground">Add your friends and family, so you know what to buy them.</p>
        </div>
      ) : (
        <ul className="panel grid max-h-[65vh] gap-2 overflow-y-auto rounded-4xl p-3 shadow-lg shadow-shade">
          {people.map((person) => (
            <li key={person.id}>
              <button
                type="button"
                onClick={() => setChosenPersonId(person.id)}
                className="flex w-full cursor-pointer items-center gap-4 rounded-3xl bg-field px-4 py-3 text-left transition-colors hover:bg-field/70 focus-visible:ring-2 focus-visible:ring-ring focus-visible:outline-none"
              >
                <span className="grid size-12 shrink-0 place-items-center rounded-full bg-primary/60 text-xl font-bold text-primary-foreground" aria-hidden>
                  {person.name.charAt(0).toUpperCase()}
                </span>
                <span className="flex-1">
                  <span className="block text-xl font-semibold">{person.name}</span>
                  {person.birthday && <span className="block text-sm text-muted-foreground">{describeBirthday(person.birthday)}</span>}
                </span>
                <ChevronRight className="text-muted-foreground" aria-hidden />
              </button>
            </li>
          ))}
        </ul>
      )}

      <PersonDialog person={chosenPerson} onSave={savePerson} onDelete={() => setIsConfirmingDelete(true)} onClose={() => setChosenPersonId(null)} />
      <AddPersonDialog
        isOpen={isAddingPerson}
        onOpenChange={setIsAddingPerson}
        onAdd={(name) => setChosenPersonId(addPerson(name).id)}
      />
      <ConfirmDeleteDialog
        question="Delete this person?"
        itemName={chosenPerson?.name ?? ''}
        isOpen={isConfirmingDelete}
        onOpenChange={setIsConfirmingDelete}
        onConfirm={() => {
          if (chosenPerson) deletePerson(chosenPerson.id)
          setChosenPersonId(null)
        }}
      />
    </main>
  )
}
