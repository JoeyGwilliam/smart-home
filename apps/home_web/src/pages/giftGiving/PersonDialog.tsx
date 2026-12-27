import { ArrowLeft, Gift, Trash2 } from 'lucide-react'
import { useState } from 'react'

import { Button } from '@/components/ui/button'
import { Dialog, DialogContent, DialogDescription, DialogHeader, DialogTitle } from '@/components/ui/dialog'
import { describeBirthday, MONTH_NAMES, type Person } from '@/giftGiving/person'
import { AddTextForm } from '@/pages/giftGiving/AddTextForm'
import { InterestTile } from '@/pages/giftGiving/InterestTile'

interface PersonDialogProps {
  /** The person to show, or null while the dialog is closed. */
  person: Person | null
  /** Called with the person as they should now be, whenever something is added or removed. */
  onSave: (person: Person) => void
  /** Called when the person asks to delete this person, before they have confirmed it. */
  onDelete: (person: Person) => void
  onClose: () => void
}

/**
 * Pop-up about one person: what they like, each of which opens its gift ideas, and what they dislike. Everything shown
 * can be changed.
 */
export function PersonDialog({ person, onSave, onDelete, onClose }: PersonDialogProps) {
  const [openLikeName, setOpenLikeName] = useState<string | null>(null)
  const openLike = person?.likes.find((like) => like.name === openLikeName)

  const close = () => {
    setOpenLikeName(null)
    onClose()
  }

  return (
    <Dialog open={person !== null} onOpenChange={(isOpen) => !isOpen && close()}>
      <DialogContent className="max-h-[90vh] gap-5 overflow-y-auto rounded-4xl border-[3px] border-panel-edge bg-popover/95 p-6 shadow-2xl shadow-shade sm:max-w-lg">
        {person && (
          <>
            <DialogHeader>
              <DialogTitle className="pr-8 text-3xl font-semibold">{person.name}</DialogTitle>
              <DialogDescription className="sr-only">What {person.name} likes and dislikes, and gift ideas.</DialogDescription>
            </DialogHeader>

            {openLike ? (
              <GiftIdeas
                likeName={openLike.name}
                ideas={openLike.ideas}
                onBack={() => setOpenLikeName(null)}
                onChangeIdeas={(ideas) =>
                  onSave({ ...person, likes: person.likes.map((like) => (like === openLike ? { ...like, ideas } : like)) })
                }
              />
            ) : (
              <>
                <section className="grid gap-3">
                  <h3 className="text-lg font-bold">Birthday</h3>
                  <BirthdayPicker person={person} onSave={onSave} />
                </section>

                <section className="grid gap-3">
                  <h3 className="text-lg font-bold">Likes</h3>
                  {person.likes.length === 0 && <p className="text-muted-foreground">Nothing yet.</p>}
                  <ul className="grid grid-cols-3 gap-3">
                    {person.likes.map((like) => (
                      <InterestTile
                        key={like.name}
                        name={like.name}
                        className="bg-primary/60 text-primary-foreground"
                        onOpen={() => setOpenLikeName(like.name)}
                        onRemove={() => onSave({ ...person, likes: person.likes.filter((other) => other !== like) })}
                      />
                    ))}
                  </ul>
                  <AddTextForm subject="like" onAdd={(name) => onSave({ ...person, likes: [...person.likes, { name, ideas: [] }] })} />
                </section>

                <section className="grid gap-3">
                  <h3 className="text-lg font-bold">Dislikes</h3>
                  {person.dislikes.length === 0 && <p className="text-muted-foreground">Nothing yet.</p>}
                  <ul className="grid grid-cols-3 gap-3">
                    {person.dislikes.map((dislike) => (
                      <InterestTile
                        key={dislike}
                        name={dislike}
                        className="bg-secondary/70 text-secondary-foreground"
                        onRemove={() => onSave({ ...person, dislikes: person.dislikes.filter((other) => other !== dislike) })}
                      />
                    ))}
                  </ul>
                  <AddTextForm subject="dislike" onAdd={(name) => onSave({ ...person, dislikes: [...person.dislikes, name] })} />
                </section>

                <Button variant="ghost" onClick={() => onDelete(person)} className="justify-self-start rounded-full font-bold text-destructive">
                  <Trash2 />
                  Delete {person.name}
                </Button>
              </>
            )}
          </>
        )}
      </DialogContent>
    </Dialog>
  )
}

/** Day and month choices for a birthday. The birthday is saved once both are chosen, and can be cleared. */
function BirthdayPicker({ person, onSave }: { person: Person; onSave: (person: Person) => void }) {
  const [day, setDay] = useState(person.birthday?.day ?? 0)
  const [month, setMonth] = useState(person.birthday?.month ?? 0)
  const choose = (newDay: number, newMonth: number) => {
    setDay(newDay)
    setMonth(newMonth)
    if (newDay && newMonth) onSave({ ...person, birthday: { day: newDay, month: newMonth } })
  }
  const selectClass = 'h-11 rounded-full border border-input bg-field px-4'

  return (
    <div className="flex flex-wrap items-center gap-2">
      <select aria-label="Birthday day" value={day} onChange={(event) => choose(Number(event.target.value), month)} className={selectClass}>
        <option value={0}>Day</option>
        {Array.from({ length: 31 }, (_, index) => (
          <option key={index + 1} value={index + 1}>
            {index + 1}
          </option>
        ))}
      </select>
      <select aria-label="Birthday month" value={month} onChange={(event) => choose(day, Number(event.target.value))} className={selectClass}>
        <option value={0}>Month</option>
        {MONTH_NAMES.map((name, index) => (
          <option key={name} value={index + 1}>
            {name}
          </option>
        ))}
      </select>
      {person.birthday && (
        <>
          <span className="text-muted-foreground">{describeBirthday(person.birthday)}</span>
          <Button
            variant="ghost"
            size="sm"
            className="rounded-full font-bold"
            onClick={() => {
              setDay(0)
              setMonth(0)
              onSave({ ...person, birthday: undefined })
            }}
          >
            Clear
          </Button>
        </>
      )}
    </div>
  )
}

interface GiftIdeasProps {
  likeName: string
  ideas: string[]
  onBack: () => void
  onChangeIdeas: (ideas: string[]) => void
}

/** The gift ideas for one interest, with a way to add more, remove them and go back to the likes. */
function GiftIdeas({ likeName, ideas, onBack, onChangeIdeas }: GiftIdeasProps) {
  return (
    <section className="grid gap-3">
      <Button variant="ghost" onClick={onBack} className="justify-self-start rounded-full font-bold">
        <ArrowLeft />
        Back
      </Button>
      <h3 className="text-xl font-bold">Gift ideas for {likeName}</h3>
      {ideas.length === 0 && <p className="text-muted-foreground">No ideas yet. Add the first one below.</p>}
      <ul className="grid gap-2">
        {ideas.map((idea) => (
          <li key={idea} className="flex items-center gap-3 rounded-2xl bg-field px-4 py-2">
            <Gift className="size-5 shrink-0 text-primary-foreground" aria-hidden />
            <span className="flex-1 font-semibold">{idea}</span>
            <Button variant="ghost" size="icon-sm" aria-label={`Remove ${idea}`} onClick={() => onChangeIdeas(ideas.filter((other) => other !== idea))}>
              <Trash2 />
            </Button>
          </li>
        ))}
      </ul>
      <AddTextForm subject="gift idea" onAdd={(idea) => onChangeIdeas([...ideas, idea])} />
    </section>
  )
}
