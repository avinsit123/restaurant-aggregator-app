// Google's terms require attribution wherever Places data is shown; the map tiles are OpenStreetMap's
export function Attribution() {
  return (
    <footer className="flex flex-col gap-1 pt-2 text-[13px] text-stone-600">
      <p>
        Names, ratings, hours, addresses and photos come from Google Maps. The background map comes from OpenStreetMap.
        The ranking and the “why” are written by an AI model and can be wrong.
      </p>
      <p className="font-semibold text-zinc-700">Google Maps</p>
    </footer>
  )
}
