import { Bookmark, Plus, X } from 'lucide-react'
import { useState, type FormEvent } from 'react'

import { Button } from '@/components/ui/button'
import { Input } from '@/components/ui/input'
import type { SaveOutcome } from '@/homeApi/homeApi'
import { MAXIMUM_PRESET_NAME_LENGTH, type BasketPreset } from '@/shopping/basket'

interface PresetsPanelProps {
  /** Every saved preset, or undefined while they haven't been fetched. */
  presets: BasketPreset[] | undefined
  /** Whether the basket has anything in it, without which there is nothing to save. */
  hasThingsInBasket: boolean
  /** Saves the basket as it is now under a name. */
  onSave: (name: string) => Promise<SaveOutcome>
  /** Adds everything in a preset to the basket. */
  onLoad: (presetId: string) => Promise<SaveOutcome>
  onDelete: (presetId: string) => Promise<SaveOutcome>
}

/**
 * The baskets that the home has saved under names, shared by every screen: a field to save the basket as it is now, and
 * each saved one with a button to add it to the basket again, such as a usual weekly shop.
 */
export function PresetsPanel({ presets, hasThingsInBasket, onSave, onLoad, onDelete }: PresetsPanelProps) {
  const [presetName, setPresetName] = useState('')
  const [isSaving, setIsSaving] = useState(false)
  const [hasFailed, setHasFailed] = useState(false)
  const canSave = presetName.trim() !== '' && hasThingsInBasket && !isSaving

  const reportOutcome = (outcome: SaveOutcome) => setHasFailed(outcome !== 'saved')

  const savePreset = async (event: FormEvent) => {
    event.preventDefault()
    if (!canSave) return
    setIsSaving(true)
    const outcome = await onSave(presetName)
    reportOutcome(outcome)
    if (outcome === 'saved') setPresetName('')
    setIsSaving(false)
  }

  return (
    <section aria-label="Presets" className="panel grid gap-4 rounded-4xl p-5 shadow-lg shadow-shade">
      <h2 className="flex items-center gap-2 text-2xl font-semibold">
        <Bookmark className="size-6" />
        Presets
      </h2>

      <form onSubmit={savePreset} className="grid gap-2">
        <div className="flex gap-2">
          <Input
            value={presetName}
            onChange={(event) => setPresetName(event.target.value)}
            maxLength={MAXIMUM_PRESET_NAME_LENGTH}
            aria-label="Preset name"
            placeholder="Name this basket, such as Weekly shop"
            className="h-11 rounded-full border-input bg-field px-4 text-base"
          />
          <Button type="submit" disabled={!canSave} className="h-11 rounded-full px-4 font-bold shadow-md shadow-shade">
            <Bookmark />
            Save
          </Button>
        </div>
        <p className="text-sm text-muted-foreground">
          Saves what is in the basket now. Using the name of a preset that already exists replaces it.
        </p>
      </form>

      {hasFailed && (
        <p role="alert" className="text-sm font-semibold text-destructive">
          Couldn't change your presets. Try again in a moment.
        </p>
      )}

      {presets && presets.length > 0 && (
        <ul aria-label="Saved presets" className="grid gap-2">
          {presets.map((preset) => (
            <li key={preset.id} className="flex items-center gap-2 rounded-3xl bg-field/70 py-2 pr-2 pl-4">
              <div className="min-w-0 flex-1">
                <p className="font-bold break-words">{preset.name}</p>
                <p className="text-sm text-muted-foreground">{preset.lines.length === 1 ? '1 thing' : `${preset.lines.length} things`}</p>
              </div>
              <Button
                variant="outline"
                onClick={async () => reportOutcome(await onLoad(preset.id))}
                aria-label={`Add ${preset.name} to the basket`}
                className="h-9 rounded-full px-3 font-bold"
              >
                <Plus />
                Add
              </Button>
              <Button
                variant="ghost"
                size="icon"
                onClick={async () => reportOutcome(await onDelete(preset.id))}
                aria-label={`Delete ${preset.name}`}
                className="rounded-full hover:bg-destructive/10 hover:text-destructive"
              >
                <X />
              </Button>
            </li>
          ))}
        </ul>
      )}
      {presets?.length === 0 && <p className="text-sm text-muted-foreground">Nothing saved yet.</p>}
    </section>
  )
}
