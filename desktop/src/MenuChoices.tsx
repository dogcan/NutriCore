import {useEffect, useState} from 'react'
import {Plus, X} from 'lucide-react'
import {message, request} from './api'
import type {Meal} from './Editor'

export type Measure = {label:string,grams:string,provider:string,release:string}
export type CatalogItem = {
  name:string, original?:string, fdc?:string, recipe?:number, revision?:number,
  measures?:Measure[],
  final?:string, servings?:number, ingredients?:{fdc:string,name:string,grams:string}[]
}
export type Portion = CatalogItem & {unit:string,low:string,high:string,step:string,measure?:Measure}

export function measureText(m:Measure) {
  return `${m.label} · ${m.grams.replace('.',',')} g · ${m.provider} ${m.release}`
}

function Description({item}:{item:CatalogItem}) {
  return <span className="min-w-0 text-left">
    <strong>{item.name}</strong>
    {item.fdc && <small className="block muted">FDC {item.fdc} {item.original}</small>}
    {item.recipe && <small className="block muted">Tarif {item.recipe} · {item.final} g / {item.servings} porsiyon</small>}
  </span>
}

function Picker({choose,foodLabel}:{choose:(item:CatalogItem)=>void,foodLabel?:string}) {
  const [term,setTerm] = useState('')
  const [hits,setHits] = useState<CatalogItem[]>()
  const [error,setError] = useState('')
  useEffect(()=>{
    let live = true
    if (!term.trim()) return
    const timer = setTimeout(()=>{
      request<CatalogItem[]>('menu_search',{term}).then(data=>{
        if (live) setHits(foodLabel ? data.filter(r=>r.fdc) : data)
      }).catch(e=>{if (live) setError(message(e))})
    },320)
    return ()=>{live=false;clearTimeout(timer)}
  },[term,foodLabel])

  return <div className="menu-picker">
    <input autoComplete="off" value={term} maxLength={100} aria-label={foodLabel ?? 'Katalogda ara'}
      placeholder={foodLabel?'Besin adı veya FDC numarası':'Besin, FDC numarası veya kayıtlı tarif'}
      onChange={e=>{setHits(undefined);setError('');setTerm(e.target.value)}}/>
    {error && <div role="alert">{error}</div>}
    {term.trim() && !error && <div className="hits" aria-live="polite">
      {!hits && 'Aranıyor…'}{hits?.length===0 && 'Eşleşme yok.'}
      {hits?.map(r=><button type="button" key={r.fdc ?? 'r'+r.recipe} className="record"
        onClick={()=>{choose(r);setTerm('');setHits(undefined)}}>
        <Plus/><Description item={r}/>
      </button>)}
    </div>}
  </div>
}

export function Additions({items,change}:{items:Portion[],change:(rows:Portion[])=>void}) {
  const [open,setOpen] = useState(false)
  function edit(i:number,patch:Partial<Portion>) {
    change(items.map((item,j)=>i===j ? {...item,...patch} : item))
  }
  return <>
    {items.map((r,i)=><div key={i} className="catalog-portion">
      <div className="flex items-center justify-between gap-2">
        <Description item={r}/>
        <button type="button" className="quiet" aria-label={'Seçeneği kaldır '+r.name}
          onClick={()=>change(items.filter((_,j)=>j!==i))}><X/></button>
      </div>
      {r.ingredients && <details className="mt-1">
        <summary>Tarif malzemeleri · Toplam net girdiler</summary>
        {r.ingredients.map((item,j)=><p key={j}>{item.name} · FDC {item.fdc} · {item.grams} g</p>)}
      </details>}
      {!!r.measures?.length && <label className="block mt-2">Kayıtlı ölçü
        <select className="block w-full mt-1" value={r.measure?.label ?? ''}
          onChange={e=>{
            const measure=r.measures?.find(m=>m.label===e.target.value)
            edit(i,{measure,unit:measure?'measure':'g',low:'',high:'',step:''})
          }}>
          <option value="">Net gram</option>
          {r.measures.map(m=><option key={m.label} value={m.label}>{measureText(m)}</option>)}
        </select>
      </label>}
      {r.measure && <p className="mt-2 text-sm">
        1 kat = {measureText(r.measure)}. Katsayı, yazılı ölçünün tamamıyla çarpılır.
      </p>}
      <div className="portion-fields">
        {r.recipe ? <label>Birim<select value={r.unit} onChange={e=>edit(i,{unit:e.target.value,low:'',high:'',step:''})}>
          <option value="porsiyon">Porsiyon</option><option value="g">Net gram</option>
        </select></label> : <strong>{r.measure?'Ölçü katı':'Net gram'}</strong>}
        <label>Miktar / alt<input value={r.low} inputMode="decimal" onChange={e=>edit(i,{low:e.target.value})}/></label>
        <label>Üst<input value={r.high} placeholder="İsteğe bağlı" inputMode="decimal"
          onChange={e=>edit(i,{high:e.target.value})}/></label>
        <label>Adım<input value={r.step} inputMode="decimal" onChange={e=>edit(i,{step:e.target.value})}/></label>
      </div>
    </div>)}
    <button type="button" className="my-2" aria-expanded={open} onClick={()=>setOpen(!open)}>
      {open ? 'Aramayı kapat' : <><Plus/>Katalogdan seçenek ekle</>}
    </button>
    {open && <Picker choose={item=>{
      change([...items,{...item,unit:item.recipe?'porsiyon':'g',low:'',high:'',step:''}])
      setOpen(false)
    }}/>}
  </>
}

export type FoodPreference = CatalogItem & {preferredMeal?:number}

export function FoodList({items,change,meals}:{
  items:FoodPreference[],change:(items:FoodPreference[])=>void,meals?:Meal[]
}) {
  const prefer = !!meals
  return <details className="my-4 text-sm">
    <summary>{prefer?'Eşitlikte tercih et':'Bu günün dışında bırak'} · {items.length} besin</summary>
    <p className="muted my-2">{prefer ?
      'Hedeflere uzaklıklar eşitse daha çok tercihi karşılayan gün öne çıkar. Öğün seçersen besin o öğünde varsa tercih karşılanır. Eşitlik sürerse seçtiğin besinlerin diğer öğünlerde daha az tekrarlandığı gün öne çıkar. Tercih satır eklemez veya aday elemez.' :
      'Yalnız seçtiğin FDC numarası hem doğrudan hem tarif içinde aranır. Diğer ürünler, alerjenler ve çapraz temas ayrıca kontrol edilmelidir.'}</p>
    <Picker foodLabel={prefer?'Tercih edilecek besin':'Dışlanacak besin'}
      choose={item=>{if (!items.some(r=>r.fdc===item.fdc)) change([...items,item])}}/>
    {items.map(r=><div key={r.fdc} className="mt-2">
      <div className="flex items-center justify-between gap-2 wrap-anywhere">
        <Description item={r}/>
        <button type="button" aria-label={(prefer?'Tercihi kaldır ':'Dışlamayı kaldır ')+r.name}
          onClick={()=>change(items.filter(v=>v!==r))}><X/></button>
      </div>
      {meals && <label className="mt-1">Öğün
        <select className="min-w-0" aria-label={r.name+' için tercih edilen öğün'}
          value={r.preferredMeal ?? ''} onChange={e=>{
            const preferredMeal=e.target.value ? Number(e.target.value) : undefined
            change(items.map(item=>item===r ? {...item,preferredMeal} : item))
          }}>
          <option value="">Herhangi bir öğün</option>
          {meals.map((meal,i)=><option key={meal.id} value={i+1}>{meal.at} · {meal.name}</option>)}
        </select>
      </label>}
    </div>)}
  </details>
}
