type Main = {name:string,dates:string[],distinct:number,ceiling:number} &
  ({fdc:string}|{recipe:number,revision:number})

export type WeekConflict = {
  kind:'content'|'empty'|'limit'|'adjacent'|'combined',message:string
  days:{date:string,distinct:number,fixed:boolean}[]
  distinct:number,mains:Main[],omitted:number,ceiling:number
}

const count=(n:number)=>n.toLocaleString('tr-TR')

export function WeekExplanation({issue,meal,limit,busy,inspect,openDay}:{
  issue:WeekConflict,meal:string,limit:number,busy:boolean,openDay?:(date:string)=>void
  inspect:(key:string,date?:string)=>void
}) {
  const {days,distinct,mains,ceiling,kind}=issue
  const renewing=!!openDay
  return <section className="metric my-3 wrap-anywhere" aria-label="Haftalık çakışma">
    <div role="alert">
      <strong>{renewing?'Yenileme engeli':'Hafta oluşturulamadı'} · {meal} · {days.length===7?'Hafta geneli':days.length+' tarih'}</strong>
      <p>{issue.message}</p>
    </div>
    {kind==='combined' && <p>Arama, tek başına sonucu açıklayan bir tarih veya kural belirleyemedi.</p>}
    {kind!=='empty' && <>
      <p className="mt-2">{days.length} tarih için toplam <b>{count(distinct)} farklı günlük içerik</b> var.
        Aynı içerik farklı tarihlerde veya gramajlarda bir kez sayılır.</p>
      <table className="w-full table-fixed text-left my-2" aria-label="İlk satır seçenekleri">
        <thead><tr><th className="w-1/3">İlk satır</th><th>Bulunduğu tarihler</th>
          <th className="w-1/6 text-right">İçerik</th><th className="w-1/6 text-right">En çok</th></tr></thead>
        <tbody>{mains.map(row=>{
          const id='fdc' in row?'FDC '+row.fdc:'Tarif '+row.recipe+' · Sürüm '+row.revision
          return <tr key={id}>
            <th scope="row">{row.name}<span className="block muted font-normal">{id}</span></th>
            <td>{row.dates.length===days.length?'Tümü':row.dates.join(', ')}</td>
            <td className="text-right">{count(row.distinct)}</td><td className="text-right">{row.ceiling} gün</td>
          </tr>
        })}</tbody>
      </table>
      {issue.omitted>0 && <p>{count(issue.omitted)} seçenek daha hesaba katıldı.</p>}
      <p className="muted">Her seçenek için farklı içerik sayısı, haftalık sınır ({limit} gün) ve art arda gelmeyen
        tarihler dikkate alınır. {ceiling<days.length ? ceiling+' gün hesaplanan üst sınırdır. ' : ''}
        Aynı tarihe birden fazla seçenek denk gelebilir. Hesap, hangi günlerin kesin doldurulacağını göstermez.</p>
    </>}
    <h4 className="mt-3">Günlük içerik sayıları</h4>
    <p className="muted">Tarihi seçerek o günün hedeflerine git.
      {renewing && ' Korunan günlerde yalnız mevcut menü, değişecek günlerde yalnız diğer seçenekler sayıldı.'}</p>
    <div className="week-conflict-days mt-2">
      {days.map(day=><button key={day.date} type="button" disabled={busy}
        onClick={()=>inspect('week-date',day.date)}>
        {day.date}<span className="text-xs muted">{day.fixed?'Korunan':renewing?'Yeni içerik':'İçerik'} · {count(day.distinct)}</span>
      </button>)}
    </div>
    <div className="flex flex-wrap gap-2 mt-3">
      {kind==='empty' && openDay && <button type="button" disabled={busy}
        onClick={()=>openDay(days[0].date)}>{days[0].date} gününü haftada aç</button>}
      <button type="button" disabled={busy} onClick={()=>inspect('week-main')}>Tekrar denetimine git</button>
      <button type="button" disabled={busy} onClick={()=>inspect('week-limit')}>Tekrar sınırına git</button>
      <button type="button" disabled={busy} onClick={()=>inspect('week-slot')}>Öğün seçeneklerine git</button>
    </div>
  </section>
}
