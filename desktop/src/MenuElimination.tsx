import {ArrowUpRight} from 'lucide-react'
import type {Meal} from './Editor'
import {decimal, labels} from './menuNumbers'

export type FailedBound = {key:string, code:string, unit:string, sign:string, limit:string}
type Example = {
  count:number
  lines:{name:string, fdc:string|null, recipe:number|null, revision:number|null, grams:string, fixed:boolean}[]
  bounds:(FailedBound & {value:string})[]
}
export type Elimination = {
  mealRejected:number, dailyRejected:number
  meals:{meal:number, eligible:number, missing:number, groups:Example[], remaining:number}[]
  dailyGroups:{count:number, bounds:(FailedBound & {low:string, high:string})[]}[]
  remaining:number
}
type Props = {
  report:Elimination, meals:Meal[], incomplete:number, date:string
  inspect:(meal:number|null, bound?:FailedBound)=>void
}
const fmt=(n:number)=>n.toLocaleString('tr-TR')

function BoundLink({bound,open}:{bound:FailedBound,open:()=>void}) {
  const sign=bound.sign==='>='?'≥':bound.sign==='<='?'≤':bound.sign
  const name=bound.code==='na'?'Besinlerden sodyum':labels[bound.code]
  const text=name+' '+sign+' '+decimal(bound.limit)+' '+bound.unit
  return <button type="button" className="limit-link" aria-label={text+' sınırını incele'} onClick={open}>
    {text} <ArrowUpRight aria-hidden="true"/>
  </button>
}

export function MenuElimination({report,meals,incomplete,date,inspect}:Props) {
  const {mealRejected,dailyRejected,dailyGroups}=report
  const blocked=report.meals.filter(row=>!row.eligible)
  return <div className="metric my-3 wrap-anywhere" role="region" aria-label="Eleme adımları">
    <strong>{date} · Birleşimler nerede elendi?</strong>
    <dl className="elimination-counts">
      <div><dt>Eksik veri</dt><dd>{fmt(incomplete)}</dd></div>
      <div><dt>Öğün sınırları</dt><dd>{fmt(mealRejected)}</dd></div>
      <div><dt>Günlük sınırlar</dt><dd>{fmt(dailyRejected)}</dd></div>
    </dl>
    <p>Her birleşim ilk elendiği adımda bir kez sayıldı.</p>
    {blocked.length>0 && <p className="mt-2 font-semibold">Günlük denetime geçilemedi.
      {' '}Şu öğünlerde tam verili ve öğün sınırlarını karşılayan seçenek kalmadı
      {' · '}{blocked.map(({meal})=>meals[meal-1].at+' '+meals[meal-1].name).join(', ')}</p>}
    {report.meals.map(row=>{
      const meal=meals[row.meal-1]
      const title=meal.at+' · '+meal.name
      return <details key={row.meal} open={!row.eligible} className="elimination-detail">
        <summary>{title} · {fmt(row.eligible)} seçenek öğün denetimini geçti</summary>
        {row.missing>0 && <p className="mt-2">{fmt(row.missing)} seçenek için veri eksik. Kaynakları aşağıda inceleyebilirsin.</p>}
        {!!row.groups.length && <>
          <table className="w-full text-left table-fixed">
            <caption className="text-left my-2">{title} · Öğün sınırında elenen seçenekler</caption>
            <thead><tr><th>Örnek porsiyon</th><th>Koşul ve örnekteki miktar</th><th className="w-20 text-right">Seçenek</th></tr></thead>
            <tbody>{row.groups.map((group,i)=><tr key={i}>
              <th scope="row">{group.lines.map((line,j)=><div key={j}>
                {line.name} · {decimal(line.grams)} g
                <span className="block muted font-normal">
                  {line.fdc?'FDC '+line.fdc:'Tarif '+line.recipe+' v'+line.revision}{line.fixed && ' · Sabit satır'}
                </span>
              </div>)}</th>
              <td>{group.bounds.map(b=><div key={b.key}>
                <BoundLink bound={b} open={()=>inspect(row.meal,b)}/>
                {decimal(b.value)} {b.unit}
              </div>)}</td>
              <td className="text-right">{fmt(group.count)}</td>
            </tr>)}</tbody>
          </table>
          <p className="my-2 muted">Aynı koşulları kaçıran seçenekler bir satırda. Tek koşulda sınıra en yakın,
            birden çok koşulda ilk elenen örnek gösterilir.</p>
          {row.remaining>0 && <p>Diğer gruplarda {fmt(row.remaining)} öğün seçeneği var.</p>}
        </>}
        <button type="button" className="mt-2" onClick={()=>inspect(row.meal)}>
          {meal.name} seçeneklerini aç <ArrowUpRight aria-hidden="true"/>
        </button>
      </details>
    })}
    {!!dailyGroups.length && <details className="elimination-detail" open>
      <summary>Öğünleri geçen {fmt(dailyRejected)} birleşim hangi günlük sınırları kaçırdı?</summary>
      <table className="w-full text-left table-fixed">
        <caption className="sr-only">Günlük koşullarda elenen birleşimler</caption>
        <thead><tr><th>Karşılanmayan koşullar</th><th>Gruptaki en az – en çok</th>
          <th className="w-20 text-right">Birleşim</th></tr></thead>
        {dailyGroups.map((group,i)=><tbody key={i}>{group.bounds.map((b,j)=><tr key={b.key}>
          <th scope="row"><BoundLink bound={b} open={()=>inspect(null,b)}/></th>
          <td>{decimal(b.low)}{b.low!==b.high && '–'+decimal(b.high)} {b.unit}</td>
          {j===0 && <td rowSpan={group.bounds.length} className="text-right font-semibold">{fmt(group.count)}</td>}
        </tr>)}</tbody>)}
      </table>
      {report.remaining>0 && <p>Diğer gruplarda {fmt(report.remaining)} birleşim var.</p>}
      <p className="mt-2 muted">Aynı günlük koşulları kaçıran birleşimler bir grupta sayılır.
        Ögelerin uç değerleri farklı birleşimlere ait olabilir. Aradaki her miktar seçilemeyebilir.</p>
      {dailyGroups.some(group=>group.bounds.some(b=>b.code==='na')) &&
        <p className="mt-2 muted">Besinlere kalan sodyum sınırı, günlük sınırdan plan dışı katkı çıkarılarak hesaplandı.
          Bağlantı günlük sodyum beyanını açar.</p>}
    </details>}
    <p className="mt-2 muted">Sınırı incelemek için adına tıkla. Bir değeri değiştirirsen yeniden onay gerekir.</p>
  </div>
}
