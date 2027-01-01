import type {Meal} from './Editor'

type Reviewed = {total:number, excluded:number}
export type MealOptions = Reviewed | (Reviewed & {
  missing:number, outside:number, unmatched:number, usable:number, distinct:number
})

type Props = {rows:MealOptions[], meals:Meal[], date?:string, distinct:number}
const fmt = (value:number)=>value.toLocaleString('tr-TR')

export function MenuOptions({rows,meals,date,distinct}:Props) {
  const searched = 'usable' in rows[0]
  return <details className="metric my-3" open={distinct<3}>
    <summary className="cursor-pointer font-semibold">Öğün seçenekleri ve içerik çeşitliliği</summary>
    <div className="overflow-x-auto">
      <table className="w-full text-right">
        <caption className="text-left my-2">{date && date+' · '}Öğün başına seçenek sayıları</caption>
        <thead><tr>
          <th className="text-left">Öğün</th><th>Toplam</th><th>Dışlanan</th>
          {searched && <>
            <th>Eksik veri</th><th>Öğün sınırı</th><th>Eşleşmeyen</th>
            <th>Uygun</th><th>Farklı içerik</th>
          </>}
        </tr></thead>
        <tbody>{rows.map((row,i)=><tr key={i}>
          <th scope="row" className="text-left wrap-anywhere">
            {meals[i].name}<span className="block muted font-normal">{meals[i].at}</span>
          </th>
          <td>{fmt(row.total)}</td><td>{fmt(row.excluded)}</td>
          {'usable' in row && <>
            <td>{fmt(row.missing)}</td><td>{fmt(row.outside)}</td><td>{fmt(row.unmatched)}</td>
            <td>{fmt(row.usable)}</td>
            <td className="font-bold bg-[var(--hover)]">{fmt(row.distinct)}</td>
          </>}
        </tr>)}</tbody>
      </table>
    </div>
    {searched && <>
      <p className="mt-2">Her öğün seçeneği bir kez sayılır. “Öğün sınırı” o öğünün sınırlarına uymayanları,
        “Eşleşmeyen” ise bu sınırları sağladığı hâlde hiçbir uygun gün oluşturamayanları gösterir.</p>
      <p className="mt-1 muted">“Uygun” en az bir geçerli güne giren seçenekleri gösterir.
        Farklı içerik sayısı tüm uygun günleri kapsar. Aynı besin ve tariflerin farklı miktarları tek içeriktir.</p>
    </>}
  </details>
}
