import {useState} from 'react'
import {comparison, tl, type ShoppingAccess, type ShoppingItem} from './WeekShopping'
import {costChange} from './ShoppingImpact'
import type {DayOptions} from './WeekChanges'

export type WeekCost = {
  count:number, knownCents:string, totalCents:string|null, missing:ShoppingItem[]
}

type Props = {
  options:DayOptions, selected:number, select:(index:number)=>void, busy:boolean,
  budget?:bigint|null, openShopping:ShoppingAccess['open']
}

function Amount({cost}:{cost:WeekCost}) {
  const priced=cost.count-cost.missing.length
  return <>
    {cost.totalCents!==null ? <b>{tl(cost.totalCents)}</b> : priced
      ? <><b>{tl(cost.knownCents)}</b> ara toplam</>
      : 'Tutar bilinmiyor'}
    <span className="block muted">{priced}/{cost.count} fiyatlı</span>
  </>
}

function MissingPrices({options,selected,openShopping,busy}:Props) {
  const current=options.currentCost.missing
  const proposed=options.alternatives[selected].cost.missing
  if (!current.length && !proposed.length) return null
  const key=(item:ShoppingItem)=>item.fdc+'|'+item.source
  const existing=new Set(current.map(key))
  const next=new Set(proposed.map(key))
  const rows=[...current,...proposed.filter(item=>!existing.has(key(item)))]
  return <details className="my-2">
    <summary>Eksik fiyatları incele · {rows.length} malzeme</summary>
    <p className="mt-2">Mevcut hafta ile {selected+1}. seçenek karşılaştırılıyor.
      Satın alma hesabını tamamladığında alternatifleri yeniden aç.</p>
    {rows.map(item=>{
      const available=existing.has(key(item))
      return <div key={key(item)} className="flex items-center flex-wrap justify-between gap-2 mt-3">
        <div className="min-w-0 flex-1">
          <b>{item.name}</b> · {available ? next.has(key(item))?'İki haftada da':'Yalnız mevcut haftada':'Yalnız seçenekte'}
          <small className="block muted">FDC {item.fdc} · {item.source}</small>
        </div>
        {available ? <button type="button" disabled={busy} onClick={()=>openShopping(item)}>
          Hesaba git
        </button> : <span>Haftaya aldıktan sonra fiyat girilebilir.</span>}
      </div>
    })}
  </details>
}

export function WeekCostComparison(props:Props) {
  const {options,selected,select,busy,budget,openShopping}=props
  const [open,setOpen]=useState(false)
  const costs=[options.currentCost,...options.alternatives.map(row=>row.cost)]
  return <details className="my-3 rounded-lg bg-[var(--surface)] p-3" onToggle={e=>setOpen(e.currentTarget.open)}>
    <summary>Haftalık maliyetleri karşılaştır</summary>
    {open && <>
      <div className="flex flex-wrap items-center justify-between gap-2 my-2">
        {budget===undefined ? <span>Haftalık bütçe girilmedi.</span>
          : budget===null ? <span>Bütçe geçersiz. Karşılaştırma yapılmadı.</span>
          : <b>Haftalık bütçe · {tl(budget)}</b>}
        <button type="button" disabled={busy} onClick={()=>openShopping()}>
          {budget===undefined?'Bütçe gir':'Bütçeyi düzenle'}
        </button>
      </div>
      <table className="w-full text-left table-fixed">
        <caption className="sr-only">Yedi günlük maliyet ve bütçe</caption>
        <thead><tr><th>Hafta</th><th>Tutar</th><th>Mevcut haftaya göre</th>
          {budget!=null && <th>Bütçe durumu</th>}</tr></thead>
        <tbody>{costs.map((cost,i)=>{
          const delta=i ? options.alternatives[i-1].impact.deltaCents : null
          return <tr key={i} className={i===selected+1?'bg-[var(--hover)]':''}>
            <th scope="row">{i===0?'Mevcut':<button type="button" className="px-2! w-full"
              disabled={busy} aria-pressed={i===selected+1} onClick={()=>select(i-1)}>{i}. seçenek</button>}</th>
            <td><Amount cost={cost}/></td>
            <td>{i===0?'—':delta===null?'Fark bilinmiyor':costChange(delta)}</td>
            {budget!=null && <td>{comparison(budget,BigInt(cost.knownCents),cost.missing.length)}</td>}
          </tr>
        })}</tbody>
      </table>
      <p className="muted mt-2">Fark yalnız değişen malzemeleri kapsar. Eksik fiyat varsa ara toplam
        haftanın tamamını göstermez. Satır seçmek haftayı değiştirmez.</p>
      <MissingPrices {...props}/>
    </>}
  </details>
}
