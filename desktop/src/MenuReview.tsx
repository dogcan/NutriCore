import {useState} from 'react'
import type {Preview} from './MenuGenerator'
import type {SodiumLimit} from './MenuSodium'
import {shareText} from './MenuCarbs'
import {decimal, labels} from './menuNumbers'
import {explain, type RankReason} from './TargetComparison'

type Day = Preview['candidates'][number]
type MealName = {name:string, at:string}
type Check = {
  key:string, card:string, meal:number|null, code:string, unit:string,
  sign:string, limit:string, value:string, gap:string
}
export type Conflict = (Check & {count:number})[]
export type Review = {
  againstDailyFirst?:RankReason
  priorities:{code:string, unit:string, required:boolean, distance:string, firstDistance:string}[]
  checks:Check[]
}

function Limits({rows,meals,day}:{rows:(Check & {count?:number})[],meals:MealName[],day?:Day}) {
  if (!rows.length) return null
  return <table className="w-full table-fixed text-left my-3">
    <caption className="text-left font-semibold">{day?'Karşılanan sınırlar':'Tek ihlalde en yakın değerler'}</caption>
    <thead><tr><th>Kapsam</th><th>Koşul</th><th>Miktar</th><th>Sınıra uzaklık</th></tr></thead>
    <tbody>{rows.map(r=>{
      const meal=r.meal ? meals[r.meal-1] : undefined
      const part=r.meal && r.code==='carb_total' ? day?.carbs?.meals[r.meal-1] : undefined
      const sign=r.sign==='<='?'≤':r.sign==='>='?'≥':r.sign
      return <tr key={r.key}>
        <th scope="row">{meal ? meal.at+' · '+meal.name : 'Gün'}
          <span className="block muted">{r.card}</span>
          {r.count!==undefined && <span className="block muted">{r.count.toLocaleString('tr-TR')} birleşim</span>}</th>
        <td>{r.code==='na'?'Toplam sodyum':labels[r.code]}
          <span className="block">{sign} {decimal(r.limit)} {r.unit}</span></td>
        <td>{decimal(r.value)} {r.unit}
          {part && <span className="block muted" title={part.exactPercent ?? undefined}>Pay {shareText(part)}</span>}</td>
        <td>{r.gap==='0' ? day?'Sınırda':'Eşitlik kabul edilmiyor' : decimal(r.gap)+' '+r.unit}</td>
      </tr>
    })}</tbody>
  </table>
}

function Sources({carbs,sodium}:{carbs?:string,sodium?:SodiumLimit}) {
  return <>
    {carbs && <p>KH-04 · {carbs}</p>}
    {sodium && <p>NA-03 · {sodium.source} · Toplama {decimal(sodium.outsideMg)} mg plan dışı sodyum dahil.</p>}
  </>
}

export function ProfileConflict({result,meals,date}:{result:Preview,meals:MealName[],date:string}) {
  const [open,setOpen]=useState(false)
  const rows=result.profileConflict
  const overlaps=result.carbOverlaps
  if (!rows) return null
  return <details className="metric my-3 wrap-anywhere" onToggle={e=>setOpen(e.currentTarget.open)}>
    <summary>{result.failedDate ?? date} · Çelişen sodyum ve KH sınırlarını incele</summary>
    {open && <>
      <p className="my-2">Bu sonuç yalnızca taranan, verileri tam birleşimler için geçerli. Sınırlar değiştirilmedi.</p>
      <Sources carbs={result.carbSource} sodium={result.sodium}/>
      <Limits rows={rows} meals={meals}/>
      <p>En yakın değerler yalnız tek sınırı ihlal eden birleşimlerden alınır.</p>
      {overlaps && <>
        <table className="w-full table-fixed text-left my-3">
          <caption className="text-left font-semibold">KH-04 · Birlikte ihlal edilen toplam KH sınırları</caption>
          <thead><tr><th>Karşılanmayan koşullar</th><th className="w-1/4">Birleşim sayısı</th></tr></thead>
          <tbody>{overlaps.groups.map(group=><tr key={group.bounds.map(b=>b.key).join('|')}>
            <th scope="row">{group.bounds.map(b=>{
              const meal=b.meal ? meals[b.meal-1] : undefined
              return <span key={b.key} className="block">{meal ? meal.at+' · '+meal.name : 'Gün'} {b.sign==='>='?'≥':'≤'} {decimal(b.limit)} g</span>
            })}</th>
            <td>{group.count.toLocaleString('tr-TR')}</td>
          </tr>)}</tbody>
        </table>
        {overlaps.remaining>0 && <p>En sık görülen beş grup gösteriliyor. Diğer gruplarda {overlaps.remaining.toLocaleString('tr-TR')} birleşim var.</p>}
        <p>Her satırdaki birleşimler o satırın tüm KH sınırlarını ihlal etti. Sodyum ve diğer zorunlu koşulları karşıladı. Her birleşim bir kez sayıldı.</p>
      </>}
    </>}
  </details>
}

export function MenuReview({day,rank,date,carbs=day.carbSource,sodium=day.sodiumLimit,proposal=false}:{
  day:Day,rank:number,date:string,carbs?:string,sodium?:SodiumLimit,proposal?:boolean
}) {
  const [open,setOpen]=useState(false)
  const review=day.review
  if (!review) return null
  const reason=review.againstDailyFirst ?? day.rankReason
  const locked=day.meals.filter(m=>m.locked && m.changedRow===undefined).map(m=>m.name)
  const partial=day.meals.filter(m=>m.changedRow!==undefined)
  return <details className="metric my-3 wrap-anywhere" onToggle={e=>setOpen(e.currentTarget.open)}>
    <summary>{proposal?'Önerilen değişimin gerekçeleri':'Menü seçim gerekçeleri'} · {date}</summary>
    {open && <>
      <p className="my-2">Günlük sıra · {rank}. {reason && explain(reason,!!day.date)}</p>
      {day.date && <p>Karşılaştırma aynı günün ilk adayıyla yapılır. Haftalık seçimde diğer günlerin içerikleri ve tekrar sınırı da dikkate alınır.</p>}
      <table className="w-full table-fixed text-left my-3">
        <caption className="text-left font-semibold">Hedef aralığına uzaklık</caption>
        <thead><tr><th>Öncelik</th><th>Günlük hedef</th><th>Bu aday</th>{reason && <th>İlk aday</th>}</tr></thead>
        <tbody>{review.priorities.map((p,i)=>{
          const target=day.totals.find(t=>t.code===p.code)
          return <tr key={p.code}>
            <th scope="row">{i+1}. {labels[p.code]}</th>
            <td>{target && <span className="block">{decimal(target.low)}
              {target.low!==target.high && '–'+decimal(target.high)} {p.unit}</span>}
              <span className="muted">{p.required?'Zorunlu':'Sıralama'}</span></td>
            <td>{decimal(p.distance)} {p.unit}</td>{reason && <td>{decimal(p.firstDistance)} {p.unit}</td>}
          </tr>
        })}</tbody>
      </table>
      <p>Aralık içindeki uzaklık sıfırdır. İlk farklı uzaklık sıralamayı belirler. Eşitlikte besin tercihleri değerlendirilir.</p>
      {!!locked.length && <p>Kilitli öğünler · {locked.join(', ')}</p>}
      {partial.map((m,i)=><p key={i}>{m.name} · Yalnız {m.changedRow!+1}. satır değişebilir.</p>)}
      {!!day.matched.length && <p>Karşılanan tercihler · {day.matched.map(id=>'FDC '+id).join(', ')}</p>}
      {carbs && sodium && <p className="my-2 font-semibold">BİR-01 · Aynı aday iki profilin sınırlarını da karşıladı.</p>}
      <Sources carbs={carbs} sodium={sodium}/>
      <Limits rows={review.checks} meals={day.meals} day={day}/>
      {day.carbs && <p>Pay, öğündeki toplam KH miktarının bu adayın günlük toplam KH miktarına oranıdır.</p>}
      <p className="muted mt-2">Bu açıklama önizlemeye aittir. Plan kaydına eklenmez.</p>
    </>}
  </details>
}
