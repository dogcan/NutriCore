import { test, expect } from '@playwright/test'

test('large record lists page the display and search all records',async ({page})=>{
  await page.addInitScript(()=>{
    const patient={age:45,gender:'male',height_cm:175,weight_kg:95}
    const rows=Array.from({length:5000},(_,i)=>({name:'Trial '+i,id:i.toString(16).padStart(8,'0'),
      day:'2026-01-01',patient}))
    Object.assign(window,{__TAURI_INTERNALS__:{invoke:async (_:string,{payload}:any)=>
      payload.action==='list'?{records:rows,unreadable:1}:{error:'Test'}}})
  })
  await page.goto('/')
  await page.locator('aside').getByText('Kayıtlar').click()
  const records=page.locator('.record')
  const search=page.getByLabel('Kayıtlarda ara')
  await expect(records).toHaveCount(50)
  await expect(page.getByText('Önceki sayfa')).toBeDisabled()
  await page.getByText('Sonraki sayfa').click()
  await expect(records.first()).toContainText('Trial 50')
  await search.fill('Trial 4999')
  await expect(records).toHaveCount(1)
  await expect(records.first()).toContainText('Trial 4999')
  await expect(page.getByText('Sonraki sayfa')).toHaveCount(0)
  await page.getByText('Aramayı temizle').click()
  await expect(records.first()).toContainText('Trial 0')
  await expect(page.getByRole('alert')).toContainText('1 kayıt açılamadı')
  await search.fill('Trial 4999')
  await records.click()
  await expect(page.getByLabel('Vaka etiketi')).toHaveValue('Trial 4999')
})

test('record search distinguishes Turkish labels, dates and short IDs without changing drafts', async ({page}) => {
  await page.addInitScript(() => {
    const patient = {age:'45',gender:'male',height_cm:'175',weight_kg:'95'}
    Object.assign(window, {__TAURI_INTERNALS__: {invoke:async (_:string,{payload}:any) =>
      payload.action === 'list' ? [
        {name:'İzmir Işık',id:'aaaaaaaa-1',day:'2026-01-02',patient},
        {name:'İzmir Işık',id:'bbbbbbbb-2',day:'2026-02-01',patient}
      ] : {error:'Test'}}})
  })
  await page.goto('/')
  const records = page.locator('aside').getByText('Kayıtlar')
  await records.click()
  const search = page.getByLabel('Kayıtlarda ara')
  const resume = page.getByRole('button', {name:'Vaka taslağına dön'})
  await expect(resume).toHaveCount(0)
  await search.fill('izmir  ışık  2026-02')
  await expect(page.locator('.record')).toHaveCount(1)
  await expect(page.locator('.record')).toContainText('bbbbbbbb')
  await search.fill('yok')
  await expect(page.getByText(/Eşleşen kayıt yok/)).toBeVisible()
  await page.getByText('Aramayı temizle').click()
  await expect(page.locator('.record')).toHaveCount(2)
  await search.fill('AAAAAAAA')
  await page.locator('.record').click()
  const label = page.getByLabel('Vaka etiketi')
  await label.fill('Taslak')
  await records.click()
  await expect(search).toHaveValue('')
  await expect(page.locator('.record').filter({hasText:'Açık danışan'})).toContainText('aaaaaaaa')
  page.once('dialog', dialog => dialog.dismiss())
  await page.locator('.record').last().click()
  await search.fill('bbbbbbbb')
  await expect(page.getByText('Taslak · aaaaaaaa')).toBeVisible()
  await resume.click()
  await expect(label).toHaveValue('Taslak')
  await records.click()
  page.once('dialog', dialog => dialog.accept())
  await page.locator('.record').last().click()
  await expect(label).toHaveValue('İzmir Işık')
  await records.click()
  await expect(resume).toHaveCount(0)
})

test('retry ignores an older pending record list', async ({page}) => {
  await page.addInitScript(() => {
    let count = 0
    Object.assign(window, {__TAURI_INTERNALS__: {invoke:async (_:string,{payload}:any) => {
      if (payload.action !== 'list') return {error:'Test'}
      if (++count === 1) return {error:'Liste açılamadı'}
      if (count === 2) return new Promise(resolve => {
        Object.assign(window, {finishList: () => resolve({error:'Eski hata'})})
      })
      return []
    }}})
  })
  await page.goto('/')
  const records = page.locator('aside').getByText('Kayıtlar')
  await records.click()
  await page.getByText('Tekrar dene').click()
  await page.waitForFunction(() => !!(window as any).finishList)
  await records.click()
  await expect(page.getByText('Henüz açılabilir kayıt yok.')).toBeVisible()
  await page.evaluate(() => (window as any).finishList())
  await page.waitForTimeout(100)
  await expect(page.getByText('Henüz açılabilir kayıt yok.')).toBeVisible()
})

test('switch cancels or resets both drafts', async ({page}) => {
  await page.addInitScript(() => {
    Object.assign(window, {__TAURI_INTERNALS__: {
      invoke: async (_:string, {payload}:any) => payload.action === 'summary'
        ? {bmi:'24',category:'Test',low:'50',high:'80',within:true}
        : {error:'Test'}
    }})
  })
  await page.goto('/')
  const nav = (name:string) => page.locator('aside').getByText(name).click()
  await nav('Menü editörü')
  const meal = page.getByLabel('Öğün adı').first()
  await meal.fill('Taslak A')
  await meal.pressSequentially('123')
  await meal.press('Control+z')
  await expect(meal).toHaveValue('Kahvaltı')
  await meal.press('Control+y')
  await expect(meal).toHaveValue('Taslak A123')
  await meal.press('Control+z')
  await meal.fill('Taslak A')
  await expect(page.locator('.editor button[title^="Yinele"]')).toBeDisabled()
  await nav('Laboratuvar')
  const field = page.locator('.labs input[name=test]')
  await field.fill('Ölçüm A')
  await nav('Kayıtlar')
  await expect(page.getByText('Tekrar dene')).toBeVisible()
  await page.getByText('Menü taslağına dön').click()
  await expect(meal).toBeVisible()
  await nav('Kayıtlar')
  await page.getByText('Laboratuvar taslağına dön').click()
  await expect(field).toBeVisible()
  await nav('Değerlendirme')
  page.once('dialog', dialog => dialog.dismiss())
  await page.getByText('Yeni vaka').click()
  await expect(field).toHaveValue('Ölçüm A')
  await expect(meal).toHaveValue('Taslak A')
  page.once('dialog', dialog => dialog.accept())
  await page.getByText('Yeni vaka').click()
  await expect(field).toHaveValue('')
  await expect(meal).toHaveValue('Kahvaltı')
  await nav('Menü editörü')
  await expect(page.getByRole('button',{name:'Geri al',exact:true})).toBeDisabled()
})

test('unreadable records are distinct from an empty profile and refresh clears the warning', async ({page}) => {
  await page.addInitScript(() => {
    let attempts = 0
    Object.assign(window, {__TAURI_INTERNALS__: {invoke:async (_:string,{payload}:any) =>
      payload.action === 'list' && payload.includeStatus
        ? {records:[], unreadable:attempts++ ? 0 : 2} : {error:'Test'}}})
  })
  await page.goto('/')
  await page.locator('aside').getByText('Kayıtlar').click()
  await expect(page.getByRole('alert')).toContainText('2 kayıt açılamadı')
  await expect(page.getByText('Henüz açılabilir kayıt yok.')).toHaveCount(0)
  await page.getByText('Listeyi yenile').click()
  await expect(page.getByText('Henüz açılabilir kayıt yok.')).toBeVisible()
  await expect(page.getByRole('alert')).toHaveCount(0)
})

test('v2 update retains edits on conflict and advances the revision after success', async ({page}) => {
  await page.addInitScript(() => {
    const record = {id:'client-a',revision:'revision-1',name:'Test A',day:'2026-12-15',
      patient:{age:'45',gender:'male',height_cm:'175',weight_kg:'95'}}
    let attempts = 0
    Object.assign(window, {__TAURI_INTERNALS__: {
      invoke: async (_:string, {payload}:any) => {
        if (payload.action === 'list') return [record]
        if (payload.action === 'save') return {id:'client-b',revision:'copy-1',day:record.day}
        if (payload.action === 'summary') return {bmi:'31',category:'Test',low:'50',high:'80',within:false}
        if (payload.action !== 'update' || !payload.confirmed || payload.form.id !== record.id
            || payload.form.revision !== record.revision) return {error:'Beklenmeyen istek'}
        if (++attempts === 1) return {error:'Vaka değişti'}
        record.revision = 'revision-' + attempts
        return {id:record.id,revision:record.revision,day:record.day}
      }
    }})
  })
  await page.goto('/')
  page.on('dialog', dialog => dialog.accept())
  await page.getByText('Kayıtlar',{exact:true}).click()
  await page.getByRole('button', {name: /^Test A /}).click()
  const name = page.getByLabel('Vaka etiketi')
  const update = page.getByText('Vakayı güncelle')
  await name.fill('Test B')
  await page.getByText('Kopya kaydet').click()
  await expect(page.getByText('Açık danışanın asıl kaydı değişmedi.')).toBeVisible()
  await expect(page.getByText('client-a · v2')).toBeVisible()
  await expect(page.getByText('Kaydedilmemiş değişiklikler',{exact:true})).toBeVisible()
  await expect(update).toBeEnabled()
  await update.click()
  await expect(page.getByRole('alert')).toHaveText('Vaka değişti')
  await expect(name).toHaveValue('Test B')
  await update.click()
  await expect(page.getByText('Kaydedildi')).toBeVisible()
  await name.fill('Test C')
  await update.click()
  await expect(page.getByText('Kaydedildi')).toBeVisible()
})

test('case workflow and themes', async ({page}) => {
  await page.addInitScript(() => {
    let saved: any[] = []
    Object.assign(window, {__TAURI_INTERNALS__: {
      invoke: async (command:string, {payload}:any) => {
        if (command !== 'calculate') throw new Error('Unexpected command')
        if (payload.action === 'list') return saved
        if (payload.action === 'save' && payload.confirmed) {
          const record = {...payload.form, id:'test', day:'2026-12-15'}
          saved.push(record)
          return record
        }
        if (!payload.form.name || !payload.form.patient.age) return {error:'Eksik bilgi'}
        return {bmi:'31.02', category:'I. derece obezite', low:'56.65625',high:'76.5625',within:false}
      }
    }})
  })
  await page.goto('/')
  await expect(page.getByText('31,02')).toBeVisible()
  await page.screenshot({path:'test-results/light.png',fullPage:true})
  await page.setViewportSize({width:900,height:680})
  await page.getByText('Koyu tema').click()
  await expect(page.getByText('Açık tema')).toBeVisible()
  await expect.poll(() => page.evaluate(() => document.body.scrollWidth)).toBe(900)
  await page.screenshot({path:'test-results/dark.png',fullPage:true})
  await page.getByText('Yeni vaka').click()
  await expect(page.getByRole('alert')).toBeVisible()
  await expect(page.getByText('Kopya kaydet')).toBeDisabled()
  await page.getByText('Örnek vakayı aç').click()
  page.on('dialog', dialog => dialog.accept())
  await page.getByText('Kopya kaydet').click()
  await expect(page.getByText('Kaydedildi')).toBeVisible()
  await page.getByText('Kayıtlar',{exact:true}).click()
  await page.getByRole('button', {name:/Örnek 01 Açık danışan/}).click()
  await expect(page.getByText(/Görüşme/)).toBeVisible()
})

test('copy a meal with independent rows, totals and history', async ({page}) => {
  await page.addInitScript(()=>Object.assign(window,{__TAURI_INTERNALS__:{
    invoke:async (_:string,{payload:p}:any)=>{
      if (p.action==='search') return [{fdc:'1',name:'Elma'}]
      if (p.action==='plan') {
        const energy = (grams:number)=>[{code:'energy',name:'Enerji',unit:'kcal',value:String(grams),gaps:[]}]
        const sums = p.meals.map((m:any)=>m.lines.reduce((n:number,r:any)=>n+Number(r.grams),0))
        return {meals:sums.map(energy),nutrients:energy(sums.reduce((a:number,b:number)=>a+b,0)),shares:null}
      }
      if (p.action==='list') return []
      return {error:'Bu denemede kullanılmıyor'}
    }
  }}))
  await page.goto('/')
  await page.getByRole('button',{name:'Menü editörü'}).click()
  const copy = page.getByRole('button',{name:'Öğünü kopyala'})
  const meals = page.locator('[data-meal]')
  await copy.last().click()
  await expect(meals.nth(3).getByLabel('Öğün adı')).toHaveValue('Akşam (kopya)')
  await page.keyboard.press('Control+z')
  for (const grams of ['75.25','25']) {
    await page.getByRole('searchbox').fill('elma')
    await page.getByRole('button',{name:/Elma/}).click()
    await page.getByLabel('Net gram').last().fill(grams)
  }
  await copy.first().click()
  await expect(meals.nth(1).getByLabel('Öğün saati')).toHaveValue('08:00')
  await expect(page.getByLabel('Eklenecek öğün').locator('option:checked')).toHaveText('2. Kahvaltı (kopya)')
  await expect(page.locator('.totals')).toContainText('200,5 kcal')
  await page.keyboard.press('Control+z')
  await expect(meals).toHaveCount(3)
  await expect(page.locator('.totals')).toContainText('100,25 kcal')
  await page.keyboard.press('Control+y')
  await expect(meals.nth(1).getByLabel('Net gram').first()).toHaveValue('75.25')
  await meals.nth(1).getByLabel('Net gram').first().fill('50')
  await expect(meals.first().getByLabel('Net gram').first()).toHaveValue('75.25')
  await expect(page.locator('.totals')).toContainText('175,25 kcal')
})

test('build, adjust, drag and clear a plan', async ({page}) => {
  await page.addInitScript(() => {
    Object.assign(window, {__TAURI_INTERNALS__: {
      invoke: async (_:string, {payload}:any) => {
        if (payload.action === 'diabetes_options') return {scope:'Tip doğrulandı',matched:'Diyabet planı',fields:{estimate:'KH tahmini (g)',ratio:'Öğün İ/K'},
          methods:{pump:'Manuel pompa'},kinds:{rapid:'Hızlı etkili'},confirm:'Kurgusal örneği doğruladım',warning:'Eğitim'}
        if (payload.action === 'diabetes') return {
          counting:{daily:'Günlük KH değişimi • 1,38',
            exercise:payload.scenario.insulin?.confirmed ? {
              summary:[payload.scenario.insulin.method,payload.scenario.insulin.kind,payload.scenario.insulin.total,
                payload.scenario.observations[0].ratio].join(' / '),warning:'Eğitim',rows:[],sources:[]
            } : null,explanation:'',sources:[],
            tables:payload.scenario.observations ? [{title:'İleri sayım',headers:['Tahmin'],rows:[[payload.scenario.observations[0].estimate]]}] : []},
          title:payload.scenario.profile,headers:['KH'],rows:[[payload.scenario.goals?.[0] ?? payload.scenario.carbs]],
          totals:[],fiber:'Lif',source:'ADA',url:'',note:''
        }
        if (payload.action === 'kidney_options') return {
          profiles:{G4:'G4'},weights:{dry:'Kuru'},checks:{matched:'Plan eşleşiyor'}
        }
        if (payload.action === 'kidney') return payload.scenario.matched
          ? {profile:'G4 değerlendirmesi',rows:[],sources:[],note:'Kurgusal örnek'}
          : {error:'Kapsam eksik'}
        if (payload.action === 'sports_options') return {scope:'Kapsam',matched:'Tam gün',
          profiles:{high:{title:'Yüksek',eligible:'Uygun',fields:{kg:'Ölçülen kg',start:'Başlangıç'}}}}
        if (payload.action === 'sports') return {title:'Sporcu '+payload.scenario.kg,tables:[],notes:[],sources:[]}
        if (payload.action === 'review_options') return {scope:'Uygun örnek', matched:'Eşleşen gün',
          profiles:{ht:{title:'Hipertansiyon',eligible:'Sodyum kapsamı',fields:{salt:'Ek tuz'}}}}
        if (payload.action === 'review') return payload.scenario.matched ? {
          title:'Hipertansiyon sonucu',tables:[{caption:'Tuz',headers:['g'],rows:[[payload.scenario.salt]]}],
          notes:[],sources:[]
        } : {error:'Kapsam eksik'}
        if (payload.action === 'optimize') return {count:2,note:'Öneri',rows:[],
          changes:[{index:0,meal:'Öğle',label:'Elma',before:'150',grams:payload.scenario.allowed[0]}]}
        if (payload.action === 'search') return [{fdc:'171688',name:'Elma',original:'Apples, raw'}]
        if (payload.action === 'plan') {
          const grams = Number(payload.meals[0].lines[0].grams)
          if (!grams) return {error:'Pozitif gram gir'}
          const nutrients = [{code:'energy',name:'Enerji',unit:'kcal',value:String(grams*0.52),gaps:[]}]
          return {meals:[nutrients], nutrients, shares:['100']}
        }
        return {error:'Vaka yok'}
      }
    }})
  })
  await page.goto('/')
  await page.getByRole('button',{name:'Menü editörü'}).click()
  await page.getByRole('searchbox').fill('elma')
  await page.getByRole('button',{name:/Elma/}).click()
  await expect(page.locator('.totals')).toContainText('52 kcal')
  await page.getByLabel('Net gram').fill('150')
  await expect(page.locator('.totals')).toContainText('78 kcal')
  await page.getByRole('button',{name:'Geri al',exact:true}).click()
  await expect(page.locator('.totals')).toContainText('52 kcal')
  await page.getByRole('button',{name:'Yinele',exact:true}).click()
  await expect(page.locator('.totals')).toContainText('78 kcal')
  await page.locator('.handle').dragTo(page.locator('.plan section').nth(1), {steps:15})
  await expect(page.locator('.plan section').nth(1)).toContainText('Elma')
  await expect(page.locator('.totals')).toContainText('78 kcal')
  await page.screenshot({path:'test-results/editor.png',fullPage:true})
  await page.setViewportSize({width:900,height:680})
  await expect.poll(() => page.evaluate(() => document.body.scrollWidth)).toBe(900)
  const review = page.locator('.review')
  await review.locator('summary').click()
  await review.getByLabel('Klinik profil').selectOption('ht')
  await review.getByLabel('Ek tuz').fill('1,5')
  await review.getByLabel('Eşleşen gün').check()
  await review.getByRole('button').click()
  await expect(review.getByRole('cell',{name:'1,5'})).toBeVisible()
  await review.locator('summary').first().click()
  const dm = page.locator('.diabetes')
  await dm.locator('summary').click()
  await dm.getByLabel('Diyabet tipi').selectOption('T1')
  await dm.getByLabel('Örnek yaşı').fill('45')
  await dm.getByLabel(/KH hedefi/).fill('41')
  await dm.getByLabel('Tip doğrulandı').check()
  await dm.getByLabel('Diyabet planı').check()
  await dm.getByRole('button').click()
  await expect(dm.getByRole('cell',{name:'41'})).toBeVisible()
  await expect(dm.getByText('Günlük KH değişimi • 1,38')).toBeVisible()
  await dm.getByLabel(/İleri KH sayımı/).check()
  await dm.getByLabel('KH tahmini (g)').fill('47')
  await dm.getByRole('button').click()
  await expect(dm.getByRole('cell',{name:'47'})).toBeVisible()
  await dm.getByLabel('İnsülin ünitesi alıştırması').check()
  await dm.getByLabel('Uygulama yöntemi').selectOption('pump')
  await dm.getByLabel('İnsülin türü').selectOption('rapid')
  await dm.getByLabel('Günlük toplam (ünite/24 saat)').fill('40')
  await dm.getByLabel('Öğün İ/K').fill('10')
  await dm.getByLabel('Kurgusal örneği doğruladım').check()
  await dm.getByRole('button').click()
  await expect(dm.getByText('pump / rapid / 40 / 10')).toBeVisible()
  await dm.getByLabel('Öğün İ/K').fill('12')
  await expect(dm.getByLabel('Kurgusal örneği doğruladım')).not.toBeChecked()
  await expect(dm.getByText('pump / rapid / 40 / 10')).toHaveCount(0)
  await dm.getByLabel('Diyabet tipi').selectOption('T2')
  await expect(dm.getByLabel('İnsülin ünitesi alıştırması')).not.toBeChecked()
  await expect(dm.getByLabel('KH tahmini (g)')).toHaveValue('')
  await expect(dm.getByRole('table')).toHaveCount(0)
  await expect(dm.getByLabel('Diyabet planı')).not.toBeChecked()
  await dm.getByLabel('Günlük KH hedefi').fill('150')
  await dm.getByLabel('Tip doğrulandı').check()
  await dm.getByLabel('Diyabet planı').check()
  await dm.getByRole('button').click()
  await expect(dm.getByRole('cell',{name:'150'})).toBeVisible()
  await page.getByText(/Kronik böbrek/).click()
  await page.getByLabel('Evre ve diyaliz').selectOption('G4')
  await page.getByText('KBH karşılaştırması yap').click()
  await expect(page.getByRole('alert')).toContainText('Kapsam eksik')
  await page.getByLabel('Plan eşleşiyor').check()
  await page.getByText('KBH karşılaştırması yap').click()
  await expect(page.getByText('G4 değerlendirmesi')).toBeVisible()
  const opt=page.locator('.optimize')
  await opt.locator('summary').click()
  await opt.locator('[name=energy]').fill('52')
  await opt.locator('[name=allowed]').fill('100')
  await opt.locator('[name=confirmed]').check()
  await opt.getByText('Önizleme oluştur').click()
  await expect(opt).toContainText('150 → 100 g')
  await expect(page.getByLabel('Net gram')).toHaveValue('150')
  await opt.locator('[name=energy]').fill('53')
  await expect(opt.getByText('Önizlemeyi plana uygula')).toHaveCount(0)
  await opt.getByText('Önizleme oluştur').click()
  await opt.getByText('Vazgeç').click()
  await expect(page.getByLabel('Net gram')).toHaveValue('150')
  const sport=page.locator('.sports')
  await sport.locator('summary').click()
  await sport.locator('select').selectOption('high')
  await sport.locator('[name=kg]').fill('70')
  await sport.locator('button').click()
  await expect(sport).toContainText('Sporcu 70')
  await dm.getByLabel('KH tahmini (g)').fill('10')
  await page.getByLabel('Net gram').fill('0')
  await expect(sport).not.toContainText('Sporcu 70')
  await expect(sport.locator('[name=kg]')).toHaveValue('')
  await expect(review.locator('table')).toHaveCount(0)
  await expect(review.getByLabel('Ek tuz')).toHaveValue('')
  await expect(dm.getByLabel('KH tahmini (g)')).toHaveValue('')
  await expect(dm.getByRole('table')).toHaveCount(0)
  await expect(dm.getByLabel('Diyabet planı')).not.toBeChecked()
  await expect(page.getByText('G4 değerlendirmesi')).toHaveCount(0)
  await expect(page.getByLabel('Plan eşleşiyor')).not.toBeChecked()
  await expect(page.getByRole('alert')).toContainText('Pozitif gram')
  await expect(page.locator('.totals')).not.toContainText('78 kcal')
  await page.getByLabel('Satırı kaldır').click()
  await expect(page.locator('.totals')).toContainText('İlk besini')
})

test('laboratory report remains local and can be cleared', async ({page}) => {
  await page.addInitScript(() => Object.assign(window,{__TAURI_INTERNALS__:{
    invoke:async (_:string,{payload}:any)=>payload.action==='laboratory' ?
      {...payload.scenario,state:'Referans içinde',reference:'≤ 3'} : {bmi:'25',low:'50',high:'80'}
  }}))
  await page.goto('/')
  await page.getByText('Laboratuvar',{exact:true}).click()
  const labs=page.locator('.labs')
  for(const [k,v] of Object.entries({test:'A',unit:'mg/L',lab:'B',sample:'Serum',date:'2026-01-01',value:'2',high:'3'}))
    await labs.locator('[name='+k+']').fill(v)
  await labs.locator('[name=right]').selectOption('≤')
  await labs.locator('[name=matched]').check()
  await labs.getByText('Karşılaştır ve ekle').click()
  await expect(labs.locator('table')).toContainText('2 mg/L')
  await expect(labs.locator('[name=matched]')).not.toBeChecked()
  await labs.getByRole('button',{name:'Tabloyu temizle'}).click()
  await expect(labs.locator('table')).toHaveCount(0)
})

test('apply a portion preview only to the selected line', async ({page}) => {
  await page.addInitScript(()=>Object.assign(window,{__TAURI_INTERNALS__:{
    invoke:async (_:string,{payload}:any)=>{
      if(payload.action==='search') return [{fdc:'171688',name:'Elma'}]
      if(payload.action==='plan') return {meals:[[]],nutrients:[],shares:null}
      if(payload.action==='optimize') return {changes:[{index:1,meal:'A',label:'Elma',before:'100',grams:'120'}],rows:[],note:'Test',count:2}
      return {error:'Eksik'}
    }
  }}))
  await page.goto('/')
  await page.getByRole('button',{name:'Menü editörü'}).click()
  for(let i=0;i<2;i++) {
    await page.getByRole('searchbox').fill('Elma')
    await page.getByRole('button',{name:/Elma/}).click()
  }
  const opt=page.locator('.optimize')
  await opt.locator('summary').click()
  await opt.locator('[name=energy]').fill('114')
  await opt.locator('[name=allowed]').last().fill('120')
  await opt.locator('[name=confirmed]').check()
  await opt.getByText('Önizleme oluştur').click()
  await opt.getByText('Önizlemeyi plana uygula').click()
  await expect(page.getByLabel('Net gram').first()).toHaveValue('100')
  await expect(page.getByLabel('Net gram').last()).toHaveValue('120')
  await expect(opt.getByText('Önizlemeyi plana uygula')).toHaveCount(0)
})

test('manual and automatic drafts preserve an empty schedule without enabling plan save', async ({page})=>{
  await page.addInitScript(()=>{
    let draft:any
    Object.assign(window,{__TAURI_INTERNALS__:{invoke:async (_:string,{payload:p}:any)=>{
      if (p.action==='list') return [{id:'a',name:'Trial',workspace:true,revision:'r1',
        patient:{age:45,gender:'male',height_cm:175,weight_kg:95}}]
      if (p.action==='summary') return {bmi:'25',low:'50',high:'80',within:true}
      if (p.action==='lab_list') return []
      if (p.action==='case_draft_read') return {draft:null}
      if (p.action==='plan_list') return draft?[draft]:[]
      if (p.action==='plan_open' && p.id===draft?.id) return draft
      if (p.action==='plan_save' && p.kind==='draft' && p.confirmed && p.meals.length===3){
        draft={...p,id:'draft1',series:'series1',version:1,created:'2026-12-01T10:00Z'}
        return draft
      }
      return {error:'Unexpected request'}
    }}})
  })
  await page.goto('/')
  page.on('dialog',dialog=>dialog.accept())
  await page.locator('aside').getByText('Kayıtlar').click()
  await page.locator('.record').click()
  await page.locator('aside').getByText('Menü editörü').click()
  const names=page.getByLabel('Öğün adı',{exact:true})
  const times=page.getByLabel('Öğün saati')
  await names.first().fill('İlk ara')
  await times.first().fill('09:15')
  await page.getByLabel('Aşağı taşı').first().click()
  await expect(page.getByText('Ayrı plan kaydet')).toBeDisabled()
  await page.getByText('Taslağı sakla',{exact:true}).click()
  await expect(page.getByLabel('Planlar ve sürümler')).toHaveValue('draft1')
  await expect(names.nth(1)).toHaveValue('İlk ara')
  await expect(times.nth(1)).toHaveValue('09:15')
  await names.last().fill('Gece')
  await page.getByLabel('Otomatik taslak').check()
  await expect(page.getByText('Korumalı taslak kaydedildi.')).toBeVisible()
  await page.getByLabel('Otomatik taslak').uncheck()
  await names.last().fill('Geçici')
  await page.getByText('Seçileni aç').click()
  await expect(names.last()).toHaveValue('Gece')
  await expect(page.getByText(/İlk besini ekleyince/)).toBeVisible()
  await page.getByLabel('Sürüm notu').fill('Aktarılmasın')
  await page.getByText('Şablon olarak kullan').click()
  await expect(page.getByText(/Şablon uygulandı/)).toBeVisible()
  await expect(names.nth(1)).toHaveValue('İlk ara')
  await expect(times.nth(1)).toHaveValue('09:15')
  await expect(page.getByLabel('Sürüm notu')).toHaveValue('')
  await expect(page.getByText('Ayrı plan kaydet')).toBeDisabled()
})

test('v3 client plans, drafts, historical revisions and lab history stay scoped', async ({page}) => {
  await page.addInitScript(()=>{
    const plans:any[] = [{id:'p1',series:'day',kind:'plan',version:1,date:'2026-12-10',case:'c1',
      title:'Plan A',note:'',created:'2026-12-10T10:00Z',meals:[{name:'Öğle',at:'12:00',
      lines:[{name:'Arşiv besini',grams:'125',snapshot:{id:'p1',meal:0,line:0}}]}]}]
    const labs:any[] = []
    Object.assign(window,{__TAURI_INTERNALS__:{invoke:async (_:string,{payload:p}:any)=>{
      if (p.action==='list') return ['A','B'].map(id=>({id,name:'Vaka '+id,workspace:true,revision:'c1',
        patient:{age:'45',gender:'male',height_cm:'175',weight_kg:'95'}}))
      if (p.action==='summary') return {bmi:'25',low:'50',high:'80',within:true}
      if (p.action==='plan_list') return p.client==='A'?plans:[]
      if (p.action==='case_draft_read') return {draft:null}
      if (p.action==='lab_list') return p.client==='A'?labs:[]
      if (p.client!=='A' || p.case!=='c1') return {error:'Yanlış danışan'}
      if (p.action==='plan_changes' && p.id==='p2') return [
        {meal:'Öğle',at:'12:00',occurrence:1,food:'Arşiv besini',before:'125',after:'175'},
        {meal:'Öğle',at:'12:00',occurrence:1,food:'Örnek B',before:null,after:'35'},
        {meal:'Akşam',at:'18:00',occurrence:1,food:'Örnek C',before:'20',after:null}]
      if (p.action==='plan_open') return plans.find(r=>r.id===p.id)
      if (p.action==='plan') {
        const kcal=Number(p.meals[0].lines[0].grams)*2
        return {meals:[[]],shares:null,nutrients:[{code:'energy',name:'Enerji',unit:'kcal',value:String(kcal),gaps:[]},
          {code:'protein',name:'Protein',unit:'g',value:'45',gaps:[]},
          {code:'carb_total',name:'Toplam KH',unit:'g',value:'20',gaps:[1]},
          {code:'fat',name:'Yağ',unit:'g',value:'0',gaps:[]}],
          targets:p.targetSource==='p1'?[{code:'energy',unit:'kcal',low:'500',high:'500',
            status:'altında',difference:String(kcal-500),percent:String(kcal/5)},
            {code:'protein',unit:'g',low:'30',high:'60',status:'aralıkta',difference:'0',percent:null},
            {code:'carb_total',unit:'g',low:'60',high:'60',status:'eksik veri',difference:null,percent:null},
            {code:'fat',unit:'g',low:'0',high:'0',status:'eşit',difference:'0',percent:null}]:[]}
      }
      if (!p.confirmed) return {error:'Onay yok'}
      if (p.action==='lab_save') {
        const row={...p.scenario,id:'r1',reference:'≤ 5',state:'Referans içinde'}
        labs.push(row)
        return row
      }
      if (p.action==='plan_save' && (p.kind==='draft' || p.base==='p1')) {
        const draft=p.kind==='draft'
        const row={...plans[plans.length-1],version:draft?1:2,kind:p.kind,series:draft?'draft':'day',
          meals:p.meals,id:draft?'d1':'p2'}
        plans.unshift(row)
        return row
      }
      if (p.action==='plan_restore' && p.base==='p2' && p.id==='p1') {
        const row={...plans[plans.length-1],version:3,id:'p3'}
        plans.unshift(row)
        return row
      }
      return {error:'Beklenmeyen istek'}
    }}})
  })
  await page.goto('/')
  page.on('dialog', dialog=>dialog.accept())
  const nav=(name:string)=>page.locator('aside').getByText(name).click()
  await nav('Kayıtlar')
  await page.getByRole('button',{name:/^Vaka A/}).click()
  await nav('Menü editörü')
  const picker=page.getByLabel('Planlar ve sürümler')
  await picker.selectOption('p1')
  await page.getByText('Seçileni aç').click()
  const grams=page.getByLabel('Net gram')
  await expect(grams).toHaveValue('125')
  await expect(page.getByText('Fark -250 kcal · %50')).toBeVisible()
  const marker = page.locator('[data-goal=energy] .goal-value')
  await expect(marker).toHaveAttribute('style',/left: 50%/)
  await expect(page.locator('[data-goal=protein] .goal-band')).toHaveAttribute('style',/width: 50%/)
  await expect(page.locator('[data-goal=protein]')).toContainText('30–60 g · aralıkta')
  await expect(page.locator('[data-goal=carb_total]')).toContainText('≥20 g')
  await expect(page.locator('[data-goal=carb_total] .goal-scale')).toHaveCount(0)
  await expect(page.locator('[data-goal=fat]')).toContainText('0 g · eşit')
  await expect(page.locator('[data-goal=fat]')).not.toContainText('%')
  await page.getByText('Şablon olarak kullan').click()
  await expect(page.getByText(/Şablon uygulandı/)).toBeVisible()
  await expect(page.getByLabel('Plan tarihi')).toHaveValue(await page.evaluate(()=>new Date().toLocaleDateString('sv-SE')))
  await expect(page.getByLabel('Plan başlığı')).toHaveValue('Günlük plan')
  await expect(page.getByText('Yeni sürüm kaydet')).toBeDisabled()
  await expect(page.getByText('Ayrı plan kaydet')).toBeEnabled()
  await expect(page.locator('.totals')).toContainText('250 kcal')
  await expect(page.getByText('Kayıtlı hedeflerle karşılaştırma')).toHaveCount(0)
  await picker.selectOption('p1')
  await page.getByText('Seçileni aç').click()
  await grams.fill('175')
  await expect(page.getByText('Fark -150 kcal · %70')).toBeVisible()
  await expect(marker).toHaveAttribute('style',/left: 70%/)
  await page.getByLabel('Otomatik taslak').check()
  await expect(page.getByText('Korumalı taslak kaydedildi.')).toBeVisible()
  await page.getByText('Yeni sürüm kaydet').click()
  await expect(picker).toHaveValue('p2')
  await grams.fill('190')
  await page.getByText('Önceki sürümle karşılaştır').click()
  const difference=page.getByText('Gramaj değişti · 125 g → 175 g')
  await expect(difference).toBeVisible()
  await expect(page.getByText('1 satır eklendi · 1 satır çıkarıldı · 1 satırda gramaj değişti')).toBeVisible()
  const filter=page.getByLabel('Arşiv görünümü')
  const query=page.getByLabel('Arşivde ara')
  await filter.selectOption('latest')
  await expect(difference).toHaveCount(0)
  await expect(picker.locator('option')).toHaveCount(2)
  await expect(picker.locator('[value=p2]')).toHaveCount(1)
  await query.fill('plan a 2026-12 v1')
  await expect(page.getByText('Eşleşen arşiv kaydı yok.')).toBeVisible()
  await expect(page.getByText('Seçileni aç')).toBeDisabled()
  await filter.selectOption('plan')
  await expect(picker.locator('option')).toHaveCount(2)
  await expect(picker.locator('[value=p1]')).toHaveCount(1)
  await page.getByText('Filtreleri temizle').click()
  await expect(grams).toHaveValue('190')
  await picker.selectOption('p1')
  await expect(difference).toHaveCount(0)
  await page.getByText('Eski sürümü geri yükle').click()
  await expect(grams).toHaveValue('125')
  await expect(picker).toHaveValue('p3')
  await picker.selectOption('p2')
  await page.getByText('Önceki sürümle karşılaştır').click()
  await expect(difference).toBeVisible()
  await expect(grams).toHaveValue('125')
  await query.fill('Plan A')
  await nav('Laboratuvar')
  const labs=page.locator('.labs')
  await labs.getByLabel('Ölçümü bu danışana kaydet').check()
  for (const [k,v] of Object.entries({test:'Test A',unit:'mg/L',lab:'X',sample:'Serum',date:'2026-01-01',value:'3',high:'5'}))
    await labs.locator('[name='+k+']').fill(v)
  await labs.locator('[name=right]').selectOption('≤')
  await labs.locator('[name=matched]').check()
  await labs.getByText('Karşılaştır ve kaydet').click()
  await expect(labs.locator('strong').filter({hasText:/Test A · 3 mg/})).toBeVisible()
  await nav('Kayıtlar')
  await page.getByRole('button',{name:/^Vaka B/}).click()
  await nav('Laboratuvar')
  await expect(labs.getByText(/Test A · 3 mg/)).toHaveCount(0)
  await nav('Menü editörü')
  await expect(difference).toHaveCount(0)
  await expect(page.getByText('Önceki sürümle karşılaştır')).toHaveCount(0)
  await expect(grams).toHaveCount(0)
  await expect(picker.locator('option')).toHaveCount(1)
  await expect(query).toHaveValue('')
})
