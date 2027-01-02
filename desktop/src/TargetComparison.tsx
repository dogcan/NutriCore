import {useState} from 'react'
import type {Preview} from './MenuGenerator'
import {decimal, labels, summaryNumber} from './menuNumbers'

export type RankReason = {kind:'target',code:string} | {kind:'matches'|'preferredRepeats'|'repeats'|'tie'}

export function explain(reason:RankReason, weekly=false) {
  switch (reason.kind) {
    case 'target': return 'İlk fark '+labels[reason.code]+' hedefinde. İlk alternatif bu hedefe daha yakın.'
    case 'matches': return 'İlk alternatif daha fazla besin tercihini karşılıyor.'
    case 'preferredRepeats': return 'İlk alternatif, öğünü belirtilen besinleri başka öğünlerde daha az tekrarlıyor.'
    case 'repeats': return 'İlk alternatifte öğünler arasında daha az tekrar var.'
    case 'tie': return weekly
      ? 'Hedef uzaklıkları ve tercih ölçütleri aynı. Eşitliği sabit içerik sırası belirledi.'
      : 'Hedef uzaklıkları, tercih ve tekrar sayıları ilk alternatifle aynı. Eşitlikte içerik çeşitliliği ve sabit içerik sırası kullanılır.'
  }
}

type Props = {
  candidates:Preview['candidates'],selected:number,disabled:boolean,select:(index:number)=>void
}

export function TargetComparison(props:Props) {
  const [open,setOpen]=useState(false)
  return <details className="metric goal-comparison mb-3" onToggle={e=>setOpen(e.currentTarget.open)}>
    <summary>{props.candidates[0].date?'Yedi günün hedeflerini karşılaştır':'Alternatiflerin hedeflerini karşılaştır'}</summary>
    {open && <ComparisonTable {...props}/>}
  </details>
}

function ComparisonTable({candidates,selected,disabled,select}:Props) {
  const weekly=!!candidates[0].date
  const columns=candidates[0].totals
  return <>
    <p className="my-2">Sütunlar öncelik sırasındadır. Her hücrede toplam, hedef ve en yakın sınıra göre fark görünür.
      {weekly && ' Her gün kendi hedefleriyle karşılaştırılır.'}</p>
    <div className="overflow-x-auto">
      <table className="w-full text-right">
        <caption className="sr-only">{weekly?'Haftanın hedef farkları':'Alternatiflerin hedef farkları'}</caption>
        <thead><tr>
          <th scope="col" className="text-left">{weekly?'Tarih':'Alternatif'}</th>
          {columns.map(t=><th scope="col" key={t.code}>{labels[t.code]} ({t.unit})</th>)}
        </tr></thead>
        <tbody>{candidates.map((c,i)=><tr key={c.date ?? i} aria-current={i===selected}>
          <th scope="row">
            <label className="whitespace-nowrap cursor-pointer">
              <input type="radio" name="menu-comparison" checked={i===selected} disabled={disabled}
                aria-label={c.date ? c.date+' gününü incele' : (i+1)+'. alternatifi incele'} onChange={()=>select(i)}/>
              {c.date ?? (i+1)+'.'}
            </label>
          </th>
          {columns.map(({code})=>{
            const t=c.totals.find(row=>row.code===code)!
            const target=decimal(t.low)+(t.high!==t.low?'–'+decimal(t.high):'')
            return <td key={code} title={'Toplam '+decimal(t.value)+' · Fark '+decimal(t.difference)}>
              <b>{summaryNumber(t.value)}</b>
              <span className="block muted">Hedef {target}</span>
              <span className="whitespace-nowrap">{t.status}
                {(t.status==='altında' || t.status==='üstünde') &&
                  ' ('+(t.status==='üstünde'?'+':'')+summaryNumber(t.difference)+')'}</span>
            </td>
          })}
        </tr>)}</tbody>
      </table>
    </div>
    {!weekly && candidates.map((c,i)=>c.rankReason && <p key={i} className="mt-2">
      <b>{i+1}. alternatif</b> · {explain(c.rankReason)}
    </p>)}
    <p className="muted mt-2">Hedefte fark sıfırdır. Sıralama ve sınır denetimi gösterim için yuvarlamadan önce yapılır.</p>
  </>
}
