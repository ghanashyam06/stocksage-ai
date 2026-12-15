import { TrendingUp, TrendingDown, Minus } from 'lucide-react'
import clsx from 'clsx'

const cfg = {
  BUY:  { icon: TrendingUp,   cls: 'badge-buy'  },
  SELL: { icon: TrendingDown, cls: 'badge-sell' },
  HOLD: { icon: Minus,        cls: 'badge-hold' },
}

export default function ActionBadge({ action, size = 'md' }) {
  const { icon: Icon, cls } = cfg[action] || cfg.HOLD
  return (
    <span className={clsx(cls, size === 'lg' && 'text-base px-4 py-2')}>
      <Icon size={size === 'lg' ? 16 : 13} />
      {action}
    </span>
  )
}
