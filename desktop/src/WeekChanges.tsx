import {useState} from 'react'
import type {GeneratedMeal, Preview} from './MenuGenerator'
import type {Basis, Ingredient, ShoppingAccess, ShoppingItem} from './WeekShopping'
import {OptionPurchase, WeekCostComparison, type WeekCost} from './WeekCostComparison'
import {decimal, labels, summaryNumber} from './menuNumbers'
import {shareText} from './MenuCarbs'
import {MenuReview} from './MenuReview'
import {ShoppingImpact, type Impact} from './ShoppingImpact'

export type Renewal = {other:Preview, undone:boolean}
type Day = Preview['candidates'][number]
type Line = GeneratedMeal['lines'][number]
type RankedDay = {rank:number,candidate:Day}
type DayOption = RankedDay & {key:string,impact:Impact,cost:WeekCost}
type Block = {
  count:number,rank:number,line:Omit<Line,'original'>,used:string|null,adjacent:string[],limit:string[]
  changes:{meal:string,row:number,line:Omit<Line,'original'>}[]
  exchange:'held'|'missing'|'repeat'|'available'|null
}
export type DayOptions = {
  date:string, currentRank:number,
  counts:{used:number, adjacent:number, limit:number, available:number},
  currentCost:WeekCost
  alternatives:DayOption[]
  meal?:string, blocked?:Block[], swapCount?:number
  swaps?:(DayOption & {partner:{rank:number,candidate:Day & {date:string}}})[]
}

function lineText(line:Omit<Line,'original'>) {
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

const exchangeText={
  held:'Sabit günle değişim yapılamaz.',
  missing:'Mevcut içerik o tarihin günlük koşullarına uymuyor.',
  repeat:'İki gün değişse de tekrar koşulları sağlanmıyor.',
  available:'Karşılıklı değişim mümkün.'
}

function BlockedDays({options,heldDates}:{options:DayOptions,heldDates:string[]}) {
  const {blocked,meal}=options
  if (!blocked) return null
  if (!blocked.length) return options.counts.available ? null :
    <p className="my-2">Günlük koşulları sağlayan tek içerik zaten bu tarihte seçili.</p>
  const dates=(values:string[])=>values.map(d=>heldDates.includes(d)?d+' (sabit)':d).join(', ')
  return <details className="my-3 rounded-lg bg-[var(--surface)] p-3">
    <summary>Hangi günler engel oluyor? · {blocked.reduce((n,b)=>n+b.count,0)} içerik</summary>
    <p className="muted mt-2">İlk satırdaki besin veya tarif ve engeller aynıysa içerikler birlikte sayılır.
      Her grupta günlük sıralamadaki ilk örnek gösterilir. Bir içerik birden çok koşula takılabilir.</p>
    <table className="w-full text-left table-fixed" aria-label="Tek gün değişimini engelleyen tarihler">
      <thead><tr><th className="w-2/5">{meal} · İlk satır</th><th>Çakışan tarihler</th></tr></thead>
      <tbody>{blocked.map(row=><tr key={row.rank}>
        <th scope="row">{lineText(row.line)}
          <span className="muted block font-normal">{row.count} içerik · Örnek sıra {row.rank}</span>
          {!!row.changes.length && <details className="font-normal mt-1">
            <summary>Örnekte değişenler</summary>
            <p className="muted mt-1">Yalnız besin veya tarifi değişen satırlar</p>
            {row.changes.map((change,i)=><p key={i} className="mt-1">
              {change.meal} · {change.row}. satır · {lineText(change.line)}
            </p>)}
          </details>}
        </th>
        <td>
          {row.used && <p>Aynı günlük içerik · {dates([row.used])}</p>}
          {!!row.adjacent.length && <p>Art arda tekrar · {dates(row.adjacent)}</p>}
          {!!row.limit.length && <p>Tekrar sınırı dolu · {dates(row.limit)}</p>}
          {row.exchange && <p className="mt-1 font-semibold">{exchangeText[row.exchange]}</p>}
        </td>
      </tr>)}</tbody>
    </table>
  </details>
}

export function WeekAlternatives({current,days,heldDates,options,busy,choose,close,budget,openShopping,reprice}:{
  current:Day, days:Day[], heldDates:string[], options:DayOptions & {extraBases:Basis[]}, busy:boolean
  choose:(key:string,swapDate?:string)=>void, close:()=>void
  budget?:bigint|null, openShopping:ShoppingAccess['open']
  reprice:(bases:Basis[])=>Promise<boolean>
}) {
  const [selected,setSelected]=useState(0)
  const [editing,setEditing]=useState<ShoppingItem>()
  const {counts,swaps}=options
  const alternatives=options.alternatives.length ? options.alternatives : swaps ?? []
  const option=alternatives[selected]
  const partner=swaps?.[selected]?.partner
  const other=partner && days.find(day=>day.date===partner.candidate.date)
  return <section className="metric my-3 wrap-anywhere" aria-label="Gün alternatifleri">
    <h4 className="font-semibold">{options.date} · {counts.available} uygun alternatif (tek gün)</h4>
    <p className="my-1">Mevcut menü bu günün sıralamasında {options.currentRank}. sırada.
      Tek gün seçiminde diğer altı gün korunur. Yalnız gramı değişen içerikler ayrı sayılmaz.</p>
    <p className="muted">Başka günde kullanılan içerik · {counts.used} / Komşu günde tekrar · {counts.adjacent}
      {' / '}Haftalık tekrar sınırı · {counts.limit}</p>
    <p className="muted">Mevcut menü hariç her içerik yalnız ilk uyumsuzlukta sayılır.
      Tekrar denetimi seçtiğin öğünün ilk satırına uygulanır.</p>
    <BlockedDays options={options} heldDates={heldDates}/>
    {partner && <>
      <strong>İki günün içeriğini değiştir · {options.swapCount} uygun tarih</strong>
      <p>Tek gün değiştirilemiyor. İki günün içerikleri yer değiştirebilir. Her gün kendi hedeflerini korur,
        gramlar yeniden hesaplanır. Sabit günler dahil diğer beş gün korunur.
        {(options.swapCount ?? 0)>alternatives.length && ' Günlük sıraya göre ilk üç tarih gösterildi.'}</p>
    </>}
    {option ? <>
      <div className="flex flex-wrap gap-2 my-3">
        {alternatives.map(({key,candidate},i)=><button type="button" key={key} disabled={busy || !!editing}
          aria-pressed={selected===i} onClick={()=>setSelected(i)}>
          {i+1}. seçenek · {swaps?.[i]?.partner.candidate.date ?? summaryNumber(candidate.totals.find(t=>t.code==='energy')!.value)+' kcal'}
        </button>)}
      </div>
      <p>{!partner && 'Günlük sıra · '+option.rank+'. '}Karşılaştırma değişecek satırları ve gün toplamlarını gösterir.
        {counts.available>alternatives.length && ' Uygun seçeneklerin ilk üçü listelendi.'}</p>
      {editing && <OptionPurchase item={editing} bases={options.extraBases} busy={busy}
        reprice={reprice} close={()=>setEditing(undefined)}/>}
      <div hidden={!!editing}>
        <WeekCostComparison options={{...options,alternatives}} selected={selected} select={setSelected}
          busy={busy} budget={budget} openShopping={openShopping} edit={setEditing}/>
        {partner && <strong>{options.date} · Günlük sıra {option.rank}</strong>}
        <DayComparison before={current} after={option.candidate} proposal/>
        <MenuReview day={option.candidate} rank={option.rank} date={options.date} proposal/>
        {partner && other && <>
          <strong>{other.date} · Günlük sıra {partner.rank}</strong>
          <DayComparison before={other} after={partner.candidate} proposal/>
          <MenuReview day={partner.candidate} rank={partner.rank} date={partner.candidate.date} proposal/>
        </>}
        <ShoppingImpact impact={option.impact}/>
      </div>
      <p className="my-2">Seçim haftalık önizlemeyi ve alışveriş listesini günceller.
        Hafta değişince ölçüm, fiyat ve bütçe alanları temizlenir.</p>
    </> : <p className="my-2">Diğer altı günü koruyarak bu güne başka içerik seçilemiyor. Hafta değişmedi.
      {options.swapCount===0 && ' Serbest bir günle karşılıklı içerik değişimi de mümkün değil.'}</p>}
    <div className="flex flex-wrap gap-2 mt-2">
      {option && <button type="button" className="primary" disabled={busy || !!editing || (!!partner && !other)}
        onClick={()=>choose(option.key,partner?.candidate.date)}>
        {partner ? 'İki günü haftada değiştir' : 'Bu seçeneği haftaya al'}</button>}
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
