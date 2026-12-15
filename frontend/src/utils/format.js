export const fmtPrice = (v) =>
  v != null ? `₹${Number(v).toLocaleString('en-IN', { minimumFractionDigits: 2, maximumFractionDigits: 2 })}` : '—'

export const fmtPct = (v) =>
  v != null ? `${v > 0 ? '+' : ''}${Number(v).toFixed(2)}%` : '—'

export const fmtNum = (v, d = 3) =>
  v != null ? Number(v).toFixed(d) : '—'

export const fmtDate = (d) => {
  if (!d) return '—'
  const dt = typeof d === 'string' ? new Date(d) : d
  return dt.toLocaleDateString('en-IN', { day: '2-digit', month: 'short', year: 'numeric' })
}

export const actionColor = (action) => {
  if (action === 'BUY')  return 'text-emerald-400'
  if (action === 'SELL') return 'text-red-400'
  return 'text-amber-400'
}

export const actionBadgeClass = (action) => {
  if (action === 'BUY')  return 'badge-buy'
  if (action === 'SELL') return 'badge-sell'
  return 'badge-hold'
}
