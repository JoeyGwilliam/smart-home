import { useQuery, useQueryClient } from '@tanstack/react-query'
import { useEffect, useRef, useState } from 'react'

import { ApiUnavailableError, RequestRefusedError } from '@/homeApi/homeApi'
import { useSettings } from '@/settings/useSettings'
import * as shoppingApi from '@/shopping/shoppingApi'

const PREFERENCES_QUERY_KEY = ['shopper', 'preferences']

// Typing saves after a pause rather than after every key, so that a sentence is one request, not forty.
const SAVE_DELAY_MILLISECONDS = 800

/** How the household likes to shop, which every screen shares. */
export interface ShopperPreferences {
  /**
   * The preferences to show and to give Claude: what has been typed on this screen, even if it isn't saved yet, or else
   * what the household saved.
   */
  text: string
  /** Replaces the preferences, and saves them for every screen once typing pauses. */
  change: (text: string) => void
  /** Whether the latest change couldn't be saved, so that other screens won't see it yet. It is still used here. */
  hasSaveFailed: boolean
}

/**
 * Keeps the household's shopping preferences, such as "Free-range eggs only", the same on every screen, so that the
 * same prompts are used wherever an order is generated. Changes are saved automatically. Other screens pick them up
 * when they are opened or come back into view.
 *
 * Preferences that this device remembered from before they were shared are copied up once, if nothing has been saved
 * yet, and then forgotten here.
 *
 * @returns The preferences.
 */
export function useShopperPreferences(): ShopperPreferences {
  const queryClient = useQueryClient()
  const [settings, changeSettings] = useSettings()
  const savedQuery = useQuery({ queryKey: PREFERENCES_QUERY_KEY, queryFn: shoppingApi.getPreferences })
  // What has been typed here and not yet saved, or null if nothing has.
  const [unsavedText, setUnsavedText] = useState<string | null>(null)
  const [hasSaveFailed, setHasSaveFailed] = useState(false)
  const saveTimer = useRef<ReturnType<typeof setTimeout> | undefined>(undefined)
  const unsavedTextRef = useRef<string | null>(null)

  /** Saves the text, and says whether it was saved. */
  const save = async (text: string): Promise<boolean> => {
    try {
      await shoppingApi.setPreferences(text)
    } catch (error) {
      // Both documented errors leave the saved preferences as they were, so all there is to do is say so. Anything else
      // is a bug, which must not be hidden.
      if (error instanceof RequestRefusedError || error instanceof ApiUnavailableError) {
        setHasSaveFailed(true)
        return false
      }
      throw error
    }
    setHasSaveFailed(false)
    queryClient.setQueryData(PREFERENCES_QUERY_KEY, text)
    // Typing may have gone on while this was being saved, in which case the newer text is still unsaved.
    if (unsavedTextRef.current === text) {
      unsavedTextRef.current = null
      setUnsavedText(null)
    }
    return true
  }

  const change = (text: string) => {
    unsavedTextRef.current = text
    setUnsavedText(text)
    clearTimeout(saveTimer.current)
    saveTimer.current = setTimeout(() => {
      saveTimer.current = undefined
      void save(text)
    }, SAVE_DELAY_MILLISECONDS)
  }

  // Leaving the page must not lose what was typed in the last moments.
  // `save` only uses things that never change between renders, so the one from the first render is always right.
  useEffect(
    () => () => {
      if (saveTimer.current !== undefined && unsavedTextRef.current !== null) {
        clearTimeout(saveTimer.current)
        void save(unsavedTextRef.current)
      }
    },
    [],
  )

  const savedText = savedQuery.data
  const hasLoadedSavedText = savedText !== undefined
  const rememberedHereText = settings.shopperPreferences
  useEffect(() => {
    if (savedText === undefined || rememberedHereText === '') return
    // Once the household has saved some, what this device remembered is out of date. Before that, it is the household's.
    if (savedText !== '') {
      changeSettings({ shopperPreferences: '' })
    } else {
      void save(rememberedHereText).then((isSaved) => isSaved && changeSettings({ shopperPreferences: '' }))
    }
    // Only the first answer from the API matters: later ones can't bring back what was forgotten.
  }, [hasLoadedSavedText])

  return { text: unsavedText ?? savedText ?? rememberedHereText, change, hasSaveFailed }
}
