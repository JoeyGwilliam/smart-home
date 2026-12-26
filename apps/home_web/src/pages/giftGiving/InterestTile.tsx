import { X } from 'lucide-react'

import { pickInterestIcon } from '@/giftGiving/interestIcon'
import { cn } from 'cn'

interface InterestTileProps {
  /** What the person likes or dislikes, such as "Crocheting". */
  name: string
  /** Called when the person asks to forget this interest. */
  onRemove: () => void
  /** Called when the tile is clicked. Leave out for a tile that only shows its icon and name, as a dislike does. */
  onOpen?: () => void
  /** How the tile is coloured. */
  className: string
}

/** An icon with the interest's name underneath, and a small button to remove it. It is only clickable if `onOpen` is given. */
export function InterestTile({ name, onRemove, onOpen, className }: InterestTileProps) {
  const Icon = pickInterestIcon(name)
  const tileLook = 'grid w-full justify-items-center gap-1 rounded-2xl px-2 py-3 text-center'
  const content = (
    <>
      <Icon className="size-8" aria-hidden />
      <span className="text-sm leading-tight font-bold break-words">{name}</span>
    </>
  )

  return (
    <li className="relative">
      {onOpen ? (
        <button
          type="button"
          onClick={onOpen}
          aria-label={`${name}, see gift ideas`}
          className={cn(tileLook, 'cursor-pointer transition-transform hover:scale-105 focus-visible:ring-2 focus-visible:ring-ring focus-visible:outline-none', className)}
        >
          {content}
        </button>
      ) : (
        <div className={cn(tileLook, className)}>{content}</div>
      )}
      <button
        type="button"
        onClick={onRemove}
        aria-label={`Remove ${name}`}
        className="absolute -top-1.5 -right-1.5 grid size-6 cursor-pointer place-items-center rounded-full bg-background text-muted-foreground shadow ring-1 ring-foreground/10 hover:text-destructive"
      >
        <X className="size-3.5" />
      </button>
    </li>
  )
}
