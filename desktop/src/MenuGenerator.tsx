import {useLayoutEffect, useRef, useState} from 'react'
import {ArrowRight, Check, LockKeyhole, Utensils} from 'lucide-react'
import {message, request, useOwner} from './api'
import type {Meal} from './Editor'
import {Additions, FoodList, measureText, type CatalogItem, type Measure, type Portion} from './MenuChoices'

type Choice = {key:string, name:string, fdc:string, grams:string}
type Options = Record<string,Choice[][]>
type Slot = {kind:string, choices:string[], extra:Portion[][], row?:number}
type Goal = {low:string, high:string, required:boolean}
type Limits = Record<string,{low:string, high:string}>
type Span = {meal:number|null,code:string,unit:string,low:string,high:string,sign:string,limit:string}
type Total = {code:string, unit:string, value:string, status:string, difference:string}
export type GeneratedMeal = {
  name:string, at:string, locked:boolean, changedRow?:number,
  measures?:Record<string,Measure & {count:string}>,
  amounts?:Record<string,string>,
  lines:{fdc?:string, recipe?:number, revision?:number, name:string, original:string, grams:string}[]
}
type Preview = {
  token:string, checked:number, distinct:number, violations:number, incomplete:number,
  failures:Record<string,number>, candidates:{meals:GeneratedMeal[], totals:Total[], matched:string[]}[]
  removed:number, reasons:string[], ranges?:Span[]
}
type Props = {meals:Meal[], date:string, auto:boolean, apply:(next:GeneratedMeal[])=>void}
const labels:Record<string,string> = {energy:'Enerji',protein:'Protein',carb_total:'Toplam KH',fat:'Yağ'}
const decimal = (value:string)=>value.replace('.',',')
const fmt = (value:number)=>value.toLocaleString('tr-TR')
const display = new Intl.NumberFormat('tr-TR',{maximumFractionDigits:4})

function summaryNumber(text:string) {
  const value = Number(text)
  if (!Number.isFinite(value) || (value===0 && /[1-9]/.test(text.split(/[Ee]/)[0]))) return decimal(text)
  if (value!==0 && Math.abs(value)<0.0001) return decimal(value.toExponential(2))
  return display.format(value)
}

function goals(example=false):Record<string,Goal> {
  const values = [['1750',''],['80','90'],['220','225'],['55','60']]
  return Object.fromEntries(Object.keys(labels).map((code,i)=>[code,{
    low:example ? values[i][0] : '', high:example ? values[i][1] : '', required:false
  }]))
}

function selection(options:Options, kind:string):Slot {
  const preset = options[kind] ?? []
  return {kind,choices:preset.flat().map(row=>row.key),
    extra:kind==='custom' || kind==='replace' ? [[]] : preset.map(()=>[]),
    row:kind==='replace' ? 0 : undefined}
}

function MealLimits({name,limits,change}:{name:string,limits:Limits,change:(v:Limits)=>void}) {
  const count=Object.keys(limits).length
  function edit(code:string,side:string,value:string) {
    const next={...limits,[code]:{...(limits[code] ?? {low:'',high:''}),[side]:value}}
    if (!next[code].low && !next[code].high) delete next[code]
    change(next)
  }
  return <details className="mt-2 text-sm">
    <summary>Öğün sınırları · {count ? count+' öge zorunlu' : 'İsteğe bağlı'}</summary>
    <p className="my-2 muted">Yazdığın her sınır zorunlu ve dahildir. Boş taraf serbesttir.
      Sabit satırlar da öğün toplamına katılır. Bu sınırlar yalnız bu aramada kullanılır.</p>
    {Object.entries(labels).map(([code,label])=><div className="meal-limit" key={code}>
      <strong>{label} ({code==='energy'?'kcal':'g'})</strong>
      <input aria-label={name+' '+label+' alt sınırı'} inputMode="decimal" placeholder="En az"
        value={limits[code]?.low ?? ''} onChange={e=>edit(code,'low',e.target.value)}/>
      <input aria-label={name+' '+label+' üst sınırı'} inputMode="decimal" placeholder="En çok"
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

export function MenuGenerator({meals,date,auto,apply}:Props) {
  const owner = useOwner()
  const [options,setOptions] = useState<Options>()
  const [slots,setSlots] = useState<Slot[]>([])
  const [excluded,setExcluded] = useState<CatalogItem[]>([])
  const [preferred,setPreferred] = useState<CatalogItem[]>([])
  const [targets,setTargets] = useState(()=>goals())
  const [mealLimits,setMealLimits] = useState<Limits[]>(()=>meals.map(()=>({})))
  const [reviewed,setReviewed] = useState(false)
  const [result,setResult] = useState<Preview>()
  const [index,setIndex] = useState(0)
  const [busy,setBusy] = useState('')
  const [error,setError] = useState('')
  const serial = useRef(0)
  // Editor remounts this panel when the case, date, meals or draft mode changes.
  useLayoutEffect(()=>()=>{serial.current++},[])

  function clear() {
    serial.current++
    setBusy('')
    setError('')
    setResult(undefined)
    setReviewed(false)
    setIndex(0)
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

  function changeSlot(i:number,next:Slot) {
    clear()
    setSlots(slots.map((slot,j)=>i===j ? next : slot))
  }
  function changeGoal(code:string,patch:Partial<Goal>) {
    clear()
    setTargets({...targets,[code]:{...targets[code],...patch}})
  }

  const candidate = result?.candidates[index]
  const notice = auto ? 'Otomatik taslak açık. Değişiklik korumalı taslağa yazılacak.'
    : owner ? 'Kalıcı kayıt için ayrıca kaydet.' : 'Değişiklik yalnız bu oturumda kalır.'

  async function run(accept:boolean) {
    if (busy || !reviewed) return
    if (accept && (!candidate || !window.confirm(
      `Alternatif ${index+1} kilitsiz satırların yerine uygulansın mı? ${notice}`))) return
    const id = ++serial.current
    const settings = slots.map(slot=>({...slot,extra:slot.extra.map(group=>group.map(
      ({fdc,recipe,revision,unit,measure,low,high,step})=>({fdc,recipe,revision,unit,measure,low,high,step})))}))
    const input = {client:owner?.client,case:owner?.case,date,meals,
      scenario:{reviewed,targets,mealLimits,slots:settings,excluded:excluded.map(item=>item.fdc),preferred:preferred.map(item=>item.fdc)}}
    setError('')
    setBusy(accept?'Seçim yeniden doğrulanıyor…':'Menüler karşılaştırılıyor…')
    try {
      if (accept) {
        const next = await request<{meals:GeneratedMeal[]}>('menu_apply',
          {...input,confirmed:true,index,token:result!.token})
        if (id===serial.current) apply(next.meals)
      } else {
        const data = await request<Preview>('menu_preview',input)
        if (id===serial.current) {setResult(data);setIndex(0)}
      }
    } catch (e) {
      if (id===serial.current) {clear();setError(message(e))}
    } finally {
      if (id===serial.current) setBusy('')
    }
  }

  return <section className="generator mb-5">
    <details onToggle={e=>{
      if (e.currentTarget!==e.target) return
      if (e.currentTarget.open) void load()
      else clear()
    }}>
      <summary><Utensils size={17} className="inline mr-2"/>Günlük menü oluştur
        <span className="ml-3 muted font-normal text-sm">Kurgusal örnek · En fazla 3 alternatif</span>
      </summary>
      {options && <>
        <p className="muted mt-3 text-sm">{date} · USDA SR Legacy 2018-04 · Net gramlar kullanılır.
          Hastalık profili, alerjen ve çapraz temas denetimi yoktur.</p>
        <fieldset disabled={!!busy} className="min-w-0">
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
                <select className="m-0 w-44" value={kind} aria-label={m.name+' için içerik'}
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
                <summary>{customized?extra.length+' grup':count+' birleşim'} · Besin ve gramları seç</summary>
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
              <MealLimits name={m.name} limits={mealLimits[i]} change={next=>{
                clear()
                setMealLimits(mealLimits.map((v,j)=>i===j ? next : v))
              }}/>
            </div>
          })}
          <FoodList items={excluded} change={items=>{clear();setExcluded(items)}}/>
          <FoodList prefer items={preferred} change={items=>{clear();setPreferred(items)}}/>
          <div className="flex flex-wrap justify-between items-center gap-2 mt-5">
            <h3>Günlük arama hedefleri</h3>
            <button type="button" onClick={()=>{clear();setTargets(goals(true))}}>Örnek hedefleri doldur</button>
          </div>
          <p className="text-sm my-2">Öncelik yukarıdan aşağıya. Üst değeri boş bırakırsan tek değer kullanılır.
            Zorunlu aralığın iki ucu dahildir. Diğer hedefler sıralamayı belirler.
            Bu hedefler arşivdeki hedefleri değiştirmez ve kaydedilmez.</p>
          {Object.entries(targets).map(([code,g])=><div key={code} className="generator-goal">
            <strong>{labels[code]} ({code==='energy'?'kcal':'g'})</strong>
            <input aria-label={labels[code]+' hedefi'} placeholder="Hedef / alt" inputMode="decimal" value={g.low}
              onChange={e=>changeGoal(code,{low:e.target.value})}/>
            <input aria-label={labels[code]+' üst değeri'} placeholder="Üst" inputMode="decimal" value={g.high}
              onChange={e=>changeGoal(code,{high:e.target.value})}/>
            <label><input type="checkbox" aria-label={labels[code]+' zorunlu'} checked={g.required}
              onChange={e=>changeGoal(code,{required:e.target.checked})}/>Zorunlu</label>
          </div>)}
          <label className="my-4"><input type="checkbox" checked={reviewed}
            onChange={e=>{clear();setReviewed(e.target.checked)}}/>
            Kurgusal hedefleri, izinli besin ve miktarları, kilitleri, alerji ve intoleransları kontrol ettim.
          </label>
          {!result && <button className="primary" type="button" disabled={!reviewed}
            onClick={()=>run(false)}>Alternatifleri oluştur <ArrowRight/></button>}
        </fieldset>
      </>}
      {busy && <div role="status" className="flex items-center gap-3 mt-3">{busy}
        <button type="button" onClick={clear}>Vazgeç</button></div>}
      {error && <p className="mt-3" role="alert">{error}</p>}
      {result && <div className="mt-4 text-sm" aria-live="polite">
        {!!result.removed && <div className="mb-2">
          <strong>{fmt(result.removed)} öğün seçeneği dışlama nedeniyle aramadan çıkarıldı.</strong>
          {result.reasons.map(detail=><p key={detail}>{detail}</p>)}
        </div>}
        <p>{fmt(result.checked)} birleşim · {fmt(result.incomplete)} eksik veri · {fmt(result.violations)} sınır ihlali
          {' · '}<strong>{fmt(result.distinct)} farklı içerik</strong></p>
        {!candidate && <p className="mt-2">Bu seçeneklerle uygun aday yok. Zorunlu sınırları ve içerikleri kontrol et.</p>}
        {!!result.ranges?.length && <div className="my-3">
          <strong>Seçeneklerin karşılayamadığı sınırlar</strong>
          {result.ranges.map(r=><p key={r.code+':'+r.meal}>
            {r.meal ? meals[r.meal-1].name : 'Gün'} · {labels[r.code]} ·
            {' '}{boundText(r)} {r.unit} mevcut · {r.sign==='>='?'en az':'en çok'} {decimal(r.limit)} {r.unit} gerekli
          </p>)}
          <p className="muted">Dışlamalardan sonra her öge ayrı hesaplandı. Ara değerlerin hepsi seçilemeyebilir.</p>
        </div>}
        {Object.entries(result.failures).map(([key,n])=>{
          const [code,side,third] = key.split(':')
          const missing=code==='eksik'
          const meal=Number(missing ? side : third)
          return <p key={key} className="muted">{meal ? meals[meal-1].name : 'Gün'} · {labels[missing ? third : code]}
            {' '}{missing?'eksik':side==='low'?'altında':'üstünde'} · {fmt(n)}</p>
        })}
        {Object.keys(result.failures).length>1 && <p className="muted">Bir birleşim birden fazla satırda sayılabilir.</p>}
        {candidate && <>
          <p className="muted">Yalnız gramları değişen menüler tek içerik sayılır. Her içerikten en yakın aday tutulur.</p>
          <div className="flex gap-2 flex-wrap my-3">
            {result.candidates.map((c,i)=><button key={i} type="button" disabled={!!busy} aria-pressed={i===index}
              onClick={()=>setIndex(i)}>Alternatif {i+1} · {summaryNumber(c.totals[0].value)} kcal</button>)}
          </div>
          <div className="generator-results">
            {candidate.meals.map((entry,i)=><div className="metric" key={i}>
              <strong>{entry.at} · {entry.name}</strong>
              {Object.entries(entry.amounts ?? {}).map(([code,value])=><p key={code} className="meal-check">
                <Check size={14} className="inline"/> {labels[code]} <span title={decimal(value)}>{summaryNumber(value)}</span>
                {' '+(code==='energy'?'kcal':'g')} · {boundText(mealLimits[i][code])}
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
          {!!preferred.length && <p className="mt-3">Karşılanan tercihler · {candidate.matched.length} / {preferred.length}
            {preferred.filter(item=>candidate.matched.includes(item.fdc!)).map(item=>' · '+item.name).join('')}</p>}
          <table className="w-full text-left mt-4">
            <thead><tr><th>Öge</th><th>Hedef</th><th>Toplam</th><th>Durum</th><th>Fark</th></tr></thead>
            <tbody>{candidate.totals.map(t=>{
              const goal=targets[t.code]
              return <tr key={t.code}><th>{labels[t.code]}</th>
                <td>{decimal(goal.low)}{goal.high && '–'+decimal(goal.high)} {t.unit}
                  {goal.required && <small className="block">Zorunlu</small>}</td>
                <td title={decimal(t.value)}>{summaryNumber(t.value)} {t.unit}</td><td>{t.status}</td>
                <td title={decimal(t.difference)}>{summaryNumber(t.difference)} {t.unit}</td></tr>
            })}</tbody>
          </table>
          <p className="muted text-xs mb-4 mt-2">Tabloda en fazla dört ondalık gösterilir. Sınırlar yuvarlamadan önce denetlenir.
            Toplam ve farkın ayrıntısını görmek için değerin üzerine gel.</p>
          <p>{notice} Kilitsiz satırlar değişir. Tek adımda geri alabilirsin.</p>
        </>}
        {!busy && <div className="flex gap-2 mt-3">
          {candidate && <button type="button" className="primary" onClick={()=>run(true)}><Check/>Editöre uygula</button>}
          <button type="button" onClick={clear}>Önizlemeyi kapat</button>
        </div>}
      </div>}
    </details>
  </section>
}
