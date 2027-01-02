import {useState} from 'react'
import type {Meal} from './Editor'
import type {GeneratedMeal, Preview} from './MenuGenerator'
import {decimal, summaryNumber} from './menuNumbers'

type Bounds = {low:string,high:string}
type Goal = Bounds & {required:boolean}
type Day = {source:string,limits:Bounds[]}
type Week = {dates:string[],day:string,select:(day:string)=>void,goals:Record<string,Goal>}
export type CarbInput = {source:string,scope:boolean,matched:boolean,approved:boolean,days:Record<string,Day>}
export type CarbDistribution = {
  exactGrams:string
  meals:{exactGrams:string,percent:string|null,exactPercent:string|null}[]
}
export const emptyCarbs:CarbInput={source:'',scope:false,matched:false,approved:false,days:{}}

function dayInput(value:CarbInput,day:string,meals:Meal[]):Day {
  return value.days[day] ?? {source:'',limits:meals.map(()=>({low:'',high:''}))}
}

export function carbSettings(input:CarbInput,owner:{client:string,case:string},date:string,meals:Meal[],week?:string[]) {
  const {scope,matched,approved,source}=input
  const base={scope,matched,approved,source,client:owner.client,case:owner.case,profile:'T2',
    code:'carb_total',unit:'g',schedule:meals.map(({name,at})=>({name,at}))}
  if (!week) return {type2Carbs:{...base,date}}
  return {weekType2Carbs:Object.fromEntries(week.map(day=>{
    const row=dayInput(input,day,meals)
    return [day,{...base,date:day,limits:row.limits,source:row.source || source}]
  }))}
}

const filled=(item?:Bounds)=>!!(item?.low.trim() || item?.high.trim())
const targetText=(goal:Goal)=>goal.low ? decimal(goal.low)+(goal.high?'–'+decimal(goal.high):'')+' g' : 'Hedef eksik'

function LimitTable({meals,limits,editLimit,day}:{
  meals:Meal[],limits:(Bounds|undefined)[],day?:string,editLimit:(i:number,side:'low'|'high',text:string)=>void
}) {
  return <table className="w-full table-fixed text-left carb-limits">
    <caption className="text-left font-semibold">{day ? day+' · Ek sınırlar' : 'Öğün sınırlarıyla ortak alanlar'}</caption>
    <thead><tr><th>Öğün</th><th>En az KH (g)</th><th>En çok KH (g)</th></tr></thead>
    <tbody>{meals.map((meal,i)=><tr key={meal.id}>
      <th scope="row" className="wrap-anywhere">{meal.at} · {meal.name}</th>
      {(['low','high'] as const).map(side=><td key={side}>
        <input data-menu-field={day && day+'/carb_total:'+side+':'+(i+1)}
          inputMode="decimal" aria-label={(day?day+' ':'')+`${i+1}. öğün KH ${side==='low'?'alt':'üst'} sınırı`}
          value={limits[i]?.[side] ?? ''} onChange={e=>editLimit(i,side,e.target.value)}/>
      </td>)}
    </tr>)}</tbody>
  </table>
}

export function MenuCarbs({date,name,meals,limits,goal,editLimit,value,change,week,combined}:{
  combined:boolean,
  date:string,name:string,meals:Meal[],limits:(Bounds|undefined)[],goal:Goal,week?:Week,
  editLimit:(index:number,side:'low'|'high',value:string)=>void,
  value?:CarbInput,change:(next?:CarbInput)=>void
}) {
  const days=week?.dates ?? [date]
  const selected=week?.day ?? date
  const row=dayInput(value ?? emptyCarbs,selected,meals)
  const daily=(day:string)=>week?.goals[day] ?? goal
  function missing(day:string) {
    const item=dayInput(value ?? emptyCarbs,day,meals)
    if (!daily(day).low.trim() || !daily(day).required) return 'Zorunlu hedef eksik'
    if (!(item.source || value?.source)?.trim()) return 'Kaynak eksik'
    const i=meals.findIndex((_,i)=>!filled(limits[i]) && !filled(item.limits[i]))
    return i<0 ? '' : (i+1)+'. öğün sınırı eksik'
  }
  const ready=meals.length>0 && days.length===(week?7:1) && days.every(day=>!missing(day))
  function edit(next:Partial<CarbInput>) {
    change({...emptyCarbs,...value,...next,approved:false})
  }
  function editDay(next:Partial<Day>) {
    edit({days:{...value?.days,[selected]:{...row,...next}}})
  }
  return <div className="metric mt-4 text-sm">
    {combined ? <strong>Tip 2 eğitim örneği · Toplam KH dağılımı</strong> :
      <label><input type="checkbox" checked={!!value} onChange={e=>change(e.target.checked ? emptyCarbs : undefined)}/>
        Tip 2 eğitim örneği · {week ? 'Haftalık KH dağılımını dene' : 'Toplam KH dağılımını dene'}</label>}
    {value && !!days.length && <div className="grid grid-cols-1 gap-3 mt-3">
      <strong className="wrap-anywhere">{name} · {week ? days[0]+' – '+days[6] : date}</strong>
      <p>Yukarıdaki Toplam KH hedefini zorunlu olarak işaretle. Her öğün için en az bir sınır gir.
        İki uç da dahildir. Lif çıkarılmaz ve kullanılabilir KH ile boşluk doldurulmaz.</p>
      {week ? <p>Ortak öğün sınırları yedi gün için geçerlidir. Günlük toplamı yukarıdaki
        “Tarihe özel hedefler” alanından değiştirebilirsin.</p> :
        <p>Günlük toplam KH · {targetText(goal)}{goal.required ? ' · Zorunlu' : ' · Zorunlu işaretlenmedi'}</p>}
      <LimitTable meals={meals} limits={limits} editLimit={editLimit}/>
      <label className="flex-wrap">{week?'Ortak KH kaynağı':'KH hedeflerinin kaynağı'}
        <input maxLength={160} value={value.source} placeholder="Kurgusal kaynak · Kişisel bilgi yazma"
          onChange={e=>edit({source:e.target.value})}/>
      </label>
      {week && <>
        <label className="flex-wrap">Ek KH sınırı için tarih
          <select className="w-48" value={selected} onChange={e=>week.select(e.target.value)}>
            {days.map(d=><option key={d} value={d}>{d}</option>)}
          </select>
        </label>
        <p>Ek sınır yalnız seçili gün için aralığı daraltır. Boş alanlarda ortak değerler geçerlidir.
          Hafta başlangıcını değiştirirsen ek sınırlar, kaynaklar ve onaylar temizlenir.</p>
        <LimitTable day={selected} meals={meals} limits={row.limits} editLimit={(i,side,text)=>
          editDay({limits:row.limits.map((v,j)=>i===j ? {...v,[side]:text} : v)})}/>
        <label className="flex-wrap">{selected} KH kaynağı
          <input maxLength={160} placeholder={value.source || 'Ortak kaynak kullanılır'} value={row.source}
            onChange={e=>editDay({source:e.target.value})}/>
        </label>
        <table className="w-full text-left table-fixed wrap-anywhere">
          <caption className="text-left font-semibold">Yedi günün KH hedefleri</caption>
          <thead><tr><th>Tarih</th><th>Günlük KH</th><th>Ek sınır (g)</th><th>Kaynak</th></tr></thead>
          <tbody>{days.map(d=>{
            const item=dayInput(value,d,meals)
            const extra=item.limits.map((v,i)=>filled(v) ? meals[i].name+' '+decimal(v.low || '…')+'–'+decimal(v.high || '…') : '').filter(Boolean)
            return <tr key={d}><th scope="row">{d}</th>
              <td>{targetText(daily(d))}{missing(d) && <strong className="block">{missing(d)}</strong>}</td>
              <td>{extra.join(' · ') || '—'}</td><td>{item.source || value.source || '—'}</td></tr>
          })}</tbody>
        </table>
      </>}
      <label><input type="checkbox" checked={value.scope} onChange={e=>edit({scope:e.target.checked})}/>
        Kurgusal yetişkinde Tip 2 profili doğrulandı. Gebelik, emzirme veya akut hastalık yok.</label>
      <label><input type="checkbox" checked={value.matched} onChange={e=>edit({matched:e.target.checked})}/>
        Öğünlerin sırasını, saatlerini ve toplam KH hedeflerinin gram cinsinden olduğunu kontrol ettim.</label>
      <label><input type="checkbox" checked={value.approved}
        disabled={!ready || !value.scope || !value.matched}
        onChange={e=>change({...value,approved:e.target.checked})}/>
        Bu vaka sürümü ve {week?'yedi tarih':'tarih'} için günlük ve öğünlük KH hedeflerini ve kaynaklarını onayladım.</label>
      <p className="muted">Hedef ve kaynak kullanıcı beyanıdır. Glukoz tahmini veya doz hesabı yapılmaz.
        Editöre yalnız öğünler aktarılır. Denemeyi kapatınca ortak öğün sınırları ve günlük hedefler aramada kalır.
        {week && ' Ek öğün sınırları ve kaynaklar temizlenir.'}</p>
    </div>}
  </div>
}

export function shareText(part:CarbDistribution['meals'][number]) {
  return part.percent===null ? '—' : decimal(part.percent).replace(/^([≈<>]?)/,'$1%')
}

export function WeekCarbs({days}:{days:Preview['candidates']}) {
  const [index,select]=useState(0)
  return <details className="metric my-3">
    <summary>Yedi günün KH dağılımını karşılaştır</summary>
    <label className="my-2 flex-wrap">Karşılaştırılacak öğün
      <select className="max-w-full" value={index} onChange={e=>select(Number(e.target.value))}>
        {days[0].meals.map((m,i)=><option key={i} value={i}>{m.at} · {m.name}</option>)}
      </select>
    </label>
    <table className="w-full table-fixed text-left wrap-anywhere">
      <caption className="text-left">Öğün ve gün toplamları · KH (g)</caption>
      <thead><tr><th>Tarih</th><th>Öğün sınırı</th><th>Öğün</th><th>Gün</th><th>Pay</th></tr></thead>
      <tbody>{days.map(d=>{
        const part=d.carbs!.meals[index]
        const bound=d.carbBounds![index]
        return <tr key={d.date}><th scope="row">{d.date}</th>
          <td>{decimal(bound.low || '…')}–{decimal(bound.high || '…')}</td>
          <td title={part.exactGrams}>{summaryNumber(d.meals[index].amounts!.carb_total)}</td>
          <td title={d.carbs!.exactGrams}>{summaryNumber(d.totals.find(t=>t.code==='carb_total')!.value)}</td>
          <td title={part.exactPercent ?? undefined}>{shareText(part)}</td></tr>
      })}</tbody>
    </table>
  </details>
}

export function CarbResult({report,meals,source,total}:{
  report:CarbDistribution,meals:GeneratedMeal[],source:string,total:string
}) {
  return <div className="metric my-3 wrap-anywhere">
    <strong>Toplam KH dağılımı · {source}</strong>
    <table className="w-full text-left">
      <caption className="text-left">Öğünlerin günlük toplam KH içindeki payı</caption>
      <thead><tr><th>Öğün</th><th>Toplam KH</th><th>Günlük pay</th></tr></thead>
      <tbody>{report.meals.map((part,i)=><tr key={i}>
        <th scope="row">{meals[i].at} · {meals[i].name}</th>
        <td title={part.exactGrams+' g'}>{summaryNumber(meals[i].amounts!.carb_total)} g</td>
        <td title={part.exactPercent ?? undefined}>{shareText(part)}</td>
      </tr>)}</tbody>
      <tfoot><tr><th>Gün toplamı</th><td title={report.exactGrams+' g'}>{summaryNumber(total)} g</td><td/></tr></tfoot>
    </table>
    <p className="muted mt-2">Pay, öğündeki toplam KH gramının adayın günlük toplam KH gramına oranıdır.
      ≈ yaklaşık değeri gösterir. Yuvarlanmış payların toplamı %100’den farklı olabilir.</p>
  </div>
}
