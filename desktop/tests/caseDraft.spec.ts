import { test, expect } from '@playwright/test'

test('visit and laboratory recover separately and laboratory approvals start unchecked',async ({page})=>{
  await page.addInitScript(()=>{
    const drafts:Record<string,any>={}
    const patient={age:45,gender:'male',height_cm:175,weight_kg:90}
    Object.assign(window,{__TAURI_INTERNALS__:{invoke:async (_:string,{payload:p}:any)=>{
      if (p.action==='list') return [{name:'Trial',id:'A',revision:'r1',workspace:true,patient}]
      if (p.action==='summary') return {bmi:'25',low:'50',high:'80',within:true}
      if (p.action==='plan_list'||p.action==='lab_list') return []
      if (p.action==='followup_list') return {today:'2026-01-03',rows:[
        {day:'2026-01-01',values:{weight_kg:'90'},fluid:'clear'}]}
      if (p.client!=='A'||p.case!=='r1') return {error:'Wrong owner'}
      if (p.action==='case_draft_read') return {draft:drafts[p.kind]??null}
      if (!p.confirmed || p.expected!==drafts[p.kind]?.token) return {error:'Wrong token'}
      if (p.action==='case_draft_delete'){delete drafts[p.kind];return {deleted:true}}
      if (p.action==='case_draft_save'){
        const values=p.fields.values
        if ('same' in values || 'matched' in values) return {error:'Unexpected approval'}
        const reordered=Object.fromEntries(Object.entries(values).reverse())
        drafts[p.kind]={values:reordered,token:p.kind,saved:'2026-12-29T10:00:00+03:00'}
        return {draft:drafts[p.kind]}
      }
      return {error:'Unexpected request'}
    }}})
  })
  await page.goto('/')
  const nav=(name:string)=>page.locator('aside').getByText(name,{exact:true}).click()
  await nav('Kayıtlar')
  await page.locator('.record').click()
  await nav('Danışan takibi')
  await page.getByText('Yeni görüşme',{exact:true}).click()
  const weight=page.getByLabel('Görüşme ağırlığı (kg)')
  await weight.fill('88,5')
  await page.getByLabel('Görüşme taslağını bu oturumda otomatik koru').check()
  await expect(page.getByText(/Korumalı görüşme taslağı ·/)).toBeVisible()
  await nav('Laboratuvar')
  const field=page.locator('.labs input[name=test]')
  await field.fill('Trial test')
  await page.getByLabel('Ölçümü bu danışana kaydet').check()
  const matched=page.locator('input[name=matched]')
  await matched.check()
  await page.getByLabel('Laboratuvar taslağını bu oturumda otomatik koru').check()
  await expect(page.getByText(/Korumalı laboratuvar taslağı ·/)).toBeVisible()
  await nav('Kayıtlar')
  page.once('dialog',d=>d.accept())
  await page.locator('.record').click()
  await nav('Laboratuvar')
  await page.getByText('Laboratuvar taslağını geri getir').click()
  await expect(field).toHaveValue('Trial test')
  await expect(matched).not.toBeChecked()
  await expect(page.getByLabel('Ölçümü bu danışana kaydet')).not.toBeChecked()
  page.once('dialog',d=>d.accept())
  await page.getByRole('button',{name:'Korumalı taslağı sil'}).click()
  await expect(page.getByText('Laboratuvar taslağını geri getir')).toHaveCount(0)
  await nav('Danışan takibi')
  await page.getByText('Görüşme taslağını geri getir').click()
  await expect(weight).toHaveValue('88.5')
})

test('case recovery is opt-in, scoped to the open record and explicitly removable', async ({page})=>{
  await page.addInitScript(()=>{
    let draft:any = null
    const patient = {age:45,gender:'male',height_cm:175,weight_kg:90}
    Object.assign(window,{__TAURI_INTERNALS__:{invoke:async (_:string,{payload:p}:any)=>{
      if (p.action==='list') return ['A','B'].map(id=>({id,name:'Vaka '+id,patient,
        revision:'rev'+id,workspace:true,hasDraft:id==='A' && !!draft}))
      if (p.action==='summary') return {bmi:'25',low:'50',high:'80',within:true}
      if (p.action==='plan_list' || p.action==='lab_list') return []
      if (p.action==='case_draft_read') return {draft:p.kind==='case' && p.client==='A'?draft:null}
      if (!p.confirmed || p.client!=='A' || p.case!=='revA' || p.expected!==draft?.token)
        return {error:'Yanlış istek'}
      if (p.action==='case_draft_save'){
        draft={...p.fields,token:'token',saved:'2026-12-29T10:00:00+03:00'}
        return {draft}
      }
      if (p.action==='case_draft_delete'){draft=null; return {deleted:true}}
      return {error:'Beklenmeyen istek'}
    }}})
  })
  await page.goto('/')
  const list=page.locator('aside').getByText('Kayıtlar')
  const a=page.locator('.record').filter({hasText:'Vaka A'})
  const auto=page.getByLabel('Vaka taslağını bu oturumda otomatik koru')
  const recover=page.getByText('Vaka taslağını geri getir')
  const age=page.getByLabel('Yaş',{exact:true})
  await list.click()
  await a.click()
  await expect(auto).not.toBeChecked()
  await age.fill('')
  await auto.check()
  await expect(page.getByText(/Korumalı vaka taslağı ·/)).toBeVisible()
  await list.click()
  await expect(a).toContainText('Vaka taslağı var')
  page.once('dialog',d=>d.accept())
  await page.locator('.record').filter({hasText:'Vaka B'}).click()
  await expect(auto).toBeVisible()
  await expect(recover).toHaveCount(0)
  await list.click()
  await a.click()
  await expect(age).toHaveValue('45')
  await recover.click()
  await expect(age).toHaveValue('')
  await expect(auto).not.toBeChecked()
  page.once('dialog',d=>d.accept())
  await page.getByText('Korumalı taslağı sil').click()
  await expect(recover).toHaveCount(0)
  await expect(age).toHaveValue('')
})
