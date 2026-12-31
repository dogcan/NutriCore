import {useCallback, useEffect, useLayoutEffect, useRef, useState} from 'react'
import {createPortal} from 'react-dom'
import {message, request, type Owner} from './api'
import {CostSummary, PurchaseResult, WeekShopping, type Ingredient, type Purchase} from './WeekShopping'
import {decimal,labels,summaryNumber} from './menuNumbers'

type Day = {
  id:string, date:string, totals:Record<string,string>,
  targets?:Record<string,{low:string,high:string}>,
  meals:{name:string, at:string, lines:{name:string, grams:string}[]}[]
}
type Week = {days:Day[], shopping:Ingredient[], budget?:bigint|null}

function Totals({day}:{day:Day}) {
  return <><p className="my-2">{Object.entries(labels).map(([code,label],i)=>{
    const value=day.totals[code]
    return <span key={code} title={value && decimal(value)}>{i>0 && ' · '}{label}{' '}
      {value ? summaryNumber(value) : '—'} {code==='energy'?'kcal':'g'}</span>
  })}</p>
    {day.targets && <p className="my-2">Karşılaştırma hedefleri
      {Object.entries(labels).map(([code,label])=>{
        const target=day.targets?.[code]
        return target && <span key={code}> · {label} {decimal(target.low)}
          {target.high!==target.low && '–'+decimal(target.high)} {code==='energy'?'kcal':'g'}</span>
      })}</p>}
  </>
}

function WeekReport({week,title,close}:{week:Week,title:string,close:()=>void}) {
  const [shopping,setShopping]=useState(false)
  const modal=useRef<HTMLDivElement>(null)
  useLayoutEffect(()=>{
    const root=document.getElementById('root')!
    const wasInert=root.inert
    root.inert=true
    function keydown(e:KeyboardEvent) {
      if (e.key==='Escape' && !e.isComposing) {
        e.preventDefault()
        close()
      }
      if ((e.ctrlKey || e.metaKey) && ['z','y'].includes(e.key.toLowerCase())) {
        e.preventDefault()
        e.stopImmediatePropagation()
      }
    }
    window.addEventListener('keydown',keydown,true)
    return ()=>{
      window.removeEventListener('keydown',keydown,true)
      root.inert=wasInert
    }
  },[close])
  const range=week.days[0].date+' – '+week.days[6].date
  const purchases=week.shopping.filter(row=>row.purchase).length
  function change(value:boolean) {
    setShopping(value)
    modal.current?.scrollTo(0,0)
  }
  return createPortal(<div ref={modal} role="dialog" aria-modal="true" aria-label="Haftalık çıktı"
    className="progress-report visits week-report">
    <article>
      <div className="report-tools">
        <button type="button" autoFocus onClick={close}>Arşive dön</button>
        <nav aria-label="Çıktı türü">
          <button aria-pressed={!shopping} onClick={()=>change(false)}>Yedi günlük plan</button>
          <button aria-pressed={shopping} onClick={()=>change(true)}>Alışveriş listesi</button>
        </nav>
        <button className="primary" onClick={()=>window.print()}>Yazdır / PDF kaydet</button>
      </div>
      {shopping ? <section>
        <div className="report-heading">
          <h1>NutriCore · Alışveriş listesi</h1>
          <p>{title} · {range} · İlk sürümler · {week.shopping.length} malzeme</p>
        </div>
        <p className="muted mb-3">Kurgusal eğitim örneği. Miktarlar katalogdaki hazırlama biçimine aittir.
          {purchases ? ' '+purchases+' malzemede çiğ alım hesabı bu oturumda girilen ölçüme dayanır.' :
            ' Çiğ alım ve paket sayısı hesaplanmadı.'} ≈ yaklaşık miktarı gösterir.</p>
        <CostSummary rows={week.shopping} limit={week.budget}/>
        <table>
          <colgroup><col/><col/><col style={{width:'21%'}}/></colgroup>
          <thead><tr><th>Malzeme</th><th>Kaynak ve hazırlama</th><th>Net gram</th></tr></thead>
          <tbody>{week.shopping.map(r=><tr key={r.fdc+'|'+r.source}>
            <td>{r.name}{r.name!=='FDC '+r.fdc && <small className="block">FDC {r.fdc}</small>}</td>
            <td>{r.source}{r.purchase && <PurchaseResult value={r.purchase}/>}</td><td>{decimal(r.display)}
              {r.grams.includes('/') && <small className="block">Tam {r.grams}</small>}</td>
          </tr>)}</tbody>
        </table>
      </section> : week.days.map((day,i)=><section className="week-day" key={day.id}>
        <div className="report-heading">
          <h1>NutriCore · {day.date} · {i+1}/7</h1>
          <p>{title} · {range} · Plan v1</p>
          <Totals day={day}/>
        </div>
        <p className="muted mb-3">Kurgusal eğitim örneği. Hastalık profili ve alerjen denetimi yapılmadı.
          Gün toplamları gösterimde yuvarlanır. — veri yok.</p>
        <table>
          <colgroup><col style={{width:'23%'}}/><col/><col style={{width:'16%'}}/></colgroup>
          <thead><tr><th>Öğün</th><th>{day.date} · Besin veya tarif</th><th>Net gram</th></tr></thead>
          <tbody>{day.meals.flatMap((meal,m)=>meal.lines.map((line,j)=>
            <tr key={m+'-'+j}><td>{meal.at} · {meal.name}</td><td>{line.name}</td><td>{decimal(line.grams)}</td></tr>
          ))}</tbody>
        </table>
      </section>)}
    </article>
  </div>,document.body)
}

export function ArchivedWeek({owner,id,title,open}:{owner:Owner,id:string,title:string,open:(key:string)=>void}) {
  const [week,setWeek]=useState<Week>()
  const [error,setError]=useState('')
  const [report,setReport]=useState<Week>()
  const trigger=useRef<HTMLButtonElement>(null)
  const closeReport=useCallback(()=>{
    setReport(undefined)
    requestAnimationFrame(()=>trigger.current?.focus())
  },[])
  useEffect(()=>{
    let active=true
    request<Week>('plan_week',{client:owner.client,case:owner.case,id})
      .then(data=>{if(active) setWeek(data)})
      .catch(e=>{if(active) setError(message(e))})
    return ()=>{active=false}
  },[id,owner.client,owner.case])
  if(error) return <p role="alert">{error}</p>
  if(!week) return <p role="status">Kayıtlı hafta okunuyor…</p>
  return <section className="metric my-4 text-sm wrap-anywhere">
    <h4>{week.days[0].date} – {week.days[6].date}</h4>
    <p className="muted my-2">İlk kayıttaki yedi gün gösteriliyor. Sonraki günlük sürümler bu listeyi değiştirmez.
      Bir günü incelemek için tarihi seç. Günü açarsan editörün içeriği değişir.</p>
    <button ref={trigger} type="button" onClick={()=>setReport(week)}>Haftalık çıktı önizlemesi</button>
    {report && <WeekReport week={report} title={title} close={closeReport}/>}
    {week.days.map(day=><details key={day.id} className="py-2">
      <summary>{day.date} · {day.totals.energy ? summaryNumber(day.totals.energy) : '—'} kcal</summary>
      <Totals day={day}/>
      {day.meals.map((meal,i)=><div key={i} className="my-2">
        <strong>{meal.at} · {meal.name}</strong>
        {meal.lines.map((line,j)=><p key={j}>{line.name} · {line.grams.replace('.',',')} g</p>)}
      </div>)}
      <button type="button" aria-label={day.date+' gününü aç'} onClick={()=>open(day.id)}>Günü aç</button>
    </details>)}
    <WeekShopping rows={week.shopping} scope={id}
      onBudget={budget=>setWeek(prev=>prev && {...prev,budget})}
      calculate={basis=>request<Purchase>('plan_week_purchase',{client:owner.client,case:owner.case,id,basis})}
      publish={(row,purchase)=>setWeek(prev=>prev && {...prev,shopping:prev.shopping.map(r=>
        r.fdc===row.fdc && r.source===row.source ? {...r,purchase} : r)})}/>
  </section>
}
