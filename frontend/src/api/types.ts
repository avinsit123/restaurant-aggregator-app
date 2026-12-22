import type { components } from './schema'

// Short names for the generated API types; regenerate schema.d.ts with `npm run gen:api`
type Schemas = components['schemas']

export type Coords = Schemas['Coords']
export type SearchResponse = Schemas['SearchResponse']
export type ResultItem = Schemas['ResultItem']
export type RestaurantView = Schemas['RestaurantView']
export type PhotoView = Schemas['PhotoView']
