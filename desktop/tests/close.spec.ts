import { test, expect, type Page } from '@playwright/test'

async function setup(page:Page) {
  await page.addInitScript(()=>{
    const state = {destroyed:0, subscriptions:0, close:()=>{}, finish:()=>{}}
    Object.assign(window, {isTauri:true, closeTest:state, __TAURI_INTERNALS__:{
      metadata:{currentWindow:{label:'main'}},
      transformCallback:(fn:Function)=>fn,
      invoke:async (command:string, args:any)=>{
        if (command==='plugin:event|listen' && args.event==='tauri://close-requested'
            && args.target.label==='main') {
          state.subscriptions++
          state.close=()=>args.handler({event:args.event,id:1})
          return 1
        }
        if (command==='plugin:window|destroy' && args.label==='main') {
          state.destroyed++
          return
        }
        if (command==='calculate') {
          if (args.payload.action==='summary') return {bmi:'24',low:'50',high:'80',within:true}
          if (args.payload.action==='save') return new Promise(resolve=>{
            state.finish=()=>resolve({id:'a',day:'2026-12-28'})
          })
          return {error:'Test'}
        }
        throw Error(command)
      }
    }})
  })
  await page.goto('/')
  await expect(page.getByLabel('Vaka etiketi')).toBeVisible()
}

async function close(page:Page) {
  await page.evaluate(()=>(window as any).closeTest.close())
  return page.evaluate(()=>{
    const {destroyed, subscriptions}=(window as any).closeTest
    return {destroyed, subscriptions}
  })
}

test('native cancellation preserves edits and explicit discard exits exactly once', async ({page})=>{
  await setup(page)
  const name=page.getByLabel('Vaka etiketi')
  await name.fill('Taslak A')
  const prompts:string[]=[]
  page.on('dialog',async d=>{
    prompts.push(d.message())
    if (prompts.length===1) await d.dismiss()
    else await d.accept()
  })
  expect(await close(page)).toEqual({destroyed:0,subscriptions:1})
  await expect(name).toHaveValue('Taslak A')
  await name.fill('Taslak B')
  expect(await close(page)).toEqual({destroyed:1,subscriptions:1})
  expect(await close(page)).toEqual({destroyed:1,subscriptions:1})
  expect(prompts).toHaveLength(2)
  expect(prompts[0]).toContain('Kaydetmeden')
})

test('a write blocks exit, then a clean saved form closes without another prompt', async ({page})=>{
  await setup(page)
  await page.getByLabel('Vaka etiketi').fill('Kurgusal')
  const prompts:string[]=[]
  page.on('dialog',async d=>{prompts.push(d.message());await d.accept()})
  await page.getByText('Kopya kaydet').click()
  expect(await close(page)).toEqual({destroyed:0,subscriptions:1})
  expect(prompts[1]).toContain('Kayıt sürüyor')
  await page.evaluate(()=>(window as any).closeTest.finish())
  await expect(page.getByText('Kaydedildi')).toBeVisible()
  expect(await close(page)).toEqual({destroyed:1,subscriptions:1})
  expect(prompts).toHaveLength(2)
})

test('resetting a lab form does not discard an independent menu edit', async ({page})=>{
  await setup(page)
  const nav=(name:string)=>page.locator('aside').getByText(name).click()
  page.on('dialog',d=>d.dismiss())
  await nav('Laboratuvar')
  await page.locator('.labs input[name=test]').fill('Test XYZ')
  expect((await close(page)).destroyed).toBe(0)
  await nav('Menü editörü')
  await page.getByLabel('Öğün adı').first().fill('Öğün XYZ')
  await nav('Laboratuvar')
  await page.getByText('Formu sıfırla').click()
  expect((await close(page)).destroyed).toBe(0)
  await nav('Menü editörü')
  await expect(page.getByLabel('Öğün adı').first()).toHaveValue('Öğün XYZ')
})
