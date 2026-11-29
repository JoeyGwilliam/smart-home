import { useMutation, useQuery, useQueryClient, type UseQueryResult } from '@tanstack/react-query'

import { reportOutcome, type SaveOutcome } from '@/homeApi/homeApi'
import type { BasketPreset } from '@/shopping/basket'
import * as shoppingApi from '@/shopping/shoppingApi'

const PRESETS_QUERY_KEY = ['presets']

// Every screen shares the presets, so each one refreshes by itself to show what the others save.
const REFRESH_INTERVAL_MILLISECONDS = 10_000

/** Changes to the saved presets. None of them throw: each reports its outcome instead. */
export interface PresetActions {
  /** Saves the basket as it is now under a name, replacing the preset with the same name, ignoring capitals. */
  savePreset: (name: string) => Promise<SaveOutcome>
  deletePreset: (presetId: string) => Promise<SaveOutcome>
}

/**
 * Keeps this screen in step with the presets that every screen shares.
 *
 * @returns The query, whose data is every preset in alphabetical order of name.
 */
export function usePresets(): UseQueryResult<BasketPreset[]> {
  return useQuery({ queryKey: PRESETS_QUERY_KEY, queryFn: shoppingApi.getPresets, refetchInterval: REFRESH_INTERVAL_MILLISECONDS })
}

/**
 * Provides the changes that can be made to the presets, keeping `usePresets` in step with them.
 *
 * @returns The actions.
 */
export function usePresetActions(): PresetActions {
  const queryClient = useQueryClient()
  const changeMutation = useMutation({
    mutationFn: (sendChange: () => Promise<BasketPreset[]>) => sendChange(),
    // Every change answers with the presets as they now are, so there's no need to ask again.
    onSuccess: (changedPresets) => queryClient.setQueryData(PRESETS_QUERY_KEY, changedPresets),
    onError: () => queryClient.invalidateQueries({ queryKey: PRESETS_QUERY_KEY }),
  })

  const change = (sendChange: () => Promise<BasketPreset[]>) => reportOutcome(changeMutation.mutateAsync(sendChange))

  return {
    savePreset: (name) => change(() => shoppingApi.savePreset(name.trim())),
    deletePreset: (presetId) => change(() => shoppingApi.deletePreset(presetId)),
  }
}
