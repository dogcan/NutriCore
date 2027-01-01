import type {Meal} from './Editor'
import {labels} from './menuNumbers'

export type MissingSource = {
  meal:number, line:number, name:string, count:number,
  fdc:string|null, recipe:number|null, revision:number|null,
  nutrients:{code:string, unit:string, ingredients:{position:number,fdc:string}[]}[]
}

type Props = {rows:MissingSource[], meals:Meal[], date?:string, expanded:boolean}

export function MenuGaps({rows,meals,date,expanded}:Props) {
  return <details className="metric my-3" open={expanded}>
    <summary className="cursor-pointer font-semibold">Eksik verinin kaynakları · {rows.length} kayıt</summary>
    <p className="my-2">Aynı satırdaki porsiyon seçenekleri birlikte sayıldı. Bir birleşim birden fazla
      kaynaktan etkilenebilir. Toplam için yukarıdaki eksik veri sayısını kullan.</p>
    <table className="w-full text-left table-fixed wrap-anywhere">
      <caption className="text-left font-semibold mb-1">{date && date+' · '}Eksik katkılar</caption>
      <thead><tr><th>Öğün ve satır</th><th>Besin veya tarif</th><th>Eksik öge</th>
        <th className="text-right w-1/5">Etkilenen birleşim</th></tr></thead>
      <tbody>{rows.map(row=>{
        const meal=meals[row.meal-1]
        return <tr key={[row.meal,row.line,row.fdc,row.recipe,row.revision].join(':')}>
          <th scope="row">{meal.at} · {meal.name}<span className="block">{row.line}. satır</span></th>
          <td>{row.name}<span className="block muted">{row.fdc ? 'FDC '+row.fdc :
            'Tarif '+row.recipe+' v'+row.revision}</span></td>
          <td>{row.nutrients.map(n=><div key={n.code} className="mb-1">
            {n.code==='na' ? 'Sodyum' : labels[n.code]} ({n.unit})
            {n.ingredients.map(i=><p key={i.position} className="muted">{i.position}. malzeme · FDC {i.fdc}</p>)}
            {row.recipe && !n.ingredients.length && <p className="muted">Malzeme belirlenemedi.</p>}
          </div>)}</td>
          <td className="text-right">{row.count.toLocaleString('tr-TR')}</td>
        </tr>
      })}</tbody>
    </table>
  </details>
}
