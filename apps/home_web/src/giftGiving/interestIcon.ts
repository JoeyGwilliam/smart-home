import {
  Bike, BookOpen, Cake, Camera, Cat, Coffee, Cookie, Dog, Dumbbell, Film, Flower2, Gamepad2, Gem, Hammer, Headphones, Heart, Leaf,
  Mountain, Music, Palette, Plane, Scissors, Shirt, Sparkles, Utensils, Wine, type LucideIcon,
} from 'lucide-react'

/** Words that suggest an icon, checked in order, so the first icon with a matching word is used. */
const ICONS_BY_KEYWORD: readonly { keywords: string[]; icon: LucideIcon }[] = [
  { keywords: ['jewel', 'bead', 'ring', 'necklace', 'bracelet'], icon: Gem },
  { keywords: ['crochet', 'knit', 'sew', 'embroider', 'yarn'], icon: Scissors },
  { keywords: ['fashion', 'cloth', 'shoe', 'dress', 'style'], icon: Shirt },
  { keywords: ['read', 'book', 'novel'], icon: BookOpen },
  { keywords: ['chocolate', 'sweet', 'biscuit', 'cookie', 'candy'], icon: Cookie },
  { keywords: ['cake', 'bak'], icon: Cake },
  { keywords: ['music', 'sing', 'guitar', 'piano', 'concert'], icon: Music },
  { keywords: ['podcast', 'headphone'], icon: Headphones },
  { keywords: ['game', 'gaming'], icon: Gamepad2 },
  { keywords: ['gym', 'fitness', 'yoga', 'run', 'workout', 'sport'], icon: Dumbbell },
  { keywords: ['cycl', 'bike'], icon: Bike },
  { keywords: ['photo', 'camera'], icon: Camera },
  { keywords: ['art', 'paint', 'draw', 'craft'], icon: Palette },
  { keywords: ['travel', 'holiday', 'flight'], icon: Plane },
  { keywords: ['garden', 'plant', 'flower'], icon: Flower2 },
  { keywords: ['walk', 'hik', 'camp', 'outdoor'], icon: Mountain },
  { keywords: ['coffee', 'tea'], icon: Coffee },
  { keywords: ['wine', 'beer', 'gin', 'cocktail'], icon: Wine },
  { keywords: ['cook', 'food', 'restaurant'], icon: Utensils },
  { keywords: ['film', 'movie', 'cinema', 'tv'], icon: Film },
  { keywords: ['dog'], icon: Dog },
  { keywords: ['cat'], icon: Cat },
  { keywords: ['diy', 'tool', 'wood'], icon: Hammer },
  { keywords: ['nature', 'eco'], icon: Leaf },
  { keywords: ['beauty', 'makeup', 'skincare', 'perfume'], icon: Sparkles },
]

/**
 * Picks a picture for something a person likes or dislikes, from the words in its name.
 *
 * @param interestName What it is called, such as "Jewellery making".
 * @returns An icon that suits it, or a heart if nothing suits it.
 */
export function pickInterestIcon(interestName: string): LucideIcon {
  const lowerCaseName = interestName.toLowerCase()
  const match = ICONS_BY_KEYWORD.find(({ keywords }) => keywords.some((keyword) => lowerCaseName.includes(keyword)))
  return match?.icon ?? Heart
}
