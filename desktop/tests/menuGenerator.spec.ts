import {test, expect, type Page} from '@playwright/test'

test.beforeEach(async ({page})=>{
  await page.addInitScript(()=>{
    const state:any = {calls:[],pause:'',release:null,stale:false}
    const groups = Object.fromEntries(['Kahvaltı','Öğle','Akşam'].map(kind=>[kind,[[
      {key:'1:50',fdc:'1',name:'Örnek A',grams:'50'},{key:'2:75',fdc:'2',name:'Örnek B',grams:'75'}
    ]]]))
    Object.assign(window,{generatorTest:state,__TAURI_INTERNALS__:{
      invoke:async (_:string,{payload:p}:any)=>{
        state.calls.push(p)
        if (p.action===state.pause) await new Promise(resolve=>{state.release=resolve})
        if (p.action==='summary') return {bmi:'25',low:'50',high:'80',within:true}
        if (p.action==='list') return ['A','B'].map(id=>({id,revision:'v1',name:'Vaka '+id,workspace:true,
          patient:{age:'45',gender:'male',height_cm:'175',weight_kg:'95'}}))
        if (p.action==='plan_list' || p.action==='lab_list') return []
        if (p.action==='case_draft_read') return {draft:null}
        if (p.action==='plan_save') return {id:'new',meals:p.meals,kind:p.kind}
        if (p.action==='search') return [{fdc:'3',name:'Kilitli besin'}]
        if (p.action==='plan') {
          const value=p.meals.flatMap((m:any)=>m.lines).reduce((n:number,r:any)=>n+Number(r.grams),0)
          return {meals:p.meals.map(()=>[]),shares:null,
            nutrients:[{code:'energy',unit:'kcal',name:'Enerji',value:String(value),gaps:[]}]}
        }
        if (p.action==='menu_options') return groups
        if (p.action==='menu_search') {
          if (p.term==='dilim') return [{fdc:'1',name:'Ders ekmeği',
            measures:[{label:'1 dilim',grams:'25',provider:'Örnek',release:'1'}]}]
          if (p.term==='çorba') return [{recipe:5,revision:2,name:'Ders çorbası',final:'600',servings:3,
            ingredients:[{fdc:'99',name:'Ders malzemesi',grams:'75'}]}]
          return [{fdc:'99',name:'Ders malzemesi'}]
        }
        if (p.action==='menu_preview' || p.action==='menu_apply') {
          if (p.scenario.mealLimits?.[0]?.energy?.high==='20') {
            return {token:'none',checked:8,distinct:0,incomplete:0,violations:8,candidates:[],
              failures:{'energy:high:1':8,'eksik:2:protein':1},
              ranges:[{meal:1,code:'energy',unit:'kcal',low:'50',high:'75',sign:'<=',limit:'20'}]}
          }
          const candidates = ['50','75'].map((grams,i)=>({
            matched:[],
            meals:p.meals.map((m:any,j:number)=>{
              const slot = p.scenario.slots[j]
              const choice=slot.extra[0]?.[0]
              if (choice?.measure) return {name:m.name,at:m.at,locked:false,
                measures:{0:{...choice.measure,count:'1.5'}},lines:[{name:'Ders ekmeği',fdc:'1',grams:'37.5'}]}
              if (slot.kind==='locked') return {...m,locked:true}
              if (slot.kind==='replace') return {...m,locked:false,changedRow:slot.row,
                lines:m.lines.map((_:any,k:number)=>k===slot.row
                  ? {recipe:5,revision:2,name:'Ders çorbası',grams:'200'}
                  : {name:'Korumalı',grams:'90'})}
              return {name:m.name,at:m.at,locked:false,lines:[{fdc:String(i+1),name:'Yeni '+i,grams}],
                amounts:p.scenario.mealLimits?.[j]?.energy ? {energy:grams} : undefined}
            }),
            totals:[{code:'energy',unit:'kcal',value:p.scenario.slots[0].kind==='replace'
              ? '1749.999999999999999999' : String(3*Number(grams)),status:'altında',difference:'-0.000000000000000001'}]
          }))
          if (p.action==='menu_preview') return {token:'reviewed',checked:8,distinct:2,incomplete:0,
            violations:0,failures:{},candidates}
          if (state.stale || p.token!=='reviewed' || p.confirmed!==true) return {error:'Katalog değişti.'}
          return {meals:candidates[p.index].meals}
        }
        return {error:'Deneme'}
      }
    }})
  })
  await page.goto('/')
})

const nav = (page:Page, name:string)=>page.locator('aside').getByText(name).click()
const panel = (page:Page)=>page.locator('.generator')

async function prepare(page:Page) {
  await panel(page).getByText(/Günlük menü oluştur/).click()
  await panel(page).getByText('Örnek hedefleri doldur').click()
  await panel(page).getByLabel(/Kurgusal hedefleri/).check()
  await panel(page).getByText('Alternatifleri oluştur').click()
}

async function pause(page:Page,action:string) {
  await page.evaluate(action=>{(window as any).generatorTest.pause=action},action)
}

async function release(page:Page) {
  await expect.poll(()=>page.evaluate(()=>!!(window as any).generatorTest.release)).toBe(true)
  await page.evaluate(()=>{(window as any).generatorTest.release()})
}

test('preview, discard, confirm, undo and redo preserve a locked row',async ({page})=>{
  await page.setViewportSize({width:900,height:720})
  await nav(page,'Menü editörü')
  await page.getByRole('searchbox').fill('örnek')
  await page.getByRole('button',{name:/Kilitli besin/}).click()
  const grams = page.getByLabel('Net gram')
  await grams.fill('83,25')
  await prepare(page)
  const box = panel(page)
  await expect(box.getByLabel('Kahvaltı için içerik')).toHaveValue('locked')
  await expect(box.getByText('Kilitli · Korunacak')).toBeVisible()
  await expect(grams).toHaveCount(1)
  await expect.poll(()=>page.evaluate(()=>document.body.scrollWidth)).toBe(900)
  await box.getByText(/Alternatif 2 ·/).click()
  page.once('dialog',d=>d.dismiss())
  await box.getByText('Editöre uygula').click()
  await expect(grams).toHaveCount(1)
  page.once('dialog',d=>d.accept())
  await box.getByText('Editöre uygula').click()
  await expect(grams).toHaveCount(3)
  await expect(grams.first()).toHaveValue('83,25')
  await expect(grams.last()).toHaveValue('75')
  await page.keyboard.press('Control+z')
  await expect(grams).toHaveCount(1)
  await expect(grams).toHaveValue('83,25')
  await page.keyboard.press('Control+y')
  await expect(grams).toHaveCount(3)
  await expect(grams.last()).toHaveValue('75')
  const actions = await page.evaluate(()=>(window as any).generatorTest.calls.map((p:any)=>p.action))
  expect(actions.filter((a:string)=>a==='menu_apply')).toHaveLength(1)
  expect(actions).not.toContain('plan_save')
})

test('changing inputs invalidates consent and a stale catalog cannot replace the day',async ({page})=>{
  await nav(page,'Menü editörü')
  await prepare(page)
  const box = panel(page)
  await expect(box.getByText('Editöre uygula')).toBeVisible()
  await box.getByLabel('Enerji hedefi').fill('1600')
  await expect(box.getByText('Editöre uygula')).toHaveCount(0)
  await expect(box.getByText('Alternatifleri oluştur')).toBeDisabled()
  await box.getByText(/Besin ve gramları seç/).first().click()
  await box.getByLabel(/Örnek B/).first().uncheck()
  await box.getByLabel('Protein zorunlu').check()
  await box.getByLabel(/Kurgusal hedefleri/).check()
  await box.getByText('Alternatifleri oluştur').click()
  await page.evaluate(()=>{(window as any).generatorTest.stale=true})
  page.once('dialog',d=>d.accept())
  await box.getByText('Editöre uygula').click()
  await expect(box.getByRole('alert')).toContainText('Katalog değişti')
  await expect(page.getByLabel('Net gram')).toHaveCount(0)
  const last = await page.evaluate(()=>(window as any).generatorTest.calls.find((p:any)=>p.action==='menu_apply'))
  expect(last.scenario.slots[0].choices).toEqual(['1:50'])
  expect(last.scenario.targets.protein.required).toBe(true)
})

test('a late confirmation cannot overwrite a manual edit',async ({page})=>{
  await nav(page,'Menü editörü')
  await prepare(page)
  await pause(page,'menu_apply')
  page.once('dialog',d=>d.accept())
  await panel(page).getByText('Editöre uygula').click()
  await expect(panel(page).getByRole('status')).toContainText('doğrulanıyor')
  await page.getByLabel('Öğün adı').first().fill('Yeni isim')
  await release(page)
  await expect(page.getByLabel('Öğün adı').first()).toHaveValue('Yeni isim')
  await expect(page.getByLabel('Net gram')).toHaveCount(0)
})

test('a ranged recipe replaces one row, keeps the other verbatim and undoes together',async ({page})=>{
  await page.setViewportSize({width:900,height:720})
  await nav(page,'Menü editörü')
  for (const grams of ['42,50','120']) {
    await page.getByRole('searchbox').fill('örnek')
    await page.getByRole('button',{name:/Kilitli besin/}).click()
    await page.getByLabel('Net gram').last().fill(grams)
  }
  const box=panel(page)
  await box.getByText(/Günlük menü oluştur/).click()
  await box.getByLabel('Kahvaltı için içerik').selectOption('replace')
  await box.getByLabel('Değiştirilecek satır').selectOption('1')
  const slot=box.locator('.generator-slot').first()
  await slot.getByText('Katalogdan seçenek ekle').click()
  await slot.getByLabel('Katalogda ara').fill('çorba')
  await slot.getByRole('button',{name:/Ders çorbası/}).click()
  await slot.getByText(/Tarif malzemeleri/).click()
  await expect(slot.getByText(/FDC 99/)).toBeVisible()
  await slot.getByLabel('Miktar / alt').fill('0,5')
  await slot.getByLabel('Üst',{exact:true}).fill('1,5')
  await slot.getByLabel('Adım',{exact:true}).fill('0,5')
  await box.getByText('Örnek hedefleri doldur').click()
  await box.getByLabel(/Kurgusal hedefleri/).check()
  await box.getByText('Alternatifleri oluştur').click()
  await expect(box.getByText(/Yalnız 2. satır/)).toBeVisible()
  await expect(box.getByTitle('1749,999999999999999999')).toHaveText('1.750 kcal')
  await expect(box.getByRole('cell',{name:'altında'})).toBeVisible()
  await expect(box.getByTitle('-0,000000000000000001')).toHaveText('-1,00e-18 kcal')
  await expect.poll(()=>page.evaluate(()=>document.body.scrollWidth)).toBe(900)
  page.once('dialog',d=>d.accept())
  await box.getByText('Editöre uygula').click()
  const first=page.locator('[data-meal]').first()
  await expect(first.getByLabel('Net gram').first()).toHaveValue('42,50')
  await expect(first.getByLabel('Net gram').last()).toHaveValue('200')
  await expect(first).toContainText('Kilitli besin')
  await expect(first).toContainText('Ders çorbası')
  const args=await page.evaluate(()=>(window as any).generatorTest.calls.find((p:any)=>p.action==='menu_apply'))
  expect(args.scenario.slots[0].extra).toEqual([[
    {recipe:5,revision:2,unit:'porsiyon',low:'0,5',high:'1,5',step:'0,5'}
  ]])
  await page.keyboard.press('Control+z')
  await expect(page.getByLabel('Net gram')).toHaveCount(2)
  await expect(first.getByLabel('Net gram').last()).toHaveValue('120')
})

test('custom groups, food preferences and exclusions require fresh review',async ({page})=>{
  await nav(page,'Menü editörü')
  const box=panel(page)
  await box.getByText(/Günlük menü oluştur/).click()
  await box.getByLabel('Öğle için içerik').selectOption('custom')
  const slot=box.locator('.generator-slot').nth(1)
  await slot.getByText('Yeni grup ekle').click()
  await expect(slot.locator('.menu-group')).toHaveCount(2)
  await slot.getByText('Grubu kaldır').last().click()
  await slot.getByText('Katalogdan seçenek ekle').click()
  await slot.getByLabel('Katalogda ara').fill('99')
  await slot.getByRole('button',{name:/Ders malzemesi/}).click()
  await slot.getByLabel('Miktar / alt').fill('110')
  await box.getByText(/Eşitlikte tercih et/).click()
  await box.getByLabel('Tercih edilecek besin').fill('99')
  await box.getByRole('button',{name:/^Ders malzemesi/}).click()
  await box.getByText('Örnek hedefleri doldur').click()
  await box.getByLabel(/Kurgusal hedefleri/).check()
  await box.getByText('Alternatifleri oluştur').click()
  await expect(box.getByText(/Karşılanan tercihler/)).toBeVisible()
  const input=await page.evaluate(()=>(window as any).generatorTest.calls.find((p:any)=>p.action==='menu_preview'))
  expect(input.scenario.preferred).toEqual(['99'])
  expect(input.scenario.slots[1].extra[0][0].fdc).toBe('99')
  await box.getByRole('button',{name:/Tercihi kaldır/}).click()
  await expect(box.getByText('Editöre uygula')).toHaveCount(0)
  await box.getByText(/Bu günün dışında bırak/).click()
  await box.getByLabel('Dışlanacak besin').fill('99')
  await box.getByRole('button',{name:/^Ders malzemesi/}).click()
  await expect(box.getByText('Alternatifleri oluştur')).toBeDisabled()
  await expect(box.getByText(/Bu günün dışında bırak · 1 besin/)).toBeVisible()
})

test('catalog measure shows source and clears amounts and approval on unit changes',async ({page})=>{
  await nav(page,'Menü editörü')
  const box=panel(page)
  await box.getByText(/Günlük menü oluştur/).click()
  await box.getByLabel('Öğle için içerik').selectOption('custom')
  const slot=box.locator('.generator-slot').nth(1)
  await slot.getByText('Katalogdan seçenek ekle').click()
  await slot.getByLabel('Katalogda ara').fill('dilim')
  await slot.getByRole('button',{name:/Ders ekmeği/}).click()
  const unit=slot.getByLabel('Kayıtlı ölçü')
  const low=slot.getByLabel('Miktar / alt')
  await low.fill('50')
  await unit.selectOption('1 dilim')
  await expect(low).toHaveValue('')
  await expect(slot.getByText(/1 kat = 1 dilim · 25 g · Örnek 1/)).toBeVisible()
  await low.fill('1,5')
  await box.getByText('Örnek hedefleri doldur').click()
  await box.getByLabel(/Kurgusal hedefleri/).check()
  await box.getByText('Alternatifleri oluştur').click()
  await expect(box.getByText(/1,5 × 1 dilim · 25 g · Örnek 1/)).toBeVisible()
  const p=await page.evaluate(()=>(window as any).generatorTest.calls.find((p:any)=>p.action==='menu_preview'))
  expect(p.scenario.slots[1].extra[0][0]).toMatchObject({unit:'measure',low:'1,5',
    measure:{label:'1 dilim',grams:'25',provider:'Örnek',release:'1'}})
  await unit.selectOption('')
  await expect(low).toHaveValue('')
  await expect(box.getByText('Editöre uygula')).toHaveCount(0)
  await expect(box.getByLabel(/Kurgusal hedefleri/)).not.toBeChecked()
})

test('meal bounds survive template changes and invalidate consent and stale candidates',async ({page})=>{
  await nav(page,'Menü editörü')
  const box=panel(page)
  await prepare(page)
  const slot=box.locator('.generator-slot').first()
  await slot.getByText(/Öğün sınırları/).click()
  const high=slot.getByLabel('Kahvaltı Enerji üst sınırı')
  await high.fill('20')
  await expect(box.getByText('Editöre uygula')).toHaveCount(0)
  await expect(box.getByLabel(/Kurgusal hedefleri/)).not.toBeChecked()
  await box.getByLabel('Kahvaltı için içerik').selectOption('Öğle')
  await expect(high).toHaveValue('20')
  await box.getByLabel(/Kurgusal hedefleri/).check()
  await box.getByText('Alternatifleri oluştur').click()
  await expect(box.getByText(/Kahvaltı · Enerji · 50–75 kcal mevcut · en çok 20 kcal gerekli/)).toBeVisible()
  await expect(box.getByText('Kahvaltı · Enerji üstünde · 8')).toBeVisible()
  await expect(box.getByText('Öğle · Protein eksik · 1')).toBeVisible()
  await expect(box.getByText('Editöre uygula')).toHaveCount(0)
  await high.fill('80')
  await box.getByLabel(/Kurgusal hedefleri/).check()
  await box.getByText('Alternatifleri oluştur').click()
  await expect(box.locator('.meal-check')).toContainText('50 kcal · en çok 80')
  await box.getByText(/Alternatif 2 ·/).click()
  await expect(box.locator('.meal-check')).toContainText('75 kcal · en çok 80')
  await slot.getByText('Bu öğünün sınırlarını temizle').click()
  await expect(high).toHaveValue('')
  await expect(box.getByText('Alternatifleri oluştur')).toBeDisabled()
  await expect(page.getByLabel('Net gram')).toHaveCount(0)
})

test('client change discards a pending result and auto draft is disclosed before apply',async ({page})=>{
  page.on('dialog',d=>d.accept())
  await nav(page,'Kayıtlar')
  await page.getByRole('button',{name:/Vaka A/}).click()
  await nav(page,'Menü editörü')
  await pause(page,'menu_preview')
  await prepare(page)
  await expect(panel(page).getByRole('status')).toContainText('karşılaştırılıyor')
  await nav(page,'Kayıtlar')
  await page.getByRole('button',{name:/Vaka B/}).click()
  await nav(page,'Menü editörü')
  await release(page)
  await expect(panel(page).getByText('Editöre uygula')).toHaveCount(0)
  await pause(page,'')
  await page.getByLabel('Otomatik taslak').check()
  await prepare(page)
  await expect(panel(page).getByText(/Otomatik taslak açık/)).toBeVisible()
  await page.getByLabel('Plan tarihi').fill('2027-03-21')
  await expect(panel(page).getByText('Editöre uygula')).toHaveCount(0)
  await prepare(page)
  await panel(page).getByText('Editöre uygula').click()
  await expect(page.getByLabel('Net gram')).toHaveCount(3)
  await expect.poll(()=>page.evaluate(()=>(window as any).generatorTest.calls.some((p:any)=>
    p.action==='plan_save' && p.client==='B' && p.kind==='draft' && p.date==='2027-03-21' &&
    p.meals.every((m:any)=>m.lines.length===1)))).toBe(true)
})
