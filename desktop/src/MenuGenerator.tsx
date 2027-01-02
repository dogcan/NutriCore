import {useLayoutEffect, useRef, useState} from 'react'
import {ArrowRight, Check, LockKeyhole, Utensils} from 'lucide-react'
import {message, request, useOwner} from './api'
import type {Meal} from './Editor'
import {WeekShopping, type Basis, type Ingredient, type Purchase, type ShoppingAccess} from './WeekShopping'
import {WeekAlternatives, WeekChanges, type DayOptions, type Renewal} from './WeekChanges'
import {WeekExplanation, type WeekConflict} from './WeekConflict'
import {decimal, labels, summaryNumber} from './menuNumbers'
import {MenuGaps, type MissingSource} from './MenuGaps'
import {MenuOptions, type MealOptions} from './MenuOptions'
import {MenuElimination, type Elimination, type FailedBound} from './MenuElimination'
import {TargetComparison, type RankReason} from './TargetComparison'
import {MenuReview, ProfileConflict, type Review, type Conflict} from './MenuReview'
import {MenuCarbs, CarbResult, WeekCarbs, carbSettings, emptyCarbs, type CarbInput, type CarbDistribution} from './MenuCarbs'
import {emptySodium, MenuSodium, SodiumResult, sodiumSettings, WeekSodiumTotals,
  type SodiumInput, type SodiumLimit, type SodiumAmounts} from './MenuSodium'
import {Additions, FoodList, measureText, type CatalogItem, type FoodPreference, type Measure, type Portion} from './MenuChoices'

type Choice = {key:string, name:string, fdc:string, grams:string}
type Options = Record<string,Choice[][]>
type Slot = {kind:string, choices:string[], extra:Portion[][], row?:number}
type Goal = {low:string, high:string, required:boolean}
type Goals = Record<string,Goal>
type Overrides = Record<string,Goals>
type Limits = Record<string,{low:string, high:string}>
type Span = {meal:number|null,code:string,unit:string,low:string,high:string,sign:string,limit:string}
type SingleFailure = Omit<Span,'low'|'high'> & {key:string,closest:string,count:number}
type Total = {code:string, unit:string, value:string, status:string, difference:string, low:string, high:string}
export type GeneratedMeal = {
  name:string, at:string, locked:boolean, changedRow?:number,
  measures?:Record<string,Measure & {count:string}>,
  amounts?:Record<string,string>,
  lines:{fdc?:string, recipe?:number, revision?:number, name:string, original:string, grams:string}[]
}
type Stats = {
  checked:number, distinct:number, violations:number, incomplete:number, failures:Record<string,number>
  mealOptions?:MealOptions[]
  breakdown?:{passed:number,sodiumOnly:number,carbsOnly:number,both:number,other:number}
}
export type Preview = Stats & {
  token:string, dailyStats?:Record<string,Stats>, failedDate?:string,
  sodium?:SodiumLimit
  carbSource?:string
  carbTarget?:Limits[string]
  profileConflict?:Conflict
  carbOverlaps?:{groups:{count:number,bounds:{key:string,meal:number|null,sign:string,limit:string}[]}[],remaining:number}
  carbBounds?:Limits[string][]
  candidates:{meals:GeneratedMeal[], totals:Total[], matched:string[], date?:string,
    rankReason?:RankReason, review?:Review,
    preferenceLocations?:Record<string,number[]>
    diversity?:{repeats:number,changes:{meal:number,added:number[],removed:number[]}[]}
    sodium?:SodiumAmounts, sodiumLimit?:SodiumLimit, carbs?:CarbDistribution,
    carbSource?:string,carbBounds?:Limits[string][]}[]
  selection?:number[], shopping?:Ingredient[], notice?:string
  removed:number, reasons:string[], ranges?:Span[]
  separate?:boolean, gaps?:(Omit<Span,'sign'|'limit'> & {below:number,above:number})[]
  singleFailures?:SingleFailure[], multipleFailures?:number
  missingSources?:MissingSource[]
  elimination?:Elimination
}
type Props = {
  meals:Meal[], date:string, auto:boolean, apply:(next:GeneratedMeal[],day?:string)=>void,
  lockWeek:(value:boolean)=>void, savedWeek:()=>void
}
const fmt = (value:number)=>value.toLocaleString('tr-TR')
const defaultOrder = Object.keys(labels)

function SingleFailures({result,meals}:{result:Preview,meals:Meal[]}) {
  const {singleFailures:rows,multipleFailures}=result
  if (!rows || multipleFailures===undefined) return null
  if (!rows.length) return <p className="my-2">Verileri tam olan {fmt(multipleFailures)} birleşimin her biri
    en az iki sınırı ihlal ediyor.</p>
  return <div className="metric my-3">
    <table className="w-full text-left table-fixed wrap-anywhere">
      <caption className="text-left font-semibold mb-1">
        {result.failedDate && result.failedDate+' · '}Tek sınırda elenen birleşimler
      </caption>
      <thead><tr><th>Kapsam</th><th>Öge</th><th>Sınır</th><th>En yakın miktar</th><th className="text-right">Birleşim</th></tr></thead>
      <tbody>{rows.map(r=>{
        const meal=r.meal ? meals[r.meal-1] : undefined
        const sign=r.sign==='<=' ? '≤' : r.sign==='>=' ? '≥' : r.sign
        return <tr key={r.key}>
          <th scope="row">{meal ? meal.at+' · '+meal.name : 'Gün'}</th>
          <td>{r.code==='na' ? 'Besinlerden sodyum' : labels[r.code]}</td>
          <td>{sign} {decimal(r.limit)} {r.unit}</td>
          <td>{decimal(r.closest)} {r.unit}
            {r.closest===r.limit && (r.sign==='<' || r.sign==='>') && <span className="block">Eşitlik kabul edilmiyor.</span>}
          </td>
          <td className="text-right">{fmt(r.count)}</td>
        </tr>
      })}</tbody>
    </table>
    <p className="mt-2">Her satır, yalnız o sınırı ihlal eden birleşimleri ve aralarında sınıra en yakın miktarı gösterir.
      Sınırlar değiştirilmedi.</p>
    {multipleFailures>0 && <p className="mt-1">Ayrıca {fmt(multipleFailures)} birleşim en az iki sınırı ihlal ediyor.</p>}
  </div>
}

function CombinedCounts({result,stats,selected}:{result:Preview,stats:Stats,selected:string}) {
  if (!stats.breakdown) return null
  const dates = selected ? result.candidates.map(c=>c.date!) : [result.failedDate ?? 'Gün']
  const {passed,sodiumOnly,carbsOnly}=stats.breakdown
  return <details className="metric my-3" open={!passed}>
    <summary>{fmt(passed)} birleşim tüm sınırları karşıladı · Eleme nedenleri</summary>
    {!passed && !!sodiumOnly && !!carbsOnly && <p className="my-2">
      Diğer zorunlu sınırları geçen seçenekler arasında sodyum ve toplam KH koşullarını ayrı ayrı
      karşılayanlar var. İkisini birlikte karşılayan bir birleşim yok.
    </p>}
    <div className="overflow-x-auto">
      <table className="w-full text-right">
        <caption className="text-left my-2">Sodyum ve toplam KH · Birleşim sayıları</caption>
        <thead>
          <tr><th rowSpan={2} className="text-left">Gün</th><th rowSpan={2}>Geçen</th>
            <th colSpan={4} className="text-center">İhlal edilen sınırlar</th><th rowSpan={2}>Eksik veri</th></tr>
          <tr><th>Yalnız sodyum</th><th>Yalnız KH</th><th>İkisi de</th><th>Diğer</th></tr>
        </thead>
        <tbody>{dates.map(day=>{
          const row=result.dailyStats?.[day] ?? result
          const counts=row.breakdown!
          return <tr key={day} aria-current={day===selected ? 'date' : undefined}
            className={day===selected ? 'font-bold bg-[var(--hover)]' : ''}>
            <th scope="row" className="text-left whitespace-nowrap">{day}</th>
            {[counts.passed,counts.sodiumOnly,counts.carbsOnly,counts.both,counts.other,row.incomplete]
              .map((n,i)=><td key={i}>{fmt(n)}</td>)}
          </tr>
        })}</tbody>
      </table>
    </div>
    <p className="mt-2">Her birleşim bir kez sayılır. Günlük ve öğünlük KH tek gruptur.
      Enerji, protein veya yağ sınırını ihlal edenler “Diğer”e girer.</p>
    <p className="muted mt-1">Eksik veri ayrı sayılır. Aynı içeriğin farklı gramları ayrı birleşimlerdir.</p>
  </details>
}

function goals(example=false):Record<string,Goal> {
  const values = [['1750',''],['80','90'],['220','225'],['55','60']]
  return Object.fromEntries(Object.keys(labels).map((code,i)=>[code,{
    low:example ? values[i][0] : '', high:example ? values[i][1] : '', required:false
  }]))
}

function weekDates(start:string) {
  if (!/^\d{4}-\d{2}-\d{2}$/.test(start)) return []
  const first=Date.parse(start+'T00:00:00Z')
  if (!Number.isFinite(first) || first+6*86400000>Date.UTC(9999,11,31)) return []
  return Array.from({length:7},(_,i)=>new Date(first+i*86400000).toISOString().slice(0,10))
}

function GoalRow({code,goal,change,day}:{code:string,goal:Goal,change:(g:Goal)=>void,day?:string}) {
  const label=(day ? day+' ' : '')+labels[code]
  const field=(day ? day+'/' : '')+code
  return <div className="generator-goal">
    <strong>{labels[code]} ({code==='energy'?'kcal':'g'})</strong>
    <input data-menu-field={field+':low'} aria-label={label+' hedefi'} placeholder="Hedef / alt" inputMode="decimal" value={goal.low}
      onChange={e=>change({...goal,low:e.target.value})}/>
    <input data-menu-field={field+':high'} aria-label={label+' üst değeri'} placeholder="Üst" inputMode="decimal" value={goal.high}
      onChange={e=>change({...goal,high:e.target.value})}/>
    <label><input type="checkbox" aria-label={label+' zorunlu'} checked={goal.required}
      onChange={e=>change({...goal,required:e.target.checked})}/>Zorunlu</label>
  </div>
}

function DayGoals({dates,targets,order,values,change,day,select}:{
  dates:string[],targets:Goals,order:string[],values:Overrides,change:(v:Overrides)=>void
  day:string,select:(day:string)=>void
}) {
  if (!day) return <p role="alert">Yedi günlük aralık için geçerli bir başlangıç tarihi seç.</p>
  const current=values[day] ?? {}
  const custom=dates.filter(d=>values[d])
  const outside=Object.keys(values).length-custom.length
  function edit(code:string,goal?:Goal) {
    const next={...values,[day]:{...current}}
    if (goal) next[day][code]=goal
    else delete next[day][code]
    if (!Object.keys(next[day]).length) delete next[day]
    change(next)
  }
  return <div className="metric text-sm mt-4">
    <label className="flex-wrap"><strong>Tarihe özel hedefler</strong>
      <select data-menu-field="week-date" className="w-48" value={day} onChange={e=>select(e.target.value)}>
        {dates.map(d=><option key={d} value={d}>{d}{values[d] && ' · Özel'}</option>)}
      </select>
    </label>
    <p className="my-2">Seçtiğin ögeler yalnız bu tarih için değişir. İşareti kaldırınca ortak hedef geçerli olur.</p>
    <div className="flex flex-wrap gap-3 mb-2">{order.map(code=>
      <label key={code}><input type="checkbox" aria-label={labels[code]+' için güne özel hedef'}
        checked={!!current[code]} onChange={e=>edit(code,e.target.checked ? targets[code] : undefined)}/>
        {labels[code]}</label>)}</div>
    {order.map(code=>current[code] && <GoalRow key={code} code={code} day={day}
      goal={current[code]} change={goal=>edit(code,goal)}/>)}
    {custom.map(d=><p className="mt-2 wrap-anywhere" key={d}><strong>{d}</strong>
      {Object.entries(values[d]).map(([code,g])=><span key={code}> · {labels[code]} {decimal(g.low) || '…'}
        {g.high && '–'+decimal(g.high)} {code==='energy'?'kcal':'g'}{g.required && ' (zorunlu)'}</span>)}</p>)}
    {!!outside && <p className="mt-2">{outside} tarih bu haftanın dışında. Bu hedefler aramaya katılmaz.</p>}
    {!!Object.keys(values).length && <button type="button" onClick={()=>change({})}>Tüm özel hedefleri temizle</button>}
  </div>
}

function selection(options:Options, kind:string):Slot {
  const preset = options[kind] ?? []
  return {kind,choices:preset.flat().map(row=>row.key),
    extra:kind==='custom' || kind==='replace' ? [[]] : preset.map(()=>[]),
    row:kind==='replace' ? 0 : undefined}
}

function editedLimits(limits:Limits,code:string,side:string,value:string) {
  const next={...limits,[code]:{...(limits[code] ?? {low:'',high:''}),[side]:value}}
  if (!next[code].low && !next[code].high) delete next[code]
  return next
}

function MealLimits({meal,name,limits,change}:{meal:number,name:string,limits:Limits,change:(v:Limits)=>void}) {
  const count=Object.keys(limits).length
  function edit(code:string,side:string,value:string) {
    change(editedLimits(limits,code,side,value))
  }
  return <details className="mt-2 text-sm">
    <summary>Öğün sınırları · {count ? count+' öge zorunlu' : 'İsteğe bağlı'}</summary>
    <p className="my-2 muted">Yazdığın her sınır zorunlu ve dahildir. Boş taraf serbesttir.
      Sabit satırlar da öğün toplamına katılır. Bu sınırlar yalnız bu aramada kullanılır.</p>
    {Object.entries(labels).map(([code,label])=><div className="meal-limit" key={code}>
      <strong>{label} ({code==='energy'?'kcal':'g'})</strong>
      <input data-menu-field={code+':low:'+meal} aria-label={name+' '+label+' alt sınırı'} inputMode="decimal" placeholder="En az"
        value={limits[code]?.low ?? ''} onChange={e=>edit(code,'low',e.target.value)}/>
      <input data-menu-field={code+':high:'+meal} aria-label={name+' '+label+' üst sınırı'} inputMode="decimal" placeholder="En çok"
        value={limits[code]?.high ?? ''} onChange={e=>edit(code,'high',e.target.value)}/>
    </div>)}
    {!!count && <button type="button" onClick={()=>change({})}>Bu öğünün sınırlarını temizle</button>}
  </details>
}

function boundText({low,high}:Limits[string]) {
  if (!low) return 'en çok '+decimal(high)
  if (!high) return 'en az '+decimal(low)
  return low===high ? decimal(low) : decimal(low)+'–'+decimal(high)
}

export function MenuGenerator({meals,date,auto,apply,lockWeek,savedWeek}:Props) {
  const owner = useOwner()
  const [options,setOptions] = useState<Options>()
  const [slots,setSlots] = useState<Slot[]>([])
  const [excluded,setExcluded] = useState<CatalogItem[]>([])
  const [preferred,setPreferred] = useState<FoodPreference[]>([])
  const [targets,setTargets] = useState(()=>goals())
  const [targetOrder,setTargetOrder] = useState(defaultOrder)
  const [sodium,setSodium] = useState<SodiumInput>()
  const [carbs,setCarbs] = useState<CarbInput>()
  const combined = !!sodium && !!carbs
  const [combinedApproved,setCombinedApproved] = useState(false)
  const [weekly,setWeekly] = useState(false)
  const [start,setStart] = useState(date)
  const dates=weekDates(start)
  const [goalDate,setGoalDate]=useState('')
  const goalDay=dates.includes(goalDate) ? goalDate : dates[0]
  const [dayTargets,setDayTargets] = useState<Overrides>({})
  const [maxRepeats,setMaxRepeats] = useState(4)
  const [heldDates,setHeldDates] = useState<string[]>([])
  const [title,setTitle] = useState('Haftalık menü')
  const [savedWeeks,setSavedWeeks] = useState<Record<string,string>>({})
  const [writing,setWriting] = useState(false)
  const [mainMeal,setMainMeal] = useState(()=>meals.findIndex(m=>m.name==='Akşam'))
  const [mealLimits,setMealLimits] = useState<Limits[]>(()=>meals.map(()=>({})))
  const [reviewed,setReviewed] = useState(false)
  const [result,setResult] = useState<Preview>()
  const [weekIssue,setWeekIssue] = useState<WeekConflict>()
  const fields=useRef<HTMLFieldSetElement>(null)
  const holdDay=useRef<HTMLInputElement>(null)
  const [focusRequest,setFocusRequest]=useState<{key:string}>()
  const [renewal,setRenewal] = useState<Renewal>()
  const [dayOptions,setDayOptions] = useState<DayOptions & {extraBases:Basis[]}>()
  const measurements=useRef<Basis[]>([])
  const shopping=useRef<ShoppingAccess>(null)
  const [budget,setBudget]=useState<bigint|null>()
  useLayoutEffect(()=>{
    measurements.current=[]
    setBudget(undefined)
  },[result?.token])
  function updateMeasurement(row:Ingredient,basis?:Basis) {
    const next=measurements.current.filter(b=>b.fdc!==row.fdc || b.source!==row.source)
    if (basis) next.push(basis)
    measurements.current=next
    setDayOptions(undefined)
  }
  const saved = result && savedWeeks[result.token]
  const [index,setIndex] = useState(0)
  const [busy,setBusy] = useState('')
  const [error,setError] = useState('')
  const serial = useRef(0)
  // Editor remounts this panel when the case, date, meals or draft mode changes.
  useLayoutEffect(()=>()=>{serial.current++},[])

  function cancelPending() {
    serial.current++
    setBusy('')
    setError('')
  }

  function selectCandidate(next:number) {
    setWeekIssue(undefined)
    setDayOptions(undefined)
    setIndex(next)
  }

  function clear() {
    cancelPending()
    setResult(undefined)
    setRenewal(undefined)
    setHeldDates([])
    setSavedWeeks({})
    setSodium(previous=>previous && {...previous,approved:false})
    setCarbs(previous=>previous && {...previous,approved:false})
    setCombinedApproved(false)
    setReviewed(false)
    selectCandidate(0)
  }

  async function load() {
    if (options || busy) return
    const id = ++serial.current
    setBusy('Seçenekler hazırlanıyor…')
    setError('')
    try {
      const data = await request<Options>('menu_options')
      if (id!==serial.current) return
      setSlots(meals.map(m=>selection(data,m.lines.length ? 'locked' : Object.hasOwn(data,m.name) ? m.name : '')))
      setOptions(data)
    } catch (e) {
      if (id===serial.current) setError(message(e))
    } finally {
      if (id===serial.current) setBusy('')
    }
  }

  function changeLimits(i:number,next:Limits) {
    clear()
    setMealLimits(mealLimits.map((v,j)=>i===j ? next : v))
  }

  function changeSlot(i:number,next:Slot) {
    clear()
    setSlots(slots.map((slot,j)=>i===j ? next : slot))
  }
  const candidate = result?.candidates[index]
  const sodiumLimit = candidate?.sodiumLimit ?? result?.sodium
  const carbSource = candidate?.carbSource ?? result?.carbSource
  const sodiumNotice = sodium ? 'Sodyum sınırı ve plan dışı tuz aktarılmaz. ' : ''
  const limitNotice = sodiumNotice + (carbs ? 'KH hedefleri ve kaynak aktarılmaz. ' : '')
  const archiveNotice = sodiumNotice + (carbs ? 'Günlük karşılaştırma hedefleri saklanır. Öğün sınırları ve kaynaklar aktarılmaz. ' : '')
  const pendingApproval = (sodium && !sodium.approved) || (carbs && !carbs.approved)
  const selectedDate = candidate?.date ?? ''
  const held = heldDates.includes(selectedDate)
  const stats = (candidate?.date && result?.dailyStats?.[candidate.date]) || result
  const explanation=weekIssue && <WeekExplanation issue={weekIssue} meal={meals[mainMeal].name}
    limit={maxRepeats} busy={!!busy} openDay={result ? date=>{
      const next=result.candidates.findIndex(c=>c.date===date)
      if (next<0) return
      selectCandidate(next)
      setResult({...result,notice:undefined})
      setFocusRequest({key:'week-hold'})
    } : undefined} inspect={(key,day)=>{
      if (day) setGoalDate(day)
      setFocusRequest({key:key==='week-slot' && slots[mainMeal].extra.length ? 'options:'+(mainMeal+1) : key})
    }}/>
  function inspect(meal:number|null,bound?:FailedBound) {
    const day=result?.failedDate
    if (day) setGoalDate(day)
    let key='options:'+meal
    if (bound) {
      key=bound.key
      const side=bound.sign==='>='?'low':'high'
      if (meal===null) {
        const override=day && dayTargets[day]?.[bound.code]
        // A single daily target has both rules but only one populated input.
        if (side==='high' && !(override || targets[bound.code])?.high && bound.code!=='na') key=bound.code+':low'
        if (day && (override || bound.code==='na')) key=day+'/'+key
      } else if (day && bound.code==='carb_total') {
        const common=mealLimits[meal-1]?.carb_total?.[side]
        // The server retains the common endpoint on ties. Only navigation uses
        // this comparison of validated inputs (at most six digits plus four decimals).
        if (carbs && (!common || Number(common.replace(',','.'))!==Number(bound.limit))) key=day+'/'+key
      }
    }
    setFocusRequest({key})
  }
  useLayoutEffect(()=>{
    if (!focusRequest) return
    const target=focusRequest.key==='week-hold' ? holdDay.current :
      fields.current?.querySelector<HTMLElement>('[data-menu-field="'+CSS.escape(focusRequest.key)+'"]')
    if (!target) return
    const panel=target.closest('details')
    if (panel) panel.open=true
    target.focus({preventScroll:true})
    target.scrollIntoView({block:'center'})
  },[focusRequest])
  const notice = auto ? 'Otomatik taslak açık. Değişiklik korumalı taslağa yazılacak.'
    : owner ? 'Kalıcı kayıt için ayrıca kaydet.' : 'Değişiklik yalnız bu oturumda kalır.'

  function searchInput() {
    const settings = slots.map(slot=>({...slot,extra:slot.extra.map(group=>group.map(
      ({fdc,recipe,revision,unit,measure,low,high,step})=>({fdc,recipe,revision,unit,measure,low,high,step})))}))
    return {client:owner?.client,case:owner?.case,date:weekly?start:date,meals,
      scenario:{reviewed,targets,targetOrder,mealLimits,slots:settings,
        ...(sodium && owner ? sodiumSettings(sodium,owner,date,weekly ? dates : undefined) : {}),
        ...(carbs && owner ? carbSettings(carbs,owner,date,meals,weekly ? dates : undefined) : {}),
        ...(combined ? {combinedApproved} : {}),
        ...(weekly ? {mainMeal,maxRepeats,dayTargets:Object.fromEntries(dates.filter(d=>dayTargets[d]).map(d=>[d,dayTargets[d]]))} : {}),
        preferredMeals:Object.fromEntries(preferred.filter(item=>item.preferredMeal)
          .map(item=>[item.fdc!,item.preferredMeal])),
        excluded:excluded.map(item=>item.fdc),preferred:preferred.map(item=>item.fdc)}}
  }

  async function run(mode:'preview'|'apply'|'renew'|'rotate'|'save'|'options'|'pick',
    {option,extraBases,swapDate}:{option?:string,extraBases?:Basis[],swapDate?:string}={}) {
    const accept=mode==='apply'
    const renew=mode==='renew' || mode==='rotate' || mode==='pick'
    const save=mode==='save'
    if (busy || !reviewed || pendingApproval || (combined && !combinedApproved) ||
        ((sodium || carbs) && !owner) || (weekly && dates.length!==7)) return
    if ((mode==='options' || mode==='pick') && (!weekly || held || !result?.selection)) return
    if (swapDate && (mode!=='pick' || heldDates.includes(swapDate) || swapDate===selectedDate ||
      !dayOptions?.swaps?.some(row=>row.key===option && row.partner.candidate.date===swapDate))) return
    if (save && (!weekly || !owner || !result?.selection || !title.trim() || saved || !window.confirm(
      `${owner.name} · ${title.trim()} · ${start} – ${result.candidates[6].date}\nYedi gün ayrı planlar olarak arşive eklensin mi? ${archiveNotice}Mevcut planlar ve açık taslak korunacak.`))) return
    if (accept && (!candidate || !window.confirm(
      weekly ? `Plan tarihi ${candidate.date} olsun ve yalnız bu günün kilitsiz satırları uygulansın mı? Haftalık önizleme kapanacak. ${limitNotice}${notice}`
        : `Alternatif ${index+1} kilitsiz satırların yerine uygulansın mı? ${limitNotice}${notice}`))) return
    const id = ++serial.current
    const input = searchInput()
    const bases=measurements.current
    const selected = {index,token:result?.token,selection:result?.selection}
    setError('')
    setWeekIssue(undefined)
    setBusy(save?'Yedi gün doğrulanıp kaydediliyor…':accept?'Seçim yeniden doğrulanıyor…':
      extraBases?'Haftalık maliyetler hesaplanıyor…':
      mode==='options'?'Gün alternatifleri aranıyor…':mode==='rotate'?'Serbest günler yenileniyor…':
      renew?'Gün yenileniyor…':'Menüler karşılaştırılıyor…')
    try {
      if (mode==='options') {
        const data=await request<DayOptions>('menu_week_options',
          {...input,...selected,heldDates,bases,extraBases,explainWeek:true})
        if (id===serial.current && data.date===selectedDate) {
          if (measurements.current===bases) {
            setDayOptions({...data,extraBases:extraBases ?? []})
            return true
          }
          setError('Satın alma hesabı değişti. Günün alternatiflerini yeniden incele.')
        }
      } else if (save) {
        setWriting(true)
        lockWeek(true)
        const response=await request<{id:string,created:boolean}>('menu_week_save',
          {...input,...selected,title:title.trim(),confirmed:true})
        savedWeek()
        if (id===serial.current && result) setSavedWeeks({...savedWeeks,
          [result.token]:response.created?'Yedi gün kaydedildi.':'Bu hafta zaten kayıtlı.'})
      } else if (accept) {
        const next = await request<{meals:GeneratedMeal[],date?:string}>(weekly?'menu_week_apply':'menu_apply',
          {...input,...selected,confirmed:true})
        if (id===serial.current) apply(next.meals,next.date)
      } else {
        const response = renew ? await request<Preview & {weekConflict?:WeekConflict}>('menu_week_'+mode,
          {...input,...selected,heldDates,...(mode==='pick'
            ? {option,bases,extraBases:dayOptions?.extraBases,...(swapDate ? {swapDate} : {})}
            : {explainWeek:true})})
          : weekly ? await request<Preview | {weekConflict:WeekConflict}>('menu_week',{...input,explainWeek:true})
          : await request<Preview>('menu_preview',input)
        if (id===serial.current) {
          if (!('candidates' in response)) {
            setWeekIssue(response.weekConflict)
            return
          }
          // An unsuccessful renewal describes this attempt only. Keep it out of undo history.
          const {weekConflict,...data}:Preview & {weekConflict?:WeekConflict}=response
          setWeekIssue(weekConflict)
          if (mode==='pick' && measurements.current!==bases) {
            setError('Satın alma hesabı değişti. Günün alternatiflerini yeniden incele.')
            return
          }
          if (renew && result && data.token!==result.token) setRenewal({other:result,undone:false})
          setDayOptions(undefined)
          setResult(data)
          if (!renew) setIndex(0)
        }
      }
    } catch (e) {
      // A rejected measurement belongs to the open form. Keep the last verified comparison.
      if (id===serial.current && extraBases && e instanceof Error && 'code' in e && e.code==='MENU_MEASUREMENT') throw e
      if (id===serial.current) {clear();setError(message(e))}
    } finally {
      if (save) {setWriting(false);lockWeek(false)}
      if (id===serial.current) setBusy('')
    }
  }

  return <section className="generator mb-5">
    <details onToggle={e=>{
      if (e.currentTarget!==e.target || writing) return
      if (e.currentTarget.open) void load()
      else clear()
    }}>
      <summary><Utensils size={17} className="inline mr-2"/>Günlük menü oluştur
        <span className="ml-3 muted font-normal text-sm">Kurgusal örnek · Günlük veya haftalık</span>
      </summary>
      {options && <>
        <p className="muted mt-3 text-sm">{weekly?start:date} · USDA SR Legacy 2018-04 · Net gramlar kullanılır.
          Hastalık profili, alerjen ve çapraz temas denetimi yoktur.</p>
        <fieldset ref={fields} disabled={!!busy} className="min-w-0">
          <label className="mt-4"><input type="checkbox" checked={weekly} disabled={!!sodium || !!carbs}
            onChange={e=>{clear();setWeekly(e.target.checked)}}/>Haftalık menü oluştur</label>
          {weekly && <div className="metric mt-3 text-sm">
            <div className="flex flex-wrap gap-3">
              <label>Hafta başlangıcı<input className="w-44" type="date" value={start}
                onChange={e=>{
                  clear()
                  if (sodium) setSodium(emptySodium)
                  if (carbs) setCarbs(emptyCarbs)
                  setStart(e.target.value)
                }}/></label>
              <label>Tekrar denetimi<select data-menu-field="week-main" className="w-44" value={mainMeal}
                onChange={e=>{clear();setMainMeal(Number(e.target.value))}}>
                <option value={-1} disabled>Öğün seç</option>
                {meals.map((m,i)=><option key={m.id} value={i}>{i+1}. {m.name}</option>)}
              </select></label>
              <label>Haftalık tekrar üst sınırı<select data-menu-field="week-limit" className="w-32" value={maxRepeats}
                onChange={e=>{clear();setMaxRepeats(Number(e.target.value))}}>
                {[1,2,3,4].map(n=><option key={n} value={n}>En çok {n} gün</option>)}
              </select></label>
            </div>
            <p>Öğün seçenekleri, sınırları ve kilitler ortaktır. Aşağıda günlere ayrı hedef verebilirsin.
              Yedi farklı içerik gerekir. Üst sınır, seçilen öğünün ilk satırındaki her besin veya tarif için geçerlidir.
              Aynı besin veya tarif bu satırda iki gün üst üste gelemez.
              Sadece gramı değiştirmek yeni içerik sayılmaz.</p>
          </div>}
          <h3 className="mt-4">Öğünler ve izinli miktarlar</h3>
          <p className="text-sm mb-3">Dolu öğünler başlangıçta kilitli. Diğerlerinde her gruptan bir seçenek alınır.
            Öğün adını ve saatini editörden değiştirirsen bu panel sıfırlanır.</p>
          {slots.map((slot,i)=>{
            const {kind,choices,extra,row} = slot
            const m = meals[i]
            const groups = options[kind] ?? []
            const count = groups.reduce((n,group)=>n*group.filter(r=>choices.includes(r.key)).length,1)
            const customized = extra.some(g=>g.length) || extra.length!==groups.length
            return <div key={m.id} className="generator-slot">
              <div className="flex items-center gap-3">
                <strong className="grow">{m.at || 'Saat eksik'} · {m.name}</strong>
                {kind==='locked' && <LockKeyhole size={16}/>}
                <select data-menu-field={i===mainMeal?'week-slot':undefined} className="m-0 w-44" value={kind} aria-label={m.name+' için içerik'}
                  onChange={e=>changeSlot(i,selection(options,e.target.value))}>
                  <option value="" disabled>Grup seç</option>
                  {!!m.lines.length && <option value="locked">Öğünü kilitle</option>}
                  {!!m.lines.length && <option value="replace">Tek satırı değiştir</option>}
                  <option value="custom">Kendi gruplarım</option>
                  {Object.keys(options).map(k=><option key={k} value={k}>{k} seçenekleri</option>)}
                </select>
              </div>
              {kind==='replace' && <label className="mt-3">Değiştirilecek satır
                <select className="grow min-w-0" value={row} onChange={e=>changeSlot(i,{...slot,row:Number(e.target.value)})}>
                  {m.lines.map((r,j)=><option key={r.id} value={j}>{j+1}. {r.name} · {r.grams} g</option>)}
                </select>
              </label>}
              {!!extra.length && <details key={kind} open={kind==='custom'||kind==='replace'} className="mt-1 text-sm">
                <summary data-menu-field={'options:'+(i+1)}>{customized?extra.length+' grup':count+' birleşim'} · Besin ve gramları seç</summary>
                <p className="muted my-2">Her gruptan bir satır eklenir. Tek miktar için üst sınırı boş bırak.
                  Aralıkta adım üst sınıra tam ulaşmalı. Örneğin 50–100 g için 25 g adım.</p>
                {extra.map((items,j)=><div key={j} className="menu-group">
                  <div className="flex items-center justify-between gap-2">
                    <strong>{j+1}. grup</strong>
                    {j>=groups.length && extra.length>1 && <button type="button" className="quiet"
                      onClick={()=>changeSlot(i,{...slot,extra:extra.filter((_,k)=>j!==k)})}>Grubu kaldır</button>}
                  </div>
                  <div className="flex flex-wrap gap-3 mt-2">
                    {groups[j]?.map(r=><label key={r.key} title={'FDC '+r.fdc}>
                      <input type="checkbox" checked={choices.includes(r.key)} onChange={e=>changeSlot(i,
                        {...slot,choices:e.target.checked?[...choices,r.key]:choices.filter(k=>k!==r.key)})}/>
                      {r.name} · {r.grams} g
                    </label>)}
                  </div>
                  <Additions items={items} change={next=>changeSlot(i,{...slot,extra:extra.map((g,k)=>j===k?next:g)})}/>
                </div>)}
                {kind!=='replace' && <button type="button" onClick={()=>changeSlot(i,{...slot,extra:[...extra,[]]})}>
                  Yeni grup ekle
                </button>}
              </details>}
              {kind==='locked' && <p className="muted text-sm">{m.lines.map(r=>r.name+' '+r.grams+' g').join(', ')}</p>}
              <MealLimits meal={i+1} name={m.name} limits={mealLimits[i]} change={next=>changeLimits(i,next)}/>
            </div>
          })}
          <FoodList items={excluded} change={items=>{clear();setExcluded(items)}}/>
          <FoodList meals={meals} items={preferred} change={items=>{clear();setPreferred(items)}}/>
          <div className="flex flex-wrap justify-between items-center gap-2 mt-5">
            <h3>{weekly?'Ortak günlük hedefler':'Günlük arama hedefleri'}</h3>
            <button type="button" onClick={()=>{clear();setTargets(goals(true))}}>Örnek hedefleri doldur</button>
          </div>
          <p className="text-sm my-2">Sıra numarasıyla önceliği değiştir. İlk hedefe uzaklık eşitse sıradaki hedef belirleyici olur.
            Üst değeri boş bırakırsan tek değer kullanılır. Zorunlu sınırlar her sırada geçerlidir ve iki uç dahildir.
            {weekly?' Sıra yedi gün için ortaktır. Arşivde her günün hedefleri saklanır, arama sırası saklanmaz.':
              ' Bu hedefler arşivdeki hedefleri değiştirmez ve kaydedilmez.'}</p>
          {targetOrder.map((code,i)=><div key={code} className="goal-priority">
            <select aria-label={labels[code]+' önceliği'} value={i+1} onChange={e=>{
              const next=targetOrder.filter(item=>item!==code)
              next.splice(Number(e.target.value)-1,0,code)
              clear()
              setTargetOrder(next)
            }}>
              {defaultOrder.map((_,j)=><option key={j} value={j+1}>{j+1}.</option>)}
            </select>
            <GoalRow code={code} goal={targets[code]} change={goal=>{clear();setTargets({...targets,[code]:goal})}}/>
          </div>)}
          {targetOrder.some((code,i)=>code!==defaultOrder[i]) &&
            <button type="button" onClick={()=>{clear();setTargetOrder(defaultOrder)}}>Varsayılan sıraya dön</button>}
          {weekly && <DayGoals dates={dates} targets={targets} order={targetOrder} values={dayTargets} day={goalDay} select={setGoalDate}
            change={next=>{clear();setDayTargets(next)}}/>}
          {owner && (combined || (!sodium && !carbs)) && <div className="metric mt-4 text-sm">
            <label><input type="checkbox" checked={combined} onChange={e=>{
              clear()
              setSodium(e.target.checked ? emptySodium : undefined)
              setCarbs(e.target.checked ? emptyCarbs : undefined)
            }}/>Sodyum ve toplam KH sınırlarını birlikte dene</label>
            {combined && <p className="mt-2">Her aday aynı anda iki koşulu da sağlamalı.
              Bu kurgusal deneme klinik uygunluğu değerlendirmez. Kapatınca beyanlar ve ek sınırlar temizlenir.
              Ortak öğün sınırları ve günlük hedefler kalır.</p>}
          </div>}
          {owner && (!carbs || combined) && <MenuSodium combined={combined} date={date} week={weekly ? dates : undefined} name={owner.name} value={sodium}
            change={next=>{if (!next?.approved) clear();setSodium(next)}}/>}
          {owner && (!sodium || combined) && <MenuCarbs combined={combined} date={date} name={owner.name} meals={meals} value={carbs}
            week={weekly ? {dates,day:goalDay,select:setGoalDate,
              goals:Object.fromEntries(dates.map(d=>[d,dayTargets[d]?.carb_total ?? targets.carb_total]))} : undefined}
            goal={targets.carb_total} limits={mealLimits.map(row=>row.carb_total)}
            editLimit={(i,side,value)=>changeLimits(i,editedLimits(mealLimits[i],'carb_total',side,value))}
            change={next=>{if (!next?.approved) clear();setCarbs(next)}}/>}
          {combined && <label className="mt-4"><input type="checkbox" checked={combinedApproved}
            disabled={pendingApproval} onChange={e=>{if (e.target.checked) setCombinedApproved(true); else clear()}}/>
            Sodyum ve toplam KH sınırlarını aynı kurgusal vaka ve {weekly?'yedi tarih':'gün'} için birlikte denemeyi onaylıyorum.
          </label>}
          {!owner && <p className="mt-3 text-sm muted">Günlük sodyum denemesi için kayıtlı bir v3 danışanı aç.
            Tip 2 eğitim örneği de kayıtlı v3 danışanı gerektirir.</p>}
          <label className="my-4"><input type="checkbox" checked={reviewed}
            disabled={pendingApproval || (combined && !combinedApproved)}
            onChange={e=>{if (e.target.checked) setReviewed(true); else clear()}}/>
            Kurgusal hedefleri, izinli besin ve miktarları, kilitleri, alerji ve intoleransları kontrol ettim.
          </label>
          {!result && <button className="primary" type="button" disabled={!reviewed || (weekly && (!dates.length || mainMeal<0))}
            onClick={()=>run('preview')}>{weekly?'Haftayı oluştur':'Alternatifleri oluştur'} <ArrowRight/></button>}
        </fieldset>
      </>}
      {busy && <div role="status" className="flex items-center gap-3 mt-3">{busy}
        {!writing && <button type="button" onClick={result?.selection ? cancelPending : clear}>Vazgeç</button>}</div>}
      {error && <p className="mt-3" role="alert">{error}</p>}
      {!result && explanation}
      {result && stats && <div className="mt-4 text-sm" aria-live="polite">
        {!!result.removed && <div className="mb-2">
          <strong>{fmt(result.removed)} öğün seçeneği dışlama nedeniyle aramadan çıkarıldı.</strong>
          {result.reasons.map(detail=><p key={detail}>{detail}</p>)}
        </div>}
        {result.failedDate && <p role="alert"><strong>{result.failedDate}</strong> için uygun aday bulunamadı. Hafta oluşturulmadı.</p>}
        {!candidate && sodiumLimit && <SodiumResult limit={sodiumLimit}/>}
        {!candidate && carbSource && <p className="wrap-anywhere">Toplam KH kaynağı · {carbSource}</p>}
        {!candidate && result.carbTarget && <div className="mb-3 wrap-anywhere">
          <strong>Günlük toplam KH · {boundText(result.carbTarget)} g</strong>
          {result.carbBounds?.map((bounds,i)=><p key={i}>
            {meals[i].at} · {meals[i].name} · {boundText(bounds)} g
          </p>)}
        </div>}
        {stats.checked===0
          ? <p>Dışlamalardan sonra en az bir öğünde seçenek kalmadı. Arama yapılmadı.</p>
          : <>
            <p>{weekly && (result.failedDate ?? candidate?.date)+' · '}{fmt(stats.checked)} birleşim · {fmt(stats.incomplete)} eksik veri · {fmt(stats.violations)} sınır ihlali
              {' · '}<strong>{fmt(stats.distinct)} farklı içerik</strong></p>
            {!candidate && <p className="mt-2">Bu seçeneklerle uygun aday yok. Zorunlu sınırları ve içerikleri kontrol et.</p>}
          </>}
        {!candidate && result.elimination && <MenuElimination report={result.elimination} meals={meals}
          date={result.failedDate ?? date} incomplete={stats.incomplete} inspect={inspect}/>}
        {stats.checked===0 && stats.mealOptions?.map((row,i)=>row.total===row.excluded &&
          <button className="mt-2" type="button" key={i} onClick={()=>inspect(i+1)}>
            {meals[i].name} seçeneklerini aç
          </button>)}
        {!!stats.mealOptions?.length && <MenuOptions rows={stats.mealOptions} meals={meals}
          date={result.failedDate ?? candidate?.date} distinct={stats.distinct}/>}
        {!!result.missingSources?.length && <MenuGaps rows={result.missingSources} meals={meals}
          date={result.failedDate ?? candidate?.date} expanded={!candidate}/>}
        <CombinedCounts result={result} stats={stats} selected={selectedDate}/>
        {!candidate && <ProfileConflict result={result} meals={meals} date={date}/>}
        {result.separate && !(stats.breakdown?.sodiumOnly && stats.breakdown.carbsOnly) && <p className="my-2">Verileri tam olan birleşimlerde her zorunlu aralık ayrı ayrı
          karşılanıyor. Tümünü aynı anda karşılayan bir gün yok.</p>}
        {!candidate && <SingleFailures result={result} meals={meals}/>}
        {result.gaps?.map(g=><p className="my-2" key={g.code+':'+g.meal}>
          {g.meal ? meals[g.meal-1].name : 'Gün'} · {labels[g.code]} · {boundText(g)} {g.unit} için
          uygun miktar yok. Verileri tam olan birleşimlerin {fmt(g.below)} tanesi altta, {fmt(g.above)} tanesi üstte kalıyor.
        </p>)}
        {!!result.ranges?.length && <div className="my-3">
          <strong>Seçeneklerin karşılayamadığı sınırlar</strong>
          {result.ranges.map(r=><p key={r.code+':'+r.meal}>
            {r.meal ? meals[r.meal-1].name : 'Gün'} · {r.code==='na'?'Besinlerden sodyum':labels[r.code]} ·
            {' '}{boundText(r)} {r.unit} mevcut · {r.sign==='>='?'en az':r.sign==='<'?'<':'en çok'} {decimal(r.limit)} {r.unit} gerekli
          </p>)}
          <p className="muted">Dışlamalardan sonra her öge ayrı hesaplandı. Ara değerlerin hepsi seçilemeyebilir.</p>
        </div>}
        {Object.entries(stats.failures).map(([key,n])=>{
          if (key==='ht:food-na') return <p key={key} className="muted">Gün · Sodyum sınırı sağlanmadı · {fmt(n)}</p>
          if (key==='eksik:gün:na') return <p key={key} className="muted">Gün · Sodyum verisi eksik · {fmt(n)}</p>
          const [code,side,third] = key.split(':')
          const missing=code==='eksik'
          const meal=Number(missing ? side : third)
          return <p key={key} className="muted">{meal ? meals[meal-1].name : 'Gün'} · {labels[missing ? third : code]}
            {' '}{missing?'eksik':side==='low'?'altında':'üstünde'} · {fmt(n)}</p>
        })}
        {Object.keys(stats.failures).length>1 && <p className="muted">Bir birleşim birden fazla satırda sayılabilir.</p>}
        {candidate && <>
          <p className="muted">Yalnız gramları değişen menüler tek içerik sayılır. Her içerikten en yakın aday tutulur.</p>
          <div className="flex gap-2 flex-wrap my-3">
            {result.candidates.map((c,i)=><button key={i} type="button" disabled={!!busy} aria-pressed={i===index}
              onClick={()=>selectCandidate(i)}>{weekly?c.date:'Alternatif '+(i+1)} · {summaryNumber(c.totals.find(t=>t.code==='energy')!.value)} kcal
              {c.date && heldDates.includes(c.date) && <span> · Sabit</span>}</button>)}
          </div>
          {result.candidates.length>1 && <TargetComparison candidates={result.candidates} selected={index}
            disabled={!!busy} select={selectCandidate}/>}
          {!weekly && candidate.diversity && <div className="metric mb-3 wrap-anywhere">
            <strong>Öğünler arasında {candidate.diversity.repeats} tekrar</strong>
            {!!candidate.diversity.changes.length && <div className="my-2">
              <h4 className="font-semibold">İlk alternatiften farklı içerikler</h4>
              {candidate.diversity.changes.map(({meal,removed,added})=>{
                const current=candidate.meals[meal]
                const first=result.candidates[0].meals[meal]
                return <div key={meal} className="mt-1">
                  <b>{current.at} · {current.name}</b>
                  {!!removed.length && <p>Çıkan · {removed.map(i=>first.lines[i].name).join(', ')}</p>}
                  {!!added.length && <p>Eklenen · {added.map(i=>current.lines[i].name).join(', ')}</p>}
                </div>
              })}
            </div>}
            <p className="muted mt-1">Her ek öğünde aynı besin veya tarif bir tekrar sayılır. Bu sayıda
              tarifler tek kalemdir. Hedef ve tercih kontrollerinden sonra daha az tekrar, sonra
              önceki alternatiflerden farklı öğünler öne çıkar.</p>
          </div>}
          {sodiumLimit && <SodiumResult limit={sodiumLimit} amounts={candidate.sodium}/>}
          {candidate.carbs && carbSource && <CarbResult report={candidate.carbs} meals={candidate.meals}
            source={carbSource} total={candidate.totals.find(t=>t.code==='carb_total')!.value}/>}
          <MenuReview day={candidate} rank={(result.selection?.[index] ?? index)+1}
            date={candidate.date ?? date} carbs={carbSource} sodium={sodiumLimit}/>
          {weekly && candidate.carbs && <WeekCarbs days={result.candidates}/>}
          {weekly && sodiumLimit && <WeekSodiumTotals days={result.candidates}/>}
          {weekly && <>
            <h3>{candidate.date} · {candidate.meals[mainMeal].lines[0].name}</h3>
            <div className="flex flex-wrap gap-3 items-center my-2">
              <label><input ref={holdDay} type="checkbox" disabled={!!busy} checked={held} onChange={e=>{
                setWeekIssue(undefined)
                setDayOptions(undefined)
                setHeldDates(e.target.checked ? [...heldDates,selectedDate] : heldDates.filter(d=>d!==selectedDate))
                if (result.notice) setResult({...result,notice:undefined})
              }}/>Bu günü sabit tut</label>
              {!dayOptions && <button type="button" disabled={!!busy || held}
                onClick={()=>run('options')}>Bu günün alternatiflerini incele</button>}
              <button type="button" disabled={!!busy || held} onClick={()=>run('renew')}>Yalnız bu günü yenile</button>
              <button type="button" disabled={!!busy || heldDates.length===7}
                onClick={()=>run('rotate')}>Serbest günleri yenile ({7-heldDates.length})</button>
            </div>
            <p className="muted">{heldDates.length===7 ? 'Yenilemek için en az bir günü serbest bırak.' :
              'Toplu yenilemede her serbest tarihin içeriği değişir. Menü başka bir tarihe taşınabilir. Tümü değişemezse hafta korunur.'}</p>
            {result.notice && <p role="status">{result.notice}</p>}
            {explanation}
            {dayOptions && <WeekAlternatives current={candidate} days={result.candidates} heldDates={heldDates}
              options={dayOptions} busy={!!busy}
              budget={budget} openShopping={item=>shopping.current?.open(item)}
              reprice={async extraBases=>!!await run('options',{extraBases})}
              choose={(option,swapDate)=>run('pick',{option,swapDate})} close={()=>setDayOptions(undefined)}/>}
            {renewal && <WeekChanges current={result} renewal={renewal} heldDates={heldDates} busy={!!busy}
              swap={()=>{
                setWeekIssue(undefined)
                setDayOptions(undefined)
                setResult({...renewal.other,notice:renewal.undone ? 'Yenileme yinelendi.' : 'Son yenileme geri alındı.'})
                setRenewal({other:result,undone:!renewal.undone})
              }}/>}
            {result.shopping && <WeekShopping rows={result.shopping} scope={result.token} disabled={!!busy}
              ref={shopping} onBudget={setBudget} onBasis={updateMeasurement}
              calculate={basis=>request<Purchase>('menu_week_purchase',
                {...searchInput(),token:result.token,selection:result.selection,basis})}/>}
          </>}
          <div className="generator-results">
            {candidate.meals.map((entry,i)=><div className="metric" key={i}>
              <strong>{entry.at} · {entry.name}</strong>
              {Object.entries(entry.amounts ?? {}).map(([code,value])=><p key={code} className="meal-check">
                <Check size={14} className="inline"/> {labels[code]} <span title={decimal(value)}>{summaryNumber(value)}</span>
                {' '+(code==='energy'?'kcal':'g')} · {boundText(code==='carb_total' && candidate.carbBounds ?
                  candidate.carbBounds[i] : mealLimits[i][code])}
              </p>)}
              <p className="muted mb-2">{entry.locked?'Kilitli · Korunacak':entry.changedRow!==undefined?
                'Yalnız '+(entry.changedRow+1)+'. satır değişecek':
                meals[i].lines.length ? meals[i].lines.length+' satır değişecek' : 'Yeni içerik'}</p>
              {entry.lines.map((line,j)=><p key={j} title={line.original} className={entry.changedRow===j?'font-bold':''}>
                {entry.changedRow===j && <span className="block muted font-normal">
                  {meals[i].lines[j].name} · {meals[i].lines[j].grams} g →</span>}
                {line.name} · {decimal(line.grams)} g
                {entry.measures?.[j] && <small className="block muted font-normal">
                  {decimal(entry.measures[j].count)} × {measureText(entry.measures[j])}
                </small>}
                {line.fdc && !line.name.includes('FDC '+line.fdc) &&
                  <small className="muted block">FDC {line.fdc}</small>}</p>)}
            </div>)}
          </div>
          {!!preferred.length && <div className="metric mt-3 wrap-anywhere">
            <strong>Karşılanan tercihler · {candidate.matched.length} / {preferred.length}</strong>
            {preferred.map(item=>{
              const locations=candidate.preferenceLocations?.[item.fdc!] ?? []
              const label=(n:number)=>meals[n-1].at+' · '+meals[n-1].name
              return <div className="mt-2" key={item.fdc}>
                <b>{item.name} · {candidate.matched.includes(item.fdc!)?'Karşılandı':'Karşılanmadı'}</b>
                {item.preferredMeal && <p>İstenen öğün · {label(item.preferredMeal)}</p>}
                <p>{locations.length ? 'Bulunduğu öğünler · '+locations.map(label).join(', ') : 'Bu menüde yok.'}</p>
              </div>
            })}
            <p className="muted mt-2">Tarif malzemeleri dahildir. Aynı besin bir öğünde bir kez sayılır.</p>
          </div>}
          <table className="w-full text-left mt-4" aria-label="Günlük hedef karşılaştırması">
            <thead><tr><th>Öge</th><th>Hedef</th><th>Toplam</th><th>Durum</th><th>Fark</th></tr></thead>
            <tbody>{candidate.totals.map(t=>{
              const goal=(candidate.date && dayTargets[candidate.date]?.[t.code]) || targets[t.code]
              return <tr key={t.code}><th>{labels[t.code]}</th>
                <td>{decimal(goal.low)}{goal.high && '–'+decimal(goal.high)} {t.unit}
                  {goal.required && <small className="block">Zorunlu</small>}</td>
                <td title={decimal(t.value)}>{summaryNumber(t.value)} {t.unit}</td><td>{t.status}</td>
                <td title={decimal(t.difference)}>{summaryNumber(t.difference)} {t.unit}</td></tr>
            })}</tbody>
          </table>
          <p className="muted text-xs mb-4 mt-2">Tabloda en fazla dört ondalık gösterilir. Sınırlar yuvarlamadan önce denetlenir.
            Toplam ve farkın ayrıntısını görmek için değerin üzerine gel.</p>
          {weekly && owner && <div className="metric my-3">
            <h4>Haftayı arşivle</h4>
            <p className="my-2">Yedi günlük plan ve karşılaştırma hedefleri saklanır. Arama seçenekleri,
              kilitler ve zorunluluk ayarları saklanmaz. Açık taslak değişmez.</p>
            {sodium && <p className="my-2">Sodyum sınırları, kaynaklar ve plan dışı tuz arşive veya çıktıya eklenmez.</p>}
            {carbs && <p className="my-2">Tip 2 beyanı, öğün sınırları ve kaynaklar arşive veya çıktıya eklenmez.</p>}
            <label>Hafta başlığı<input value={title} maxLength={100} disabled={!!busy}
              onChange={e=>{setTitle(e.target.value);setSavedWeeks({})}}/></label>
            <button type="button" disabled={!!busy || !title.trim() || !!saved}
              onClick={()=>run('save')}>Yedi günü kaydet</button>
            {saved && <p role="status" className="mt-2">{saved} Plan arşivinde Haftalık menüler görünümünü seç.</p>}
          </div>}
          {weekly && !owner && <p>Haftayı arşivlemek için kayıtlı bir v3 danışanı gerekir.</p>}
          {weekly && <p>Editöre yalnız seçtiğin gün ve tarihi aktarılır. Aktarım haftalık önizlemeyi kapatır.</p>}
          <p>{notice} Kilitsiz satırlar değişir. Tek adımda geri alabilirsin.</p>
        </>}
        {!busy && <div className="flex flex-wrap gap-2 mt-3">
          {candidate && <button type="button" className="primary" onClick={()=>run('apply')}><Check/>{weekly?'Seçilen günü uygula':'Editöre uygula'}</button>}
          <button type="button" onClick={clear}>Önizlemeyi kapat</button>
        </div>}
      </div>}
    </details>
  </section>
}
