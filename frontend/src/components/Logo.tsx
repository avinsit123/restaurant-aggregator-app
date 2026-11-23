import { UtensilsIcon } from './icons'

type LogoProps = {
  size?: 'small' | 'large'
}

export function Logo({ size = 'small' }: LogoProps) {
  const large = size === 'large'

  return (
    <span className={`flex items-center gap-2.5 font-extrabold tracking-tight ${large ? 'text-xl' : 'text-[17px]'}`}>
      <span className={`flex items-center justify-center bg-brand text-white ${large ? 'size-10 rounded-xl' : 'size-8 rounded-[9px]'}`}>
        <UtensilsIcon className={large ? 'size-[22px]' : 'size-[18px]'} />
      </span>
      Restaurant Finder
    </span>
  )
}
