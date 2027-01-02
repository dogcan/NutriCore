import {useState} from 'react'
import {message} from './api'
import {comparison, PurchaseFields, readyToCalculate, tl,
  type Basis, type Measurement, type ShoppingAccess, type ShoppingItem} from './WeekShopping'
import {decimal} from './menuNumbers'
import {costChange} from './ShoppingImpact'
import type {DayOptions} from './WeekChanges'

export type WeekCost = {
  count:number, knownCents:string, totalCents:string|null, missing:(ShoppingItem & {packages?:string})[]
}

type Props = {
  options:DayOptions & {extraBases:Basis[]}, selected:number, select:(index:number)=>void, busy:boolean,
  budget?:bigint|null, openShopping:ShoppingAccess['open'], edit:(item:ShoppingItem)=>void
}

function key(item:Pick<ShoppingItem,'fdc'|'source'>) {
  return item.fdc+'|'+item.source
}

export function OptionPurchase({item,bases,busy,reprice,close}:{
  item:ShoppingItem, bases:Basis[], busy:boolean, reprice:(next:Basis[])=>Promise<boolean>, close:()=>void
}) {
  const previous=bases.find(b=>key(b)===key(item))
  const [values,setValues]=useState<Measurement>(previous ?? {raw:'',net:'',package:'',evidence:''})
  const [error,setError]=useState('')
  async function update(remove=false) {
    setError('')
    const next=bases.filter(b=>key(b)!==key(item))
    if (!remove) next.push({...values,fdc:item.fdc,source:item.source})
    try {
      if (await reprice(next)) close()
    } catch (e) {setError(message(e))}
  }
  return <fieldset disabled={busy} className="min-w-0 my-3 rounded-lg bg-[var(--surface)] p-3">
    <legend className="font-semibold">Seçenek için satın alma hesabı</legend>
    <b>{item.name}</b> · FDC {item.fdc} · {item.source}
    <p>Hesap yalnız bu günün açık seçeneklerinde aynı ürün ve hazırlama biçimi için kullanılır.
      Mevcut hafta değişmez. Kişisel bilgi yazma.</p>
    <PurchaseFields values={values} edit={next=>{setValues(next);setError('')}}/>
    {error && <p role="alert">{error}</p>}
    <div className="flex gap-2 flex-wrap mt-3">
      <button type="button" disabled={!readyToCalculate(values)} onClick={()=>update()}>Karşılaştırmayı güncelle</button>
      {previous && <button type="button" onClick={()=>update(true)}>Seçenek hesabını kaldır</button>}
      <button type="button" onClick={close}>Düzenlemeyi iptal et</button>
    </div>
  </fieldset>
}

function BudgetStatus({cost,budget}:{cost:WeekCost,budget:bigint}) {
  const known=BigInt(cost.knownCents)
  const last=cost.missing.length===1 ? cost.missing[0] : undefined
  return <>
    {comparison(budget,known,cost.missing.length)}
    {last?.packages && budget>=known && <small className="block mt-1">
      {last.name} · {last.packages} paket için paket başına en çok <b>{tl((budget-known)/BigInt(last.packages))}</b>.
      <span className="block muted">FDC {last.fdc} · {last.source}</span>
    </small>}
  </>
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

function MissingPrices({options,selected,openShopping,busy,edit}:Props) {
  const current=options.currentCost.missing
  const proposed=options.alternatives[selected].cost.missing
  if (!current.length && !proposed.length) return null
  const existing=new Set(current.map(key))
  const next=new Set(proposed.map(key))
  const rows=[...current,...proposed.filter(item=>!existing.has(key(item)))]
  return <details className="my-2">
    <summary>Eksik fiyatları incele · {rows.length} malzeme</summary>
    <p className="mt-2">Mevcut hafta ile {selected+1}. seçenek karşılaştırılıyor.
      {current.length>0 && ' Mevcut haftanın hesabını tamamladıktan sonra alternatifleri yeniden aç.'}</p>
    {rows.map(item=>{
      const available=existing.has(key(item))
      return <div key={key(item)} className="flex items-center flex-wrap justify-between gap-2 mt-3">
        <div className="min-w-0 flex-1">
          <b>{item.name}</b> · {available ? next.has(key(item))?'İki haftada da':'Yalnız mevcut haftada':'Yalnız seçenekte'}
          <small className="block muted">FDC {item.fdc} · {item.source}</small>
        </div>
        {available ? <button type="button" disabled={busy} onClick={()=>openShopping(item)}>
          Hesaba git
        </button> : <button type="button" disabled={busy} onClick={()=>edit(item)}>Seçenek için hesapla</button>}
      </div>
    })}
  </details>
}

export function WeekCostComparison(props:Props) {
  const {options,selected,select,busy,budget,openShopping,edit}=props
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
            {budget!=null && <td><BudgetStatus cost={cost} budget={budget}/></td>}
          </tr>
        })}</tbody>
      </table>
      <p className="muted mt-2">Fark yalnız değişen malzemeleri kapsar. Eksik fiyat varsa ara toplam
        haftanın tamamını göstermez. Satır seçmek haftayı değiştirmez.</p>
      <MissingPrices {...props}/>
      {options.alternatives[selected].impact.changes.map(item=>{
        const basis=options.extraBases.find(b=>key(b)===key(item))
        if (!basis || !item.after) return null
        return <div className="mt-3" key={key(item)}>
          <b>{item.name}</b> · FDC {item.fdc} · {item.source}
          <p>{decimal(basis.raw)} g çiğ → {decimal(basis.net)} g hazır · {basis.evidence}</p>
          {item.after.packages && <p>{item.after.packages} paket × {decimal(basis.package)} g
            {basis.price && item.unitCents && <> · {tl(item.unitCents)}/paket · {basis.price.date}
              {' · '}{basis.price.region} · {basis.price.source}</>}</p>}
          <button type="button" disabled={busy} onClick={()=>edit(item)}>Seçenek hesabını düzenle</button>
        </div>
      })}
      {options.alternatives.some(a=>a.impact.changes.some(c=>!c.before)) &&
        <p className="muted mt-2">Yeni ürünlerin hesapları seçenekler kapandığında temizlenir.</p>}
    </>}
  </details>
}
