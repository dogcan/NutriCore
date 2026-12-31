import { useEffect, useRef, useState } from 'react'
import { ArrowDown, ArrowUp, Copy, GripVertical, Plus, Redo2, Search, Trash2, Undo2, X } from 'lucide-react'
import { Diabetes } from './Diabetes'
import { Optimize } from './Optimize'
import { MenuGenerator, type GeneratedMeal } from './MenuGenerator'
import { PlanReview } from './PlanReview'
import { Kidney } from './Kidney'
import { PlanArchive } from './PlanArchive'
import { message, request, useOwner } from './api'

type Food = {fdc?:string, recipe?:number, revision?:number, name:string, original?:string}
type Row = Food & {id:number, grams:string, snapshot?:{id:string,meal:number,line:number}}
export type Meal = {id:number, name:string, at:string, lines:Row[]}
type Nutrient = {code:string, name:string, unit:string, value:string|null, gaps:number[]}
type Report = {
  nutrients:Nutrient[], meals:Nutrient[][], shares:string[]|null, targetError?:string,
  targets?:{code:string, unit:string, low:string, high:string, status:string,
    difference:string|null, percent:string|null}[]
}

let counter = 0
function meal(name:string, at=''):Meal {
  return {id:++counter, name, at, lines:[]}
}

function amount(n?:Nutrient) {
  if (!n || n.value === null) return '—'
  const value = Number(n.value)
  if (n.gaps.length) return '≥' + n.value.replace('.', ',')
  if (value > 0 && value < 0.0001) return '<0,0001'
  return value.toLocaleString('tr-TR',{maximumFractionDigits:4})
}

type Goal = NonNullable<Report['targets']>[number]

function TargetGauge({goal,nutrient}:{goal:Goal,nutrient?:Nutrient}) {
  if (goal.difference == null || nutrient?.value == null || nutrient.gaps.length) return null
  const low = Number(goal.low), high = Number(goal.high), value = Number(nutrient.value)
  // Scale only the drawing. Decimal comparisons and differences come from Python.
  const end = Math.max(high,value)
  if (!Number.isFinite(end) || end <= 0) return null
  const position = (v:number) => v/end*100+'%'
  return <div className="goal-scale" aria-hidden="true">
    <span className="goal-band" style={{left:position(low),width:position(high-low)}}/>
    <span className="goal-value" style={{left:position(value)}}/>
  </div>
}

function Totals({report, meals}:{report:Report, meals:Meal[]}) {
  return <section aria-live="polite">
    <h3>Gün toplamı</h3>
    <div className="grid grid-cols-2 gap-3 my-4">
      {Object.entries({energy:'Enerji',carb_total:'Toplam KH',protein:'Protein',fat:'Yağ'}).map(([code,name]) => {
        const n = report.nutrients.find(r => r.code === code)
        return <div className="metric" key={code}><span>{name}</span><strong>{amount(n)} {n?.unit}</strong></div>
      })}
    </div>
    {report.targetError && <p role="alert">Hedef karşılaştırılamadı. {report.targetError}</p>}
    {!report.targetError && !report.targets?.length &&
      <p className="muted text-xs mb-4">Bu menüde kayıtlı hedef yok. Karşılaştırma için hedef içeren bir plan aç.</p>}
    {!!report.targets?.length && <div className="mb-4">
      <h4 className="font-semibold">Kayıtlı hedeflerle karşılaştırma</h4>
      <p className="muted text-xs">Çizgi veya bant kayıtlı hedefi, nokta gün toplamını gösterir. Her ölçek sıfırdan başlar.</p>
      {report.targets.map(t => {
        const n = report.nutrients.find(item => item.code === t.code)
        const goal = t.low === t.high ? t.low : t.low+'–'+t.high
        return <div key={t.code} data-goal={t.code} className="my-3 text-sm wrap-anywhere">
          <strong>{n?.name ?? t.code} · {amount(n)} {t.unit}</strong>
          <TargetGauge goal={t} nutrient={n}/>
          <p>Hedef {goal.replaceAll('.',',')} {t.unit} · {t.status}</p>
          {t.difference != null && <p>Fark {t.difference.replace('.',',')} {t.unit}
            {t.percent != null && ' · %'+Number(t.percent).toLocaleString('tr-TR',{maximumFractionDigits:4})}</p>}
        </div>
      })}
    </div>}
    <h4 className="font-semibold">Enerji dağılımı</h4>
    {report.shares ? report.shares.map((share,i) =>
      <div key={meals[i].id} className="my-3">
        <div className="flex justify-between gap-2 text-sm"><span>{meals[i].name}</span><span>%{Number(share).toFixed(1).replace('.',',')}</span></div>
        <div className="track"><div style={{width:share+'%'}}/></div>
      </div>) : <p>Enerji eksik veya toplam sıfır.</p>}
    <p className="muted text-xs my-4">≥ Bilinen katkı · — Veri yok</p>
    <details><summary>Tüm ögeler ({report.nutrients.length})</summary>
      {report.nutrients.map(n => <div key={n.code} className="nutrient">
        <div className="flex justify-between gap-3"><span>{n.name}</span><b>{amount(n)} {n.unit}</b></div>
        {!!n.gaps.length && <span className="muted">Eksik öğünler · {n.gaps.map(i => meals[i-1].name).join(', ')}</span>}
      </div>)}
    </details>
  </section>
}

type Step = {meals:Meal[], target:number, date?:string}

export function Editor({active,onDirty,onBusy}: {
  active:boolean, onDirty:(dirty:boolean)=>void, onBusy:(busy:boolean)=>void
}) {
  const owner = useOwner()
  const [targetSource,setTargetSource] = useState<string>()
  const [generation,setGeneration] = useState(0)
  const [savingPlan,setSaving] = useState(false)
  const [savingWeek,setSavingWeek] = useState(false)
  const [archiveVersion,setArchiveVersion] = useState(0)
  const saving=savingPlan || savingWeek
  const [date,setDate] = useState(()=>new Date().toLocaleDateString('sv-SE'))
  const [auto,setAuto] = useState(false)
  const [meals,setMeals] = useState<Meal[]>(() => [meal('Kahvaltı','08:00'),meal('Öğle','12:30'),meal('Akşam','19:00')])
  const [target,setTarget] = useState(meals[0].id)
  const [past,setPast] = useState<Step[]>([])
  const [future,setFuture] = useState<Step[]>([])
  const typing = useRef<HTMLInputElement|null>(null)
  const [term,setTerm] = useState('')
  const [results,setResults] = useState<Food[]>()
  const [searchError,setSearchError] = useState('')
  const [error,setError] = useState('')
  const [report,setReport] = useState<Report>()
  const [dragging,setDragging] = useState<number>()
  const [hover,setHover] = useState<number>()
  function underPointer(x:number, y:number) {
    return Number(document.elementFromPoint(x,y)?.closest('[data-meal]')?.getAttribute('data-meal'))
  }
  const filled = meals.filter(m => m.lines.length)

  useEffect(() => {
    let active = true
    setResults(undefined)
    setSearchError('')
    if (!term.trim()) return
    const timer = setTimeout(() => {
      request<Food[]>('search',{term}).then(hits => {
        if (active) setResults(hits)
      }).catch(e => { if (active) setSearchError(message(e)) })
    }, 350)
    return () => { active=false; clearTimeout(timer) }
  }, [term])

  useEffect(() => {
    let active = true
    setError('')
    const entries = meals.filter(m => m.lines.length)
    if (!entries.length) return
    const timer = setTimeout(() => {
      request<Report>('plan',{...owner,meals:entries,targetSource}).then(data => {
        if (active) setReport(data)
      }).catch(e => { if (active) setError(message(e)) })
    }, 280)
    return () => { active=false; clearTimeout(timer) }
  }, [meals,owner?.case,owner?.client,targetSource])

  function load(entries:Meal[], dirty:boolean, source?:string) {
    setPast([])
    setFuture([])
    typing.current = null
    setTargetSource(source)
    onDirty(dirty)
    const next = entries.map(m=>({...m,id:++counter,lines:m.lines.map(r=>({...r,id:++counter}))}))
    setGeneration(x=>x+1)
    setTarget(next[0].id)
    setTerm('')
    setReport(undefined)
    setMeals(next)
  }

  function apply(step:Step) {
    setReport(undefined)
    onDirty(true)
    setMeals(step.meals)
    setTarget(step.target)
    if (step.date!==undefined) setDate(step.date)
  }

  function update(next:Meal[], field:HTMLInputElement|null=null, nextDate?:string) {
    if (!field || typing.current !== field)
      setPast([...past.slice(-49),{meals,target,date:nextDate===undefined ? undefined : date}])
    typing.current = field
    setFuture([])
    apply({meals:next,target:next.some(m => m.id===target) ? target : next[0].id,date:nextDate})
  }

  function travel(redo:boolean) {
    const step = (redo ? future : past).at(-1)
    if (!step || saving || dragging !== undefined) return
    typing.current = null
    const current={meals,target,date:step.date===undefined ? undefined : date}
    setPast(redo ? [...past,current] : past.slice(0,-1))
    setFuture(redo ? future.slice(0,-1) : [...future,current])
    apply(step)
  }

  function useAlternative(entries:GeneratedMeal[], day?:string) {
    update(meals.map((m,i)=>entries[i].locked ? m : {
      ...m, lines:entries[i].lines.map((line,j)=>
        entries[i].changedRow!==undefined && entries[i].changedRow!==j ? m.lines[j] : {...line,id:++counter})
    }),null,day)
    setTerm('')
  }

  useEffect(() => {
    if (!active) return
    function shortcut(e:KeyboardEvent) {
      if (e.defaultPrevented || e.isComposing || e.altKey || !(e.ctrlKey || e.metaKey)) return
      const key = e.key.toLowerCase()
      if (key !== 'z' && key !== 'y') return
      if (e.target instanceof HTMLElement && (e.target.isContentEditable ||
          (e.target.matches('input,textarea,select') && !e.target.closest('[data-meal]')))) return
      e.preventDefault()
      travel(key === 'y' || e.shiftKey)
    }
    window.addEventListener('keydown',shortcut)
    return () => window.removeEventListener('keydown',shortcut)
  })

  function change(m:Meal, patch:Partial<Meal>, field?:HTMLInputElement) {
    update(meals.map(x => x.id===m.id ? {...x,...patch} : x),field)
  }

  function add(food:Food) {
    const m = meals.find(x => x.id===target)!
    change(m, {lines:[...m.lines,{...food,id:++counter,grams:'100'}]})
    setTerm('')
  }

  function move(id:number, destination:number) {
    const row = meals.flatMap(m => m.lines).find(r => r.id===id)
    if (!row || !meals.some(m => m.id===destination)) return
    update(meals.map(m => {
      const lines = m.lines.filter(r => r.id!==id)
      return {...m,lines:m.id===destination ? [...lines,row] : lines}
    }))
  }

  function duplicate(index:number) {
    const source = meals[index]
    const suffix = ' (kopya)'
    const name = source.name.trim() || 'Öğün'
    const base = name.slice(0,60-suffix.length).replace(/[\uD800-\uDBFF]$/, '').trimEnd()
    const copy = meal(base+suffix,source.at)
    copy.lines = source.lines.map(row => ({...structuredClone(row),id:++counter}))
    const next = [...meals]
    next.splice(index+1,0,copy)
    update(next)
    setTarget(copy.id)
  }

  function reorder(index:number, step:number) {
    const next = [...meals]
    const [entry] = next.splice(index,1)
    next.splice(index+step,0,entry)
    update(next)
  }

  return <div className="editor" onBlurCapture={()=>{typing.current=null}}>
    <div className="flex flex-wrap gap-2 items-center mb-2">
      <h1 className="mr-auto">Menü editörü</h1>
      <button className="quiet" title="Geri al (Ctrl+Z)" disabled={!past.length || saving || dragging!==undefined} onClick={()=>travel(false)}><Undo2/>Geri al</button>
      <button className="quiet" title="Yinele (Ctrl+Y)" disabled={!future.length || saving || dragging!==undefined} onClick={()=>travel(true)}><Redo2/>Yinele</button>
      <button disabled={saving} onClick={() => { const m=meal('Ara öğün'); update([...meals,m]); setTarget(m.id) }}><Plus/>Öğün ekle</button>
    </div>
    {owner ? <PlanArchive owner={owner} meals={meals} load={load} onEdit={()=>onDirty(true)} busy={saving} lock={setSaving}
        date={date} setDate={setDate} auto={auto} setAuto={setAuto} archiveVersion={archiveVersion}/>
      : <p className="muted mb-5">Oturum taslağı · Kalıcı kayıt için v3 danışanı aç. Geçişte taslak silinir.</p>}
    <fieldset key={generation} disabled={saving} className="min-w-0">
    {active && !savingPlan && (!owner?.blocked || savingWeek) && dragging===undefined &&
      <MenuGenerator key={JSON.stringify([meals,owner?.client,owner?.case,date,auto])}
        lockWeek={value=>{setSavingWeek(value);onBusy(value)}} savedWeek={()=>setArchiveVersion(v=>v+1)}
        meals={meals} date={date} auto={auto} apply={useAlternative}/>}
    <section className="mb-5">
      <div className="flex items-end gap-4">
        <label className="grow">Besin veya kayıtlı tarif
          <input type="search" placeholder="Türkçe, İngilizce veya FDC numarası" value={term} onChange={e => setTerm(e.target.value)}/>
        </label>
        <label className="w-1/3">Eklenecek öğün
          <select value={target} onChange={e => setTarget(Number(e.target.value))}>
            {meals.map((m,i) => <option key={m.id} value={m.id}>{i+1}. {m.name}</option>)}
          </select>
        </label>
      </div>
      {searchError && <div role="alert">{searchError}</div>}
      {term.trim() && !searchError && <div className="hits">
        {!results && 'Aranıyor…'}{results?.length===0 && 'Sonuç bulunamadı.'}
        {results?.map(f => <button key={f.fdc || 'r'+f.recipe} className="record" onClick={() => add(f)}>
          <Plus/><span className="text-left">{f.name}<small className="block muted">{f.original} {f.fdc && '· FDC '+f.fdc}</small></span><span className="ml-auto shrink-0">100 g</span>
        </button>)}
      </div>}
    </section>
    <div onChangeCapture={()=>onDirty(true)}>
    <Kidney meals={meals} ready={!!report}/>
    <Diabetes meals={meals} ready={!!report}/>
    <PlanReview meals={meals} ready={!!report}/>
    <PlanReview sport meals={meals} ready={!!report}/>
    </div>
    <div className="plan">
      <div className="grid gap-4 min-w-0">
        {meals.map((m,i) => {
          const nutrients = report?.meals[filled.indexOf(m)]
          return <section key={m.id} data-meal={m.id}
            className={dragging ? hover === m.id ? 'drop over' : 'drop' : ''}>
            <div className="mealhead">
              <input aria-label="Öğün adı" value={m.name} maxLength={60} onChange={e => change(m,{name:e.target.value},e.currentTarget)}/>
              <input aria-label="Öğün saati" type="time" value={m.at} onChange={e => change(m,{at:e.target.value},e.currentTarget)}/>
              <button aria-label="Yukarı taşı" disabled={i===0} onClick={() => reorder(i,-1)}><ArrowUp/></button>
              <button aria-label="Aşağı taşı" disabled={i===meals.length-1} onClick={() => reorder(i,1)}><ArrowDown/></button>
              <button aria-label="Öğünü sil" disabled={meals.length===1} onClick={() => {
                if (!m.lines.length || window.confirm('Öğün ve içindeki satırlar kaldırılsın mı?')) update(meals.filter(x => x!==m))
              }}><Trash2/></button>
            </div>
            {m.lines.map(row => <div key={row.id} className="food">
              <div className="flex gap-2 items-center">
                <span className="handle cursor-grab select-none touch-none" title="Başka öğüne sürükle"
                  onPointerDown={e => {
                    if (e.button !== 0) return
                    e.currentTarget.setPointerCapture(e.pointerId)
                    setDragging(row.id)
                  }}
                  onPointerMove={e => {
                    if (!e.currentTarget.hasPointerCapture(e.pointerId)) return
                    if (e.clientY > window.innerHeight - 50) window.scrollBy(0,24)
                    if (e.clientY < 50) window.scrollBy(0,-24)
                    setHover(underPointer(e.clientX,e.clientY))
                  }}
                  onPointerUp={e => {
                    if (!e.currentTarget.hasPointerCapture(e.pointerId)) return
                    const destination = underPointer(e.clientX,e.clientY)
                    if (destination && destination !== m.id) move(row.id,destination)
                    setDragging(undefined)
                    setHover(undefined)
                  }}
                  onLostPointerCapture={() => {setDragging(undefined); setHover(undefined)}}>
                  <GripVertical size={18}/>
                </span>
                <div className="grow text-sm font-semibold">{row.name}
                  <small className="block muted">{row.original} {row.fdc && '· FDC '+row.fdc}</small>
                </div>
                <button aria-label="Satırı kaldır" onClick={() => change(m,{lines:m.lines.filter(r => r!==row)})}><X/></button>
              </div>
              <div className="flex gap-3 items-center mt-2">
                <input aria-label="Net gram" inputMode="decimal" value={row.grams} onChange={e => change(m,{lines:m.lines.map(r => r===row?{...r,grams:e.target.value}:r)},e.currentTarget)}/> g
                <select aria-label="Öğüne taşı" value={m.id} onChange={e => move(row.id,Number(e.target.value))}>
                  {meals.map((x,j) => <option value={x.id} key={x.id}>{j+1}. {x.name}</option>)}
                </select>
              </div>
            </div>)}
            <div className="flex flex-wrap gap-2 items-center mt-3 text-sm">
              <button className="quiet" onClick={() => {setTarget(m.id); document.querySelector<HTMLInputElement>('.editor input[type=search]')?.focus()}}><Search/>Besin ekle</button>
              <button className="quiet" onClick={()=>duplicate(i)}><Copy/>Öğünü kopyala</button>
              {nutrients && <strong className="ml-auto">{amount(nutrients.find(n => n.code==='energy'))} kcal</strong>}
            </div>
          </section>
        })}
        <button disabled={!filled.length} onClick={() => {
          if (window.confirm('Tüm besinler plandan kaldırılsın mı?')) update(meals.map(m => ({...m,lines:[]})))
        }}>Planı temizle</button>
      </div>
      <div className="totals">
        {error && <div role="alert">{error}</div>}
        {report ? <Totals report={report} meals={filled}/> : <section><h3>Gün toplamı</h3>
          <p className="muted mt-3">{filled.length ? error ? 'Hatalı girişi düzelt.' : 'Hesaplanıyor…' : 'İlk besini ekleyince enerji ve besin ögeleri burada görünür.'}</p>
        </section>}
      </div>
    </div>
    <div onChangeCapture={()=>onDirty(true)}>
    <Optimize key={JSON.stringify(meals)} meals={meals} ready={!!report} update={update}/>
    </div>
    </fieldset>
  </div>
}
