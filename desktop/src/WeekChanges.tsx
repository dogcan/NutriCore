import {useState} from 'react'
import type {GeneratedMeal, Preview} from './MenuGenerator'
import type {Ingredient, ShoppingAccess} from './WeekShopping'
import {WeekCostComparison, type WeekCost} from './WeekCostComparison'
import {decimal, labels, summaryNumber} from './menuNumbers'
import {shareText} from './MenuCarbs'
import {ShoppingImpact, type Impact} from './ShoppingImpact'

export type Renewal = {other:Preview, undone:boolean}
type Day = Preview['candidates'][number]
type Line = GeneratedMeal['lines'][number]
export type DayOptions = {
  date:string, currentRank:number,
  counts:{used:number, adjacent:number, limit:number, available:number},
  currentCost:WeekCost
  alternatives:{key:string, rank:number, candidate:Day, impact:Impact, cost:WeekCost}[]
}

function lineText(line:Line) {
  const id=line.recipe!=null ? 'Tarif '+line.recipe+' v'+line.revision : 'FDC '+line.fdc
  return line.name+(line.name.includes(id) ? '' : ' · '+id)+' · '+decimal(line.grams)+' g'
}

function DayComparison({before,after,proposal=false}:{before:Day,after:Day,proposal?:boolean}) {
  // Renewal keeps the reviewed meal slots and their line positions fixed.
  const left=proposal?'Mevcut':'Önce'
  const right=proposal?'Seçenek':'Sonra'
  return <>
    {after.meals.map((meal,i)=>meal.lines.map((line,j)=>{
      const old=before.meals[i].lines[j]
      if (old.fdc===line.fdc && old.recipe===line.recipe && old.revision===line.revision &&
          old.grams===line.grams) return null
      return <div key={i+'-'+j} className="my-2">
        <strong>{meal.at} · {meal.name} · {j+1}. satır</strong>
        <p>{left} · {lineText(old)}</p>
        <p>{right} · {lineText(line)}</p>
      </div>
    }))}
    <table className="w-full text-left table-fixed">
      <thead><tr><th>Gün toplamı</th><th>{left}</th><th>{right}</th></tr></thead>
      <tbody>{after.totals.map(t=>{
        const previous=before.totals.find(p=>p.code===t.code)
        return <tr key={t.code}><th>{labels[t.code]} ({t.unit})</th>
          <td>{previous ? decimal(previous.value) : '—'}</td><td>{decimal(t.value)}
            {proposal && <span className="muted block">{t.status} · Fark {summaryNumber(t.difference)} {t.unit}</span>}
          </td></tr>
      })}
        {before.sodium && after.sodium && <tr><th>Sodyum (mg) · Dış katkı dahil</th>
          <td title={before.sodium.exactTotal}>{decimal(before.sodium.totalMg)}</td>
          <td title={after.sodium.exactTotal}>{decimal(after.sodium.totalMg)}</td>
        </tr>}
        {before.carbs && after.carbs && after.meals.map((m,i)=><tr key={'carb'+i}>
          <th>{m.at} · {m.name} · KH payı</th>
          <td>{shareText(before.carbs!.meals[i])}</td>
          <td>{shareText(after.carbs!.meals[i])}</td>
        </tr>)}
      </tbody>
    </table>
  </>
}

export function WeekAlternatives({current,options,busy,choose,close,budget,openShopping}:{
  current:Day, options:DayOptions, busy:boolean, choose:(key:string)=>void, close:()=>void
  budget?:bigint|null, openShopping:ShoppingAccess['open']
}) {
  const [selected,setSelected]=useState(0)
  const {counts,alternatives}=options
  const option=alternatives[selected]
  return <section className="metric my-3 wrap-anywhere" aria-label="Gün alternatifleri">
    <h4 className="font-semibold">{options.date} · {counts.available} uygun alternatif</h4>
    <p className="my-1">Mevcut menü bu günün sıralamasında {options.currentRank}. sırada.
      Diğer altı gün korunur. Yalnız gramı değişen içerikler ayrı sayılmaz.</p>
    <p className="muted">Başka günde kullanılan içerik · {counts.used} / Komşu günde tekrar · {counts.adjacent}
      {' / '}Haftalık tekrar sınırı · {counts.limit}</p>
    <p className="muted">Mevcut menü hariç her içerik yalnız ilk uyumsuzlukta sayılır.
      Tekrar denetimi seçtiğin öğünün ilk satırına uygulanır.</p>
    {option ? <>
      <div className="flex flex-wrap gap-2 my-3">
        {alternatives.map(({key,candidate},i)=><button type="button" key={key} disabled={busy}
          aria-pressed={selected===i} onClick={()=>setSelected(i)}>
          {i+1}. seçenek · {summaryNumber(candidate.totals.find(t=>t.code==='energy')!.value)} kcal
        </button>)}
      </div>
      <p>Günlük sıra · {option.rank}. Yalnız değişecek satırlar ve gün toplamları gösteriliyor.
        {counts.available>alternatives.length && ' Uygun seçeneklerin ilk üçü listelendi.'}</p>
      <WeekCostComparison options={options} selected={selected} select={setSelected}
        busy={busy} budget={budget} openShopping={openShopping}/>
      <DayComparison before={current} after={option.candidate} proposal/>
      <ShoppingImpact impact={option.impact}/>
      <p className="my-2">Seçim haftalık önizlemeyi ve alışveriş listesini günceller.
        Hafta değişince ölçüm, fiyat ve bütçe alanları temizlenir.</p>
    </> : <p className="my-2">Diğer altı günü koruyarak bu güne başka içerik seçilemiyor. Hafta değişmedi.</p>}
    <div className="flex flex-wrap gap-2 mt-2">
      {option && <button type="button" className="primary" disabled={busy}
        onClick={()=>choose(option.key)}>Bu seçeneği haftaya al</button>}
      <button type="button" disabled={busy} onClick={close}>Seçenekleri kapat</button>
    </div>
  </section>
}

function ingredientKey(row:Ingredient) {
  return row.fdc+'|'+row.source
}

function quantity(row:Ingredient) {
  return decimal(row.display)+' g'+(row.grams.includes('/') ? ' (tam '+row.grams+' g)' : '')
}

function ShoppingChanges({before,after}:{before:Ingredient[],after:Ingredient[]}) {
  const initial=new Map(before.map(row=>[ingredientKey(row),row]))
  const updated=new Map(after.map(row=>[ingredientKey(row),row]))
  const changed=[...new Set([...initial.keys(),...updated.keys()])].filter(key=>
    initial.get(key)?.grams!==updated.get(key)?.grams)
  if (!changed.length) return <p>Haftalık malzeme miktarları değişmedi.</p>
  return <details className="metric my-2">
    <summary>Alışverişte değişen miktarlar · {changed.length} malzeme</summary>
    {changed.map(key=>{
      const old=initial.get(key), next=updated.get(key)
      const row=old ?? next!
      return <div key={key} className="my-2">
        <strong>{row.name}</strong>
        <p className="muted">FDC {row.fdc} · {row.source}</p>
        <p>{old && next ? quantity(old)+' → '+quantity(next) :
          old ? 'Çıkarıldı · '+quantity(old) : 'Eklendi · '+quantity(row)}</p>
      </div>
    })}
  </details>
}

export function WeekChanges({current,renewal,heldDates,busy,swap}:{
  current:Preview, renewal:Renewal, heldDates:string[], busy:boolean, swap:()=>void
}) {
  const {other,undone}=renewal
  const [before,after]=undone ? [current,other] : [other,current]
  // Compare ranks only within the same date and unchanged search settings.
  const changes=after.candidates.flatMap((day,i)=>before.selection?.[i]===after.selection?.[i]
    ? [] : [{before:before.candidates[i],after:day}])
  const blocked=changes.filter(({after})=>after.date && heldDates.includes(after.date))
  return <div className="my-3 wrap-anywhere">
    <button type="button" disabled={busy || !!blocked.length} onClick={swap}>
      {undone ? 'Yenilemeyi yinele' : 'Son yenilemeyi geri al'}
    </button>
    {!!blocked.length && <p className="mt-2">Bu işlem için önce şu günleri serbest bırak · {blocked.map(
      ({after})=>after.date).join(', ')}</p>}
    <details className="mt-2">
      <summary>Son yenilemeyi karşılaştır · {changes.length} gün</summary>
      <p className="muted my-2">{undone ? 'Önce' : 'Sonra'} sütunundaki hafta seçili.
        Yalnız değişen öğün satırları gösterilir. Geri alma ve yineleme arşivi değiştirmez.</p>
      {changes.map(pair=><details className="metric my-2" key={pair.after.date}>
        <summary>{pair.after.date} · Öğünler ve toplamlar</summary>
        <DayComparison {...pair}/>
      </details>)}
      <ShoppingChanges before={before.shopping ?? []} after={after.shopping ?? []}/>
    </details>
  </div>
}
