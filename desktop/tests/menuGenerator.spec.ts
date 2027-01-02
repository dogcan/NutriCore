import {test, expect, type Page} from '@playwright/test'

test.beforeEach(async ({page})=>{
  await page.addInitScript(()=>{
    const state:any = {calls:[],pause:'',release:null,stale:false}
    const full={total:2,excluded:0,missing:0,outside:0,unmatched:0,usable:2,distinct:2}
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
        if (p.action==='plan_list') return state.week?.days ?? []
        if (p.action==='plan_week') return state.week
        if (p.action==='plan_open') return state.week.days.find((d:any)=>d.id===p.id)
        if (p.action==='lab_list') return []
        if (p.action==='case_draft_read') return {draft:null}
        if (p.action==='plan_save') return {id:'new',meals:p.meals,kind:p.kind}
        if (p.action==='search') return [{fdc:'3',name:'Kilitli besin'}]
        if (p.action==='plan') {
          const value=p.meals.flatMap((m:any)=>m.lines).reduce((n:number,r:any)=>n+Number(r.grams),0)
          return {meals:p.meals.map(()=>[]),shares:null,
            nutrients:[{code:'energy',unit:'kcal',name:'Enerji',value:String(value),gaps:[]}]}
        }
        if (p.action==='menu_options') return groups
        if (p.action==='menu_week_purchase' || p.action==='plan_week_purchase') {
          if (p.action==='menu_week_purchase' && p.token!=='first') return {error:'Hafta değişti.'}
          if (p.action==='plan_week_purchase' && (p.id!=='d0'||p.client!=='A')) return {error:'Kayıt değişti.'}
          if (p.basis.net==='0') return {error:'Gramlar pozitif olmalı.'}
          const price=p.basis.price
          const unitCents=price?.amount==='0'?'0':price?.amount==='0,01'?'1':'1205'
          return {...p.basis,grams:'56',rawGrams:'70',rawDisplay:'70.00',packages:p.basis.package?'2':null,
            price:price && {...price,unitCents,totalCents:String(2n*BigInt(unitCents))}}
        }
        if (p.action.startsWith('menu_week')) {
          if (state.stale && p.token) return {error:'Haftalık önizleme veya katalog değişti.'}
          const blocked=state.blockRotate && p.action==='menu_week_rotate' && p.explainWeek
          const weekConflict=blocked ? {
            kind:'empty',message:'Başka içerik yok.',days:[{date:'2027-01-02',fixed:false,distinct:0}],
            mains:[],omitted:0,distinct:0,ceiling:0
          } : state.conflict && p.explainWeek ? {
            kind:'content',message:'İki gün için tek içerik var.',distinct:1,ceiling:1,omitted:0,
            days:[{date:'2027-01-02',distinct:1,fixed:!!p.token},{date:'2027-01-07',distinct:1,fixed:false}],
            mains:[{name:'Örnek çorba',recipe:2,revision:3,distinct:1,ceiling:1,dates:['2027-01-02','2027-01-07']}]
          } : undefined
          if (weekConflict && !p.token) return {weekConflict}
          const declarations=p.scenario.weekSodium
          const carbDays=p.scenario.weekType2Carbs
          if (p.scenario.combinedApproved && carbDays['2027-01-07'].limits[0].high==='9') return {
            token:'none',checked:8,distinct:0,incomplete:1,violations:7,candidates:[],separate:true,
            failures:{'ht:food-na':5,'carb_total:high:1':4,'eksik:gün:na':1},failedDate:'2027-01-07',
            missingSources:[{meal:1,line:1,fdc:'169118',name:'Armut',recipe:null,revision:null,count:1,
              nutrients:[{code:'na',unit:'mg',ingredients:[]}]}],
            breakdown:{passed:0,sodiumOnly:3,carbsOnly:2,both:2,other:0},
            elimination:{mealRejected:4,dailyRejected:3,remaining:0,meals:[
              {meal:1,eligible:3,missing:1,remaining:0,groups:[{count:4,
                lines:[{name:'Armut',fdc:'169118',grams:'60',fixed:false}],
                bounds:[{key:'carb_total:high:1',code:'carb_total',unit:'g',sign:'<=',limit:'9',value:'9.00001'}]}]}],
              dailyGroups:[{count:3,bounds:[{key:'ht:food-na',code:'na',unit:'mg',sign:'<=',limit:'800',low:'820',high:'900'}]}]},
            profileConflict:[
              {key:'carb_total:high:1',card:'KH-04',meal:1,code:'carb_total',unit:'g',sign:'<=',limit:'9',value:'9.00001',gap:'0.00001',count:2},
              {key:'ht:food-na',card:'NA-03',meal:null,code:'na',unit:'mg',sign:'<=',limit:'1200',value:'1220',gap:'20',count:3}],
            multipleFailures:2,singleFailures:[
              {key:'carb_total:high:1',meal:1,code:'carb_total',unit:'g',sign:'<=',limit:'9',closest:'9.00001',count:2},
              {key:'ht:food-na',meal:null,code:'na',unit:'mg',sign:'<=',limit:'800',closest:'820',count:3}],
            sodium:{...declarations['2027-01-07'],outsideMg:'400',foodLimitMg:'800'},
            carbSource:carbDays['2027-01-07'].source}
          if (carbDays?.['2027-01-07'].limits[0].high==='9') return {
            token:'none',checked:8,distinct:0,incomplete:0,violations:8,candidates:[],
            failures:{'carb_total:high:1':8},failedDate:'2027-01-07',carbSource:carbDays['2027-01-07'].source}
          const last=declarations?.['2027-01-07']
          if (last?.upperMg==='400') return {token:'none',checked:8,distinct:0,incomplete:0,violations:8,
            failures:{'ht:food-na':8},failedDate:last.date,candidates:[],
            sodium:{...last,outsideMg:'400',foodLimitMg:'0'}}
          function sodiumDay(i:number,n:number) {
            if (!declarations) return {}
            const fields=declarations['2027-01-0'+(i+1)]
            const outside=fields.saltG==='1'?400:0
            const food=600+n
            return {sodiumLimit:{...fields,outsideMg:String(outside),foodLimitMg:String(Number(fields.upperMg)-outside)},
              sodium:{foodMg:String(food),totalMg:String(food+outside),exactFood:String(food),exactTotal:String(food+outside)}}
          }
          const special=p.scenario.dayTargets?.['2027-01-07']?.energy
          const weekOptions=[{...full,total:4,usable:4,distinct:4},full,{...full,total:1,usable:1,distinct:1}]
          if (special?.low==='9999') return {token:'none',checked:8,distinct:0,violations:8,incomplete:0,
            mealOptions:weekOptions.map(row=>({...row,unmatched:row.total,usable:0,distinct:0})),
            elimination:{mealRejected:0,dailyRejected:8,meals:[],remaining:0,dailyGroups:[{count:8,
              bounds:[{key:'energy:low',code:'energy',unit:'kcal',sign:'>=',limit:'9999',low:'1500',high:'1800'}]}]},
            failures:{'energy:low':8},failedDate:'2027-01-07',candidates:[]}
          const extra=p.extraBases?.[0]
          const extraCents=extra?.price ? extra.price.amount==='0'?'0':'1205' : null
          const extraKey=extra?'priced8':'option8'
          const swap=state.swap && p.action==='menu_week_pick' && p.swapDate==='2027-01-03' && p.option==='swap2'
          if (p.action==='menu_week_pick' && (p.index!==6 || (!swap && !['option7',extraKey].includes(p.option)) || p.token!=='first'))
            return {error:'Seçenek değişti.'}
          const renewed=(p.action==='menu_week_renew' && !state.noChange) || p.token==='renewed' || p.action==='menu_week_pick'
          const selection=[0,1,2,3,4,5,renewed?p.option===extraKey?8:7:6]
          if (swap) {selection[2]=6;selection[6]=2}
          const rotate=p.action==='menu_week_rotate' && !blocked
          if (rotate) {
            const free=selection.filter(i=>!p.heldDates.includes('2027-01-0'+(i+1)))
            free.forEach((d,k)=>{selection[d]=free[(k+1)%free.length]})
          }
          const candidates=selection.map((n,i)=>{
            const fields=carbDays?.['2027-01-0'+(i+1)]
            const goal=i===6 && special ? special : p.scenario.targets.energy
            const low=goal.low.replace(',','.'), high=goal.high.replace(',','.') || low
            const value=n===7 ? 1701.25 : 1700
            const difference=value-Math.min(Number(high),Math.max(Number(low),value))
            const parts=(n===7 ? [20,10,10] : [10,20,10]).map(exactGrams=>({
              exactGrams:String(exactGrams),percent:String(exactGrams*2.5),exactPercent:String(exactGrams*2.5)}))
            return {
            date:'2027-01-0'+(i+1),matched:[],...sodiumDay(i,n),
            ...(fields && declarations && {review:{
              priorities:[{code:'carb_total',unit:'g',required:true,distance:'0',firstDistance:'0'}],
              checks:[{key:'ht:food-na',card:'NA-03',meal:null,code:'na',unit:'mg',sign:'<=',
                limit:'1200',value:String(1000+n),gap:String(200-n)}],
              ...(n && {againstDailyFirst:{kind:'tie'}})}}),
            ...(fields && {carbSource:fields.source,carbs:{exactGrams:'40',meals:parts},
              carbBounds:fields.limits.map((limit:any,j:number)=>({low:'',high:limit.high || p.scenario.mealLimits[j].carb_total.high}))}),
            meals:p.meals.map((m:any,j:number)=>({...m,locked:false,lines:[{name:'Ürün '+n,fdc:String(n),grams:String(50+n)}],
              amounts:fields && {carb_total:parts[j].exactGrams}})),
            totals:[{code:'energy',unit:'kcal',value:String(value),low,high,
              status:difference<0?'altında':difference>0?'üstünde':low===high?'eşit':'aralıkta',difference:String(difference)},
              ...(fields ? [{code:'carb_total',unit:'g',low:'35',high:'45',value:'40',status:'aralıkta',difference:'0'}] : [])]
          }})
          if (p.action==='menu_week_options') {
            if (extra?.net==='0') return {error:'Gramlar pozitif olmalı.',code:'MENU_MEASUREMENT'}
            const current=candidates[p.index]
            const basis=p.bases?.[0]
            const cents=basis?.price ? (basis.price.amount==='0'?'0':'1205') : null
            const sources=state.pricing?['A','B']:['Örnek']
            function cost(packs:number,add=false) {
              const missing=sources.filter(source=>!p.bases.some((b:any)=>b.source===source && b.price))
                .map(source=>({name:'Armut',fdc:'7',source}))
              if(add && extraCents===null) missing.push({name:'Yeni malzeme',fdc:'8',source:'Örnek',
                ...(extra?.package && {packages:'2'})})
              const knownCents=String(packs*Number(cents)+(add?2*Number(extraCents):0))
              return {count:sources.length+Number(add),knownCents,missing,totalCents:missing.length?null:knownCents}
            }
            const changes=[{name:'Armut',fdc:'7',source:'Örnek',increase:true,grams:'1',display:'1.00',
              before:{grams:'56',display:'56.00',...(basis && {rawGrams:'70',rawDisplay:'70.00',packages:'2'})},
              after:{grams:'57',display:'57.00',...(basis && {rawGrams:'285/4',rawDisplay:'71.25',packages:'3'})},
              ...(cents!==null && {unitCents:cents,deltaCents:cents})}]
            const alternatives=state.noChange ? [] : [8,7].map((n,i)=>({
              cost:cost(i?3:2,!i),
              impact:i ? {changes,missing:cents===null?1:0,deltaCents:cents} :
                {changes:[{name:'Yeni malzeme',fdc:'8',source:'Örnek',increase:true,grams:'1/3',display:'≈0.33',
                  before:null,after:{grams:'1/3',display:'≈0.33',...(extra?.package && {packages:'2'})},
                  ...(extraCents!==null && {unitCents:extraCents,deltaCents:String(2*Number(extraCents))})}],
                  missing:extraCents===null?1:0,deltaCents:extraCents===null?null:String(2*Number(extraCents))},
              key:i?'option7':extraKey,rank:i+8,candidate:{...current,
                meals:current.meals.map((m:any)=>({...m,lines:[{name:'Ürün '+n,fdc:String(n),grams:String(50+n)}]})),
                totals:[{...current.totals[0],value:i?'1701.25':'1690',difference:i?'-48.75':'-60'}]}
            }))
            if (state.swap && p.explainWeek) {
              const swaps=[0,2].filter(i=>!p.heldDates.includes(candidates[i].date)).map(i=>({
                key:'swap'+i,rank:i+1,candidate:{...current,meals:candidates[i].meals},
                partner:{rank:7,candidate:{...candidates[i],meals:current.meals}},
                impact:{changes:[],missing:0,deltaCents:'0'},cost:cost(2)
              }))
              return {date:current.date,currentRank:7,currentCost:cost(2),alternatives:[],swaps,swapCount:swaps.length,
                meal:'Akşam',counts:{used:6,adjacent:0,limit:0,available:0},
                blocked:candidates.slice(0,6).map((day,i)=>({rank:i+1,count:1,
                  line:i===5 ? {recipe:3,revision:4,name:'Çorba',grams:'125'} : day.meals[2].lines[0],
                  changes:[{meal:'Öğle',row:1,line:day.meals[1].lines[0]}],
                  exchange:i===5?'held':swaps.some(s=>s.partner.candidate.date===day.date)?'available':'repeat',
                  used:day.date,adjacent:i===5?[day.date]:[],limit:[day.date]}))}
            }
            return {date:current.date,currentRank:7,currentCost:cost(2),
              counts:{used:6,adjacent:1,limit:2,available:alternatives.length},alternatives}
          }
          if (p.action==='menu_week_save') {
            if (!p.confirmed || p.client!=='A' || p.token!=='first') return {error:'Onay hatası'}
            state.week={days:candidates.map((c,i)=>({...c,id:'d'+i,series:'s'+i,version:1,week:'d0',
              kind:'plan',title:p.title,note:'Haftalık menü',case:p.case,created:'2026-12-30T12:00:00Z',
              targets:Object.fromEntries(Object.entries({...p.scenario.targets,...p.scenario.dayTargets?.[c.date]})
                .map(([code,g]:[string,any])=>[code,{low:g.low,high:g.high || g.low}])),
              totals:{energy:'1700',protein:'87',fat:'53',carb_total:'210'}})),
              shopping:[{name:'Armut',fdc:'7',source:'Örnek',display:'56.00',grams:'56',parts:[]}]}
            return {id:'d0',created:true}
          }
          if (p.action==='menu_week_apply') {
            if (!p.confirmed || p.selection[6]!==7 || p.token!=='renewed') return {error:'Onay hatası'}
            return candidates[p.index]
          }
          return {token:rotate?'rotated':renewed?'renewed':'first',selection,candidates,checked:8,distinct:8,
            weekConflict,
            mealOptions:special ? weekOptions : undefined,
            notice:state.noChange || blocked?'Hafta korundu.':rotate?(7-p.heldDates.length)+' gün yenilendi.':undefined,
            ...(p.scenario.combinedApproved ? {
              breakdown:{passed:8,sodiumOnly:0,carbsOnly:0,both:0,other:0},
              dailyStats:{'2027-01-07':{checked:8,distinct:2,incomplete:1,violations:4,
                failures:{'ht:food-na':3,'carb_total:high:1':2,'energy:low':1,'eksik:gün:na':1},
                breakdown:{passed:3,sodiumOnly:1,carbsOnly:1,both:1,other:1}}}
            } : {dailyStats:special ? {'2027-01-07':{checked:8,distinct:6,incomplete:0,violations:2,
              mealOptions:[{...weekOptions[0],unmatched:1,usable:3,distinct:3},...weekOptions.slice(1)],
              failures:{'energy:low':2}}} : undefined}),
            incomplete:0,violations:0,failures:{},shopping:state.pricing ? [
              {name:'Armut',fdc:'7',source:'A',display:'56.00',grams:'56',parts:[]},
              {name:'Armut',fdc:'7',source:'B',display:'56.00',grams:'56',parts:[]}
            ] : state.fractions ? [
              {name:'Un',fdc:'10',source:'A',display:'≈0.33',grams:renewed?'331/1000':'1/3',parts:[]},
              {name:'Un',fdc:'10',source:renewed?'B':'C',display:'1.00',grams:'1',parts:[]}
            ] : [{name:'Armut',fdc:'7',source:'Örnek',
              display:renewed?'57.00':'56.00',grams:renewed?'57':'56',
              parts:[{date:'2027-01-07',meal:'Öğle',line:1,recipe:1,revision:2,grams:renewed?'57':'56'}]}]}
        }
        if (p.action==='menu_search') {
          if (p.term==='dilim') return [{fdc:'1',name:'Ders ekmeği',
            measures:[{label:'1 dilim',grams:'25',provider:'Örnek',release:'1'}]}]
          if (p.term==='çorba') return [{recipe:5,revision:2,name:'Ders çorbası',final:'600',servings:3,
            ingredients:[{fdc:'99',name:'Ders malzemesi',grams:'75'}]}]
          return [{fdc:'99',name:'Ders malzemesi'}]
        }
        if (p.action==='menu_preview' || p.action==='menu_apply') {
          if (state.blocked) return {token:'none',checked:0,distinct:0,violations:0,incomplete:0,
            removed:2,reasons:['Kahvaltı · FDC 1'],failures:{},candidates:[],
            mealOptions:[{total:2,excluded:2},{total:2,excluded:0},{total:2,excluded:0}]}
          const sodium=p.scenario.sodium
          const carbs=p.scenario.type2Carbs
          const portions=[['0','10','30'],['0','20','20']]
          if (p.scenario.mealLimits?.[0]?.energy?.low==='55') return {
            token:'none',checked:12,distinct:0,incomplete:0,violations:12,candidates:[],removed:0,reasons:[],
            failures:{'energy:low:1':4,'protein:low:1':4,'energy:high':8,'fat:low':6},
            elimination:{mealRejected:4,dailyRejected:8,remaining:0,
              meals:[{meal:1,eligible:2,missing:0,remaining:0,groups:[{count:1,
                lines:[{name:'Armut',fdc:'169118',grams:'20',fixed:true},
                  {name:'Ders çorbası',recipe:5,revision:2,grams:'75.5',fixed:false}],
                bounds:[{key:'energy:low:1',code:'energy',unit:'kcal',sign:'>=',limit:'55',value:'52.45'},
                  {key:'protein:low:1',code:'protein',unit:'g',sign:'>=',limit:'3',value:'2.1'}]}]}],
              dailyGroups:[{count:6,bounds:[
                {key:'energy:high',code:'energy',unit:'kcal',sign:'<=',limit:'1750',low:'1800',high:'2050'},
                {key:'fat:low',code:'fat',unit:'g',sign:'>=',limit:'55',low:'45',high:'54.99'}]},
                {count:2,bounds:[{key:'energy:high',code:'energy',unit:'kcal',sign:'<=',limit:'1750',low:'1760',high:'1770'}]}]}}
          if (sodium && carbs && p.scenario.mealLimits[0].carb_total.high==='9') return {
            token:'none',checked:8,distinct:0,incomplete:0,violations:8,candidates:[],removed:0,reasons:[],
            failures:{'ht:food-na':6,'carb_total:high:1':2,'carb_total:high':2},
            breakdown:{passed:0,sodiumOnly:6,carbsOnly:2,both:0,other:0},
            profileConflict:[{key:'ht:food-na',card:'NA-03',meal:null,code:'na',unit:'mg',
              sign:'<',limit:'2000',value:'2000',gap:'0',count:6}],
            carbOverlaps:{remaining:0,groups:[{count:2,bounds:[
              {key:'carb_total:high',meal:null,sign:'<=',limit:'45'},
              {key:'carb_total:high:1',meal:1,sign:'<=',limit:'9'}]}]},
            carbSource:carbs.source,carbTarget:p.scenario.targets.carb_total,
            carbBounds:p.scenario.mealLimits.map((m:any)=>m.carb_total),
            sodium:{...sodium,outsideMg:'500',foodLimitMg:'1500'}}
          if (sodium?.sign==='<') return {token:'none',checked:8,distinct:0,incomplete:1,violations:7,
            candidates:[],failures:{'ht:food-na':7,'eksik:gün:na':1},
            multipleFailures:0,singleFailures:[
              {key:'ht:food-na',meal:null,code:'na',unit:'mg',sign:'<',limit:'1500',closest:'1500',count:7}],
            ...(carbs && {carbSource:carbs.source,carbTarget:p.scenario.targets.carb_total,
              breakdown:{passed:0,sodiumOnly:7,carbsOnly:0,both:0,other:0},
              carbBounds:p.scenario.mealLimits.map((m:any)=>m.carb_total)}),
            sodium:{...sodium,outsideMg:'500',foodLimitMg:'1500'},
            ranges:[{meal:null,code:'na',unit:'mg',low:'1500',high:'1750',sign:'<',limit:'1500'}]}
          if (p.scenario.mealLimits?.[0]?.energy?.low==='62') return {
            token:'none',checked:8,distinct:0,incomplete:0,violations:8,candidates:[],
            elimination:{mealRejected:8,dailyRejected:0,remaining:0,dailyGroups:[],meals:[{
              meal:1,eligible:0,missing:0,remaining:0,groups:[{count:2,
                lines:[{name:'Örnek A',fdc:'1',grams:'50',fixed:false}],
                bounds:[{key:'energy:low:1',code:'energy',unit:'kcal',sign:'>=',limit:'62',value:'51'}]}]}]},
            failures:{'energy:low:1':8,'energy:low':8},multipleFailures:8,singleFailures:[]}
          if (p.scenario.mealLimits?.[0]?.energy?.low==='60') {
            const separate=p.scenario.targets.protein.required
            return {token:'none',checked:8,distinct:0,incomplete:0,violations:8,candidates:[],separate,
              failures:separate?{'energy:low:1':4,'protein:high':4}:{'energy:low:1':4,'energy:high:1':4},
              gaps:separate?[]:[{meal:1,code:'energy',unit:'kcal',low:'60',high:'61',below:4,above:4}]}
          }
          if (p.scenario.mealLimits?.[0]?.energy?.high==='20') {
            return {token:'none',checked:8,distinct:0,incomplete:0,violations:8,candidates:[],
              failures:{'energy:high:1':8,'eksik:2:protein':1},
              ranges:[{meal:1,code:'energy',unit:'kcal',low:'50',high:'75',sign:'<=',limit:'20'}]}
          }
          const replacement=p.scenario.slots[0].kind==='replace'
          const candidates = ['50','75'].map((grams,i)=>({
            matched:[],
            carbs:carbs && {exactGrams:'40',meals:portions[i].map(exactGrams=>{
              const percent=String(Number(exactGrams)*2.5)
              return {exactGrams,percent,exactPercent:percent}
            })},
            sodium:sodium && {foodMg:i?'1500':'1400',totalMg:i?'2000':'1900',
              exactFood:i?'1500':'1400',exactTotal:i?'2000':'1900'},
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
                amounts:carbs ? {carb_total:portions[i][j]} : p.scenario.mealLimits?.[j]?.energy ? {energy:grams} : undefined}
            }),
            totals:[{code:'energy',unit:'kcal',low:'1750',high:'1750',value:replacement
              ? '1749.999999999999999999' : String(3*Number(grams)),status:'altında',
              difference:replacement?'-0.000000000000000001':String(3*Number(grams)-1750)},
              ...(carbs ? [{code:'carb_total',unit:'g',low:'35',high:'45',value:'40',status:'aralıkta',difference:'0'}] : [])]
          }))
          if (carbs && sodium) candidates.forEach((c,i)=>Object.assign(c,{review:{
            priorities:[{code:'carb_total',unit:'g',required:true,distance:'0',firstDistance:'0'}],
            checks:[
              {key:'carb_total:high:2',card:'KH-04',meal:2,code:'carb_total',unit:'g',sign:'<=',
                limit:'30',value:portions[i][1],gap:i?'10':'20'},
              {key:'ht:food-na',card:'NA-03',meal:null,code:'na',unit:'mg',sign:'<=',
                limit:'2000',value:c.sodium.totalMg,gap:i?'0':'100'}]}}))
          if (p.scenario.targetOrder?.[0]==='protein') {
            candidates.forEach((c,i)=>c.totals.unshift({code:'protein',unit:'g',low:'80',high:'90',
              value:i?'91.25':'85',status:i?'üstünde':'aralıkta',difference:i?'1.25':'0'}))
            Object.assign(candidates[1],{rankReason:{kind:'target',code:'protein'}})
          }
          if (p.scenario.preferredMeals?.['99']===2) {
            Object.assign(candidates[0],{matched:['99'],preferenceLocations:{'99':[2,3]}})
            Object.assign(candidates[1],{matched:[],preferenceLocations:{'99':[3]}})
            for (const [i,meals] of [[0,[1,2]],[1,[2]]] as const) {
              for (const j of meals) candidates[i].meals[j].lines=[{fdc:'99',name:'Ders malzemesi',grams:'75'}]
            }
          }
          if (state.diversity) {
            candidates[0].meals[1].lines=[{recipe:1,revision:1,name:'Mercimek çorbası',grams:'250'}]
            candidates[1].meals[1].lines=[{fdc:'3',name:'Nohut',grams:'125'}]
            candidates[1].meals[2].lines=candidates[0].meals[2].lines
            Object.assign(candidates[0],{diversity:{repeats:1,changes:[]}})
            Object.assign(candidates[1],{diversity:{repeats:0,changes:[
              {meal:0,added:[0],removed:[0]},{meal:1,added:[0],removed:[0]}]}})
          }
          if (p.action==='menu_preview' && state.portions) return {
            token:'reviewed',checked:16,distinct:2,incomplete:8,violations:6,removed:1,reasons:['Kahvaltı · FDC 99'],
            mealOptions:[{...full,total:5,excluded:1,missing:2,outside:1,usable:1,distinct:1},
              {...full,unmatched:1,usable:1,distinct:1},full],
            failures:{'eksik:gün:energy':8,'energy:low:1':4,'energy:high':2},candidates}
          if (p.action==='menu_preview' && state.recipeGap) return {
            token:'reviewed',checked:8,distinct:2,incomplete:3,violations:0,candidates,
            failures:{'eksik:gün:energy':3,'eksik:gün:fat':3},
            missingSources:[{meal:2,line:1,name:'Mercimek çorbası',fdc:null,recipe:1,revision:2,count:3,
              nutrients:[{code:'energy',unit:'kcal',ingredients:[{position:2,fdc:'170000'}]},
                {code:'fat',unit:'g',ingredients:[{position:4,fdc:'171413'}]}]}]}
          if (p.action==='menu_preview') return {token:'reviewed',checked:8,distinct:2,incomplete:0,
            carbSource:carbs?.source.trim(),
            sodium:sodium && {...sodium,outsideMg:'500',foodLimitMg:'1500'},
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

async function prepareWeek(page:Page) {
  const box=panel(page)
  await box.getByText(/Günlük menü oluştur/).click()
  await box.getByLabel('Haftalık menü oluştur').check()
  await box.getByLabel('Hafta başlangıcı').fill('2027-01-01')
  await box.getByText('Örnek hedefleri doldur').click()
  await box.getByLabel(/Kurgusal hedefleri/).check()
  await box.getByText('Haftayı oluştur').click()
  await box.getByRole('button',{name:/2027-01-07/}).click()
}

async function combinedExercise(page:Page,weekly:boolean) {
  await page.setViewportSize({width:900,height:720})
  await nav(page,'Kayıtlar')
  await page.getByRole('button',{name:/Vaka A/}).click()
  await nav(page,'Menü editörü')
  await page.getByLabel('Plan tarihi').fill('2027-01-01')
  const box=panel(page)
  await box.getByText(/Günlük menü oluştur/).click()
  if (weekly) await box.getByLabel('Haftalık menü oluştur').check()
  await box.getByText('Örnek hedefleri doldur').click()
  await box.getByLabel('Sodyum ve toplam KH sınırlarını birlikte dene').check()
  await expect(box.getByLabel('Haftalık menü oluştur')).toBeDisabled()
  await box.getByLabel('Toplam KH hedefi').fill('35')
  await box.getByLabel('Toplam KH üst değeri').fill('45')
  await box.getByLabel('Toplam KH zorunlu').check()
  for (const i of [1,2,3]) await box.getByLabel(i+'. öğün KH üst sınırı',{exact:true}).fill('30')
  await box.getByLabel(weekly?'Ortak KH kaynağı':'KH hedeflerinin kaynağı').fill('KH kartı')
  if (weekly) {
    await box.getByLabel('2027-01-01 karşılaştırma').selectOption('<=')
    await box.getByLabel('2027-01-01 sodyum sınırı (mg)').fill('1200')
    await box.getByLabel('2027-01-01 plan dışı tuz (g)').fill('1')
    await box.getByLabel('2027-01-01 sınırın kaynağı').fill('Na kartı')
    await box.getByText('İlk günü boş günlere kopyala (6)').click()
  } else {
    await box.getByLabel('Karşılaştırma').selectOption('<')
    await box.getByLabel('Sodyum sınırı (mg)').fill('2000')
    await box.getByLabel('Plan dışı tuz (g)').fill('1,25')
    await box.getByLabel('Sınırın kaynağı').fill('Na kartı')
  }
  for (const label of [/Kurgusal yetişkinin/,/Tuz kaybı/,/Hastalık ve ilaç/,/Yalnız plan dışındaki/,
                       /Kurgusal yetişkinde Tip 2/,/Öğünlerin sırasını/]) await box.getByLabel(label).check()
  const sodium=box.getByLabel(weekly?/Bu vaka sürümü için yedi/:/Bu vaka sürümü ve plan günü/)
  const carbs=box.getByLabel(/öğünlük KH hedeflerini ve kaynaklarını/)
  const both=box.getByLabel(/birlikte denemeyi onaylıyorum/)
  const review=box.getByLabel(/Kurgusal hedefleri/)
  async function run() {
    await carbs.check()
    await expect(both).toBeDisabled()
    await sodium.check()
    await expect(review).toBeDisabled()
    await both.check()
    await review.check()
    await box.getByText(weekly?'Haftayı oluştur':'Alternatifleri oluştur').click()
  }
  return {box,run,sodium,carbs,both,review}
}

test('daily decision explains the actual meal share and the declared sodium boundary',async ({page})=>{
  const {box,run}=await combinedExercise(page,false)
  await box.getByRole('combobox',{name:'Karşılaştırma'}).selectOption('<=')
  await run()
  await box.getByText('Menü seçim gerekçeleri · 2027-01-01').click()
  await expect(box.getByText(/BİR-01 · Aynı aday/)).toBeVisible()
  await expect(box.getByText('KH-04 · KH kartı')).toBeVisible()
  await expect(box.getByText(/NA-03 · Na kartı · Toplama 500 mg/)).toBeVisible()
  const limits=box.getByRole('table',{name:'Karşılanan sınırlar'})
  await expect(limits.locator('td')).toHaveText(['Toplam KH≤ 30 g','10 gPay %25','20 g',
    'Toplam sodyum≤ 2000 mg','1900 mg','100 mg'])
  await box.getByRole('button',{name:/Alternatif 2 ·/}).click()
  await expect(limits.getByText('Pay %50')).toBeVisible()
  await expect(limits.getByText('Sınırda')).toBeVisible()
  await expect.poll(()=>page.evaluate(()=>document.body.scrollWidth)).toBe(900)
  await box.getByLabel('Plan dışı tuz (g)').fill('0')
  await expect(limits).toHaveCount(0)
})

test('weekly decision compares against the first candidate for that date before accepting a change',async ({page})=>{
  const {box,run}=await combinedExercise(page,true)
  await run()
  await box.getByRole('button',{name:/2027-01-07/}).click()
  await box.getByText('Menü seçim gerekçeleri · 2027-01-07').click()
  await expect(box.getByText(/Günlük sıra · 7. Hedef uzaklıkları/)).toBeVisible()
  await box.getByText('Bu günün alternatiflerini incele').click()
  const options=box.getByRole('region',{name:'Gün alternatifleri'})
  await options.getByText('Önerilen değişimin gerekçeleri · 2027-01-07').click()
  await expect(options.getByText(/Günlük sıra · 8. Hedef uzaklıkları/)).toBeVisible()
  await options.getByText(/2\. seçenek/).click()
  await expect(options.getByText(/Günlük sıra · 9. Hedef uzaklıkları/)).toBeVisible()
  await expect(options.getByRole('table',{name:'Hedef aralığına uzaklık'})).toContainText('Zorunlu')
})

test('combined day requires both approvals again after editing either declaration',async ({page})=>{
  const {box,run,sodium,carbs,both,review}=await combinedExercise(page,false)
  await run()
  await expect(box.getByText('Günlük toplam KH · 35–45 g',{exact:true})).toBeVisible()
  await expect(box.getByText(/Günlük sodyum < 2000 mg · Na kartı/)).toBeVisible()
  const singles=box.getByRole('table',{name:'Tek sınırda elenen birleşimler'})
  await expect(singles.getByText('Eşitlik kabul edilmiyor.')).toBeVisible()
  await expect(singles.locator('td').first()).toHaveText('Besinlerden sodyum')
  await expect(singles.locator('td').nth(1)).toHaveText('< 1500 mg')
  const counts=box.getByRole('table',{name:/Sodyum ve toplam KH · Birleşim/})
  await expect(counts.locator('td')).toHaveText(['0','7','0','0','0','1'])
  await expect(box.getByText(/İkisini birlikte karşılayan/)).toHaveCount(0)
  await expect(box.getByText('Editöre uygula')).toHaveCount(0)
  await box.getByRole('combobox',{name:'Karşılaştırma'}).selectOption('<=')
  await expect(singles).toHaveCount(0)
  await expect(counts).toHaveCount(0)
  for (const approval of [sodium,carbs,both,review]) await expect(approval).not.toBeChecked()
  await run()
  await expect(box.getByText('Toplam KH dağılımı · KH kartı')).toBeVisible()
  await box.getByLabel('KH hedeflerinin kaynağı').fill('Yeni KH')
  for (const approval of [sodium,carbs,both,review]) await expect(approval).not.toBeChecked()
  await expect(box.getByText('Editöre uygula')).toHaveCount(0)
  await run()
  await box.getByText(/Alternatif 2 ·/).click()
  await expect(box.getByText('2000 mg',{exact:true})).toBeVisible()
  await expect(box.getByText('Toplam KH dağılımı · Yeni KH')).toBeVisible()
  page.once('dialog',async d=>{
    expect(d.message()).toContain('Sodyum sınırı ve plan dışı tuz aktarılmaz')
    expect(d.message()).toContain('KH hedefleri ve kaynak aktarılmaz')
    await d.accept()
  })
  await box.getByText('Editöre uygula').click()
  await expect(page.getByLabel('Net gram').first()).toHaveValue('75')
  const applied=await page.evaluate(()=>(window as any).generatorTest.calls.find((p:any)=>p.action==='menu_apply'))
  expect(applied.scenario).toMatchObject({combinedApproved:true,sodium:{approved:true},type2Carbs:{approved:true}})
  await page.keyboard.press('Control+z')
  await expect(page.getByLabel('Net gram')).toHaveCount(0)
})

test('combined conflict shows joint KH bounds when only sodium has a single violation',async ({page})=>{
  const {box,run}=await combinedExercise(page,false)
  const bound=box.getByLabel('1. öğün KH üst sınırı',{exact:true})
  await bound.fill('9')
  await run()
  await box.getByText('2027-01-01 · Çelişen sodyum ve KH sınırlarını incele').click()
  const overlaps=box.getByRole('table',{name:/Birlikte ihlal edilen toplam KH/})
  await expect(overlaps.locator('tbody tr')).toHaveCount(1)
  await expect(overlaps.locator('tbody span')).toHaveText(['Gün ≤ 45 g','08:00 · Kahvaltı ≤ 9 g'])
  await expect(overlaps.locator('td')).toHaveText('2')
  await expect(box.getByRole('table',{name:'Tek ihlalde en yakın değerler'}).locator('td'))
    .toHaveText(['Toplam sodyum< 2000 mg','2000 mg','Eşitlik kabul edilmiyor'])
  await expect(box.getByRole('button',{name:/Editöre uygula/})).toHaveCount(0)
  await expect.poll(()=>page.evaluate(()=>document.body.scrollWidth)).toBe(900)
  await bound.fill('30')
  await expect(overlaps).toHaveCount(0)
})

test('combined week separates failed dates, missing values and overlapping violations',async ({page})=>{
  const {box,run}=await combinedExercise(page,true)
  await box.getByLabel('Ek KH sınırı için tarih').selectOption('2027-01-07')
  const bound=box.getByLabel('2027-01-07 1. öğün KH üst sınırı')
  await bound.fill('9')
  await run()
  const table=box.getByRole('table',{name:/Sodyum ve toplam KH · Birleşim/})
  await expect(table.locator('tbody tr')).toHaveCount(1)
  await expect(table.locator('tbody th')).toHaveText('2027-01-07')
  await expect(table.locator('td')).toHaveText(['0','3','2','2','0','1'])
  const missing=box.getByRole('table',{name:'2027-01-07 · Eksik katkılar'})
  await expect(missing).toBeVisible()
  await expect(missing.locator('tbody th')).toContainText('08:00 · Kahvaltı')
  await expect(missing.locator('td')).toHaveText(['ArmutFDC 169118','Sodyum (mg)','1'])
  const singles=box.getByRole('table',{name:/2027-01-07 · Tek sınırda elenen birleşimler/})
  await expect(singles.locator('tbody th')).toHaveText(['08:00 · Kahvaltı','Gün'])
  await expect(singles.locator('td')).toHaveText(['Toplam KH','≤ 9 g','9,00001 g','2',
    'Besinlerden sodyum','≤ 800 mg','820 mg','3'])
  await expect(box.getByText('Ayrıca 2 birleşim en az iki sınırı ihlal ediyor.')).toBeVisible()
  await expect(box.getByText(/İkisini birlikte karşılayan/)).toBeVisible()
  await box.getByText('2027-01-07 · Çelişen sodyum ve KH sınırlarını incele').click()
  const conflicts=box.getByRole('table',{name:'Tek ihlalde en yakın değerler'})
  await expect(conflicts.locator('td')).toHaveText(['Toplam KH≤ 9 g','9,00001 g','0,00001 g',
    'Toplam sodyum≤ 1200 mg','1220 mg','20 mg'])
  await expect(box.getByText('Yedi günü kaydet')).toHaveCount(0)
  const report=box.getByRole('region',{name:'Eleme adımları'})
  await expect(report.locator('dd')).toHaveText(['1','4','3'])
  await report.getByRole('button',{name:'Besinlerden sodyum ≤ 800 mg sınırını incele'}).click()
  await expect(box.getByLabel('2027-01-07 sodyum sınırı (mg)')).toBeFocused()
  await box.getByLabel('Ek KH sınırı için tarih').selectOption('2027-01-01')
  await report.getByText(/Kahvaltı · 3 seçenek/).click()
  await report.getByRole('button',{name:'Toplam KH ≤ 9 g sınırını incele'}).click()
  await expect(bound).toBeFocused()
  await expect(bound).toHaveValue('9')
  await expect(box.getByLabel(/Kurgusal hedefleri/)).toBeChecked()
  await bound.fill('20')
  await expect(report).toHaveCount(0)
  await expect(conflicts).toHaveCount(0)
  await expect(singles).toHaveCount(0)
  await expect(missing).toHaveCount(0)
  await run()
  await box.getByText('8 birleşim tüm sınırları karşıladı · Eleme nedenleri').click()
  await expect(table.locator('tbody tr')).toHaveCount(7)
  const active=table.locator('tr[aria-current=date]')
  await expect(active.locator('td')).toHaveText(['8','0','0','0','0','0'])
  await box.getByRole('button',{name:/2027-01-07/}).click()
  await expect(active.locator('td')).toHaveText(['3','1','1','1','1','1'])
  await expect(box.getByText('3 birleşim tüm sınırları karşıladı · Eleme nedenleri')).toBeVisible()
  await expect.poll(()=>page.evaluate(()=>document.body.scrollWidth)).toBe(900)
})

test('combined week compares both results, invalidates old dates and clears both forms',async ({page})=>{
  const {box,run,both}=await combinedExercise(page,true)
  await run()
  await box.getByRole('button',{name:/2027-01-07/}).click()
  await expect(box.getByText('Toplam KH dağılımı · KH kartı')).toBeVisible()
  await expect(box.getByText('Günlük sodyum ≤ 1200 mg · Na kartı')).toBeVisible()
  await box.getByText('Yalnız bu günü yenile').click()
  await box.getByText(/Son yenilemeyi karşılaştır/).click()
  await box.getByText(/2027-01-07 · Öğünler ve toplamlar/).click()
  await expect(box.getByRole('row',{name:/Kahvaltı · KH payı/}).locator('td')).toHaveText(['%25','%50'])
  await expect(box.getByRole('row',{name:/Dış katkı dahil/}).locator('td')).toHaveText(['1006','1007'])
  await expect.poll(()=>page.evaluate(()=>document.body.scrollWidth)).toBe(900)
  await box.getByText('Son yenilemeyi geri al').click()
  page.once('dialog',async d=>{
    expect(d.message()).toContain('Sodyum sınırı ve plan dışı tuz aktarılmaz')
    expect(d.message()).toContain('Günlük karşılaştırma hedefleri saklanır')
    await d.accept()
  })
  await box.getByText('Yedi günü kaydet').click()
  await expect(box.getByText(/Yedi gün kaydedildi/)).toBeVisible()
  await box.getByLabel('Hafta başlangıcı').fill('2027-01-02')
  await expect(both).toBeDisabled()
  await expect(box.getByLabel('2027-01-02 sodyum sınırı (mg)')).toHaveValue('')
  await expect(box.getByLabel('Ortak KH kaynağı')).toHaveValue('')
  await expect(box.getByText('Seçilen günü uygula')).toHaveCount(0)
  await box.getByLabel('Sodyum ve toplam KH sınırlarını birlikte dene').uncheck()
  await expect(box.getByLabel('Haftalık menü oluştur')).toBeEnabled()
  await expect(box.getByLabel('Yedi günün sodyum sınırlarını dene')).not.toBeChecked()
  await expect(box.getByLabel(/Haftalık KH dağılımını dene/)).not.toBeChecked()
})

test('daily T2 exercise shares gram bounds, invalidates consent and applies only the chosen meals',async ({page})=>{
  await page.setViewportSize({width:900,height:720})
  await nav(page,'Kayıtlar')
  await page.getByRole('button',{name:/Vaka A/}).click()
  await nav(page,'Menü editörü')
  await page.getByLabel('Plan tarihi').fill('2026-12-31')
  const box=panel(page)
  await box.getByText(/Günlük menü oluştur/).click()
  await box.getByText('Örnek hedefleri doldur').click()
  await box.getByLabel(/Toplam KH dağılımını dene/).check()
  await expect(box.getByLabel('Haftalık menü oluştur')).toBeDisabled()
  await expect(box.getByLabel('Günlük sodyum sınırını dene')).toHaveCount(0)
  const approve=box.getByLabel(/Bu vaka sürümü/)
  const consent=box.getByLabel(/Kurgusal hedefleri/)
  const source=box.getByLabel('KH hedeflerinin kaynağı')
  await expect(consent).toBeDisabled()
  await box.getByLabel('Toplam KH hedefi').fill('35')
  await box.getByLabel('Toplam KH üst değeri').fill('45')
  await box.getByLabel('1. öğün KH üst sınırı').fill('0')
  await box.getByText(/Öğün sınırları ·/).first().click()
  await expect(box.getByLabel('Kahvaltı Toplam KH üst sınırı')).toHaveValue('0')
  await box.getByLabel('2. öğün KH alt sınırı').fill('10')
  await box.getByLabel(/Kurgusal yetişkinde Tip 2/).check()
  await box.getByLabel(/Öğünlerin sırasını/).check()
  await expect(approve).toBeDisabled()
  await box.getByLabel('Toplam KH zorunlu').check()
  await source.fill('Kart A')
  await expect(approve).toBeDisabled()
  await box.getByLabel('3. öğün KH üst sınırı').fill('30')
  await approve.check()
  await consent.check()
  await box.getByLabel('Kahvaltı Toplam KH üst sınırı').fill('1')
  await expect(box.getByLabel('1. öğün KH üst sınırı')).toHaveValue('1')
  await expect(approve).not.toBeChecked()
  await expect(consent).not.toBeChecked()
  await approve.check()
  await consent.check()
  await box.getByText('Alternatifleri oluştur').click()
  const table=box.getByRole('table',{name:/Öğünlerin günlük toplam KH/})
  await expect(table.locator('tbody tr td:last-child')).toHaveText(['%0','%25','%75'])
  await expect(table.locator('tfoot')).toContainText('40 g')
  await source.fill('Kart B')
  await expect(table).toHaveCount(0)
  await expect(approve).not.toBeChecked()
  await approve.check()
  await consent.check()
  await box.getByText('Alternatifleri oluştur').click()
  await box.getByText(/Alternatif 2 ·/).click()
  await expect(table.locator('tbody tr td:last-child')).toHaveText(['%0','%50','%50'])
  await expect.poll(()=>page.evaluate(()=>document.body.scrollWidth)).toBe(900)
  page.once('dialog',async d=>{expect(d.message()).toContain('KH hedefleri ve kaynak aktarılmaz');await d.accept()})
  await box.getByText('Editöre uygula').click()
  const grams=page.getByLabel('Net gram')
  await expect(grams.first()).toHaveValue('75')
  await page.keyboard.press('Control+z')
  await expect(grams).toHaveCount(0)
  await page.keyboard.press('Control+y')
  await expect(grams).toHaveCount(3)
  const calls=await page.evaluate(()=>(window as any).generatorTest.calls)
  const apply=calls.find((p:any)=>p.action==='menu_apply')
  expect(apply.scenario.type2Carbs).toEqual({client:'A',case:'v1',date:'2026-12-31',profile:'T2',
    schedule:apply.meals.map(({name,at}:any)=>({name,at})),code:'carb_total',unit:'g',source:'Kart B',
    scope:true,matched:true,approved:true})
  expect(calls.some((p:any)=>p.action==='plan_save')).toBe(false)
})

test('T2 is limited to a saved day and clearing the exercise preserves explicit meal limits',async ({page})=>{
  const box=panel(page)
  const toggle=box.getByLabel(/Toplam KH dağılımını dene/)
  await nav(page,'Menü editörü')
  await box.getByText(/Günlük menü oluştur/).click()
  await expect(toggle).toHaveCount(0)
  await nav(page,'Kayıtlar')
  await page.getByRole('button',{name:/Vaka A/}).click()
  await nav(page,'Menü editörü')
  await box.getByText(/Günlük menü oluştur/).click()
  await toggle.check()
  await box.getByLabel('1. öğün KH üst sınırı').fill('0')
  await toggle.uncheck()
  await box.getByText(/Öğün sınırları ·/).first().click()
  await expect(box.getByLabel('Kahvaltı Toplam KH üst sınırı')).toHaveValue('0')
  await box.getByLabel('Haftalık menü oluştur').check()
  await expect(toggle).toHaveCount(0)
  await box.getByLabel('Haftalık menü oluştur').uncheck()
  await toggle.check()
  await box.getByLabel('KH hedeflerinin kaynağı').fill('Kart A')
  await page.getByLabel('Plan tarihi').fill('2027-04-15')
  await box.getByText(/Günlük menü oluştur/).click()
  await expect(toggle).not.toBeChecked()
  await toggle.check()
  await expect(box.getByLabel('KH hedeflerinin kaynağı')).toHaveValue('')
})

test('daily sodium declarations bind to a saved day and apply only the selected meals',async ({page})=>{
  await page.setViewportSize({width:900,height:720})
  await nav(page,'Kayıtlar')
  await page.getByRole('button',{name:/Vaka A/}).click()
  await nav(page,'Menü editörü')
  await page.getByLabel('Plan tarihi').fill('2026-12-31')
  const box=panel(page)
  await box.getByText(/Günlük menü oluştur/).click()
  await box.getByText('Örnek hedefleri doldur').click()
  await box.getByLabel('Günlük sodyum sınırını dene').check()
  await expect(box.getByLabel('Haftalık menü oluştur')).toBeDisabled()
  const sign=box.getByLabel('Karşılaştırma')
  const approval=box.getByLabel(/Bu vaka sürümü/)
  const consent=box.getByLabel(/Kurgusal hedefleri/)
  const run=box.getByText('Alternatifleri oluştur')
  await expect(sign).toHaveValue('')
  await expect(consent).toBeDisabled()
  await sign.selectOption('<')
  await box.getByLabel('Sodyum sınırı (mg)').fill('2000')
  await box.getByLabel('Sınırın kaynağı').fill('Örnek kart')
  for (const name of [/Kurgusal yetişkinin/,/Tuz kaybı/,/Hastalık ve ilaç/,/Yalnız plan dışındaki/]) {
    await box.getByLabel(name).check()
  }
  await expect(approval).toBeDisabled()
  await box.getByLabel('Plan dışı tuz (g)').fill('1,25')
  await approval.check()
  await consent.check()
  await run.click()
  await expect(box.getByText(/Sodyum sınırı sağlanmadı · 7/)).toBeVisible()
  await expect(box.getByText(/Sodyum verisi eksik · 1/)).toBeVisible()
  await expect(box.getByText(/Besinlerden sodyum · 1500–1750 mg mevcut · < 1500 mg gerekli/)).toBeVisible()
  await expect(box.getByText('Editöre uygula')).toHaveCount(0)
  await sign.selectOption('<=')
  await expect(approval).not.toBeChecked()
  await expect(consent).not.toBeChecked()
  await approval.check()
  await consent.check()
  await run.click()
  await expect(box.getByText(/Günlük sodyum ≤ 2000 mg · Örnek kart/)).toBeVisible()
  await expect(box.getByText('1900 mg',{exact:true})).toBeVisible()
  await box.getByText(/Alternatif 2 ·/).click()
  await expect(box.getByText('2000 mg',{exact:true})).toBeVisible()
  await expect.poll(()=>page.evaluate(()=>document.body.scrollWidth)).toBe(900)
  await box.getByLabel('Sınırın kaynağı').fill('Yeni kart')
  await expect(box.getByText('Editöre uygula')).toHaveCount(0)
  await expect(approval).not.toBeChecked()
  await approval.check()
  await consent.check()
  await run.click()
  await box.getByText(/Alternatif 2 ·/).click()
  page.once('dialog',async d=>{expect(d.message()).toContain('plan dışı tuz aktarılmaz');await d.accept()})
  await box.getByText('Editöre uygula').click()
  const grams=page.getByLabel('Net gram')
  await expect(grams.first()).toHaveValue('75')
  await page.keyboard.press('Control+z')
  await expect(grams).toHaveCount(0)
  await page.keyboard.press('Control+y')
  await expect(grams).toHaveCount(3)
  const calls=await page.evaluate(()=>(window as any).generatorTest.calls)
  expect(calls.find((p:any)=>p.action==='menu_apply').scenario.sodium).toEqual({
    client:'A',case:'v1',date:'2026-12-31',upperMg:'2000',saltG:'1,25',sign:'<=',source:'Yeni kart',
    scope:true,eligible:true,exclusions:true,saltConfirmed:true,approved:true
  })
  expect(calls.some((p:any)=>p.action==='plan_save')).toBe(false)
})

test('sodium is unavailable for unsaved days and cleared with the plan date',async ({page})=>{
  await nav(page,'Menü editörü')
  const box=panel(page)
  const toggle=box.getByLabel('Günlük sodyum sınırını dene')
  await box.getByText(/Günlük menü oluştur/).click()
  await expect(box.getByText(/Günlük sodyum denemesi için/)).toBeVisible()
  await expect(toggle).toHaveCount(0)
  await nav(page,'Kayıtlar')
  await page.getByRole('button',{name:/Vaka A/}).click()
  await nav(page,'Menü editörü')
  await box.getByText(/Günlük menü oluştur/).click()
  await toggle.check()
  await box.getByLabel('Plan dışı tuz (g)').fill('0')
  await page.getByLabel('Plan tarihi').fill('2027-04-15')
  await box.getByText(/Günlük menü oluştur/).click()
  await expect(toggle).not.toBeChecked()
  await toggle.check()
  await expect(box.getByLabel('Plan dışı tuz (g)')).toHaveValue('')
  await toggle.uncheck()
  await box.getByLabel('Haftalık menü oluştur').check()
  await expect(toggle).toHaveCount(0)
})

async function weeklyCarbs(page:Page) {
  await page.setViewportSize({width:900,height:720})
  await nav(page,'Kayıtlar')
  await page.getByRole('button',{name:/Vaka A/}).click()
  await nav(page,'Menü editörü')
  const box=panel(page)
  await box.getByText(/Günlük menü oluştur/).click()
  await box.getByLabel('Haftalık menü oluştur').check()
  await box.getByLabel('Hafta başlangıcı').fill('2027-01-01')
  await box.getByText('Örnek hedefleri doldur').click()
  await box.getByLabel(/Haftalık KH dağılımını dene/).check()
  await expect(box.getByLabel('Yedi günün sodyum sınırlarını dene')).toHaveCount(0)
  await box.getByLabel('Toplam KH hedefi').fill('30')
  await box.getByLabel('Toplam KH üst değeri').fill('50')
  await box.getByLabel('Toplam KH zorunlu').check()
  for (const i of [1,2,3]) await box.getByLabel(i+'. öğün KH üst sınırı',{exact:true}).fill('30')
  await box.getByLabel('Ortak KH kaynağı').fill('Kart A')
  await box.getByLabel('Ek KH sınırı için tarih').selectOption('2027-01-07')
  await expect(box.getByLabel('Tarihe özel hedefler')).toHaveValue('2027-01-07')
  await box.getByLabel('Toplam KH için güne özel hedef').check()
  await box.getByLabel('2027-01-07 Toplam KH hedefi').fill('35')
  await box.getByLabel('2027-01-07 1. öğün KH üst sınırı').fill('20')
  await box.getByLabel('2027-01-07 KH kaynağı').fill('Kart B')
  await box.getByLabel(/Kurgusal yetişkinde Tip 2/).check()
  await box.getByLabel(/Öğünlerin sırasını/).check()
  await box.getByLabel('2027-01-07 Toplam KH zorunlu').uncheck()
  await expect(box.getByLabel(/Bu vaka sürümü ve yedi tarih/)).toBeDisabled()
  await box.getByLabel('2027-01-07 Toplam KH zorunlu').check()
  await box.getByLabel(/Bu vaka sürümü ve yedi tarih/).check()
  await box.getByLabel(/Kurgusal hedefleri/).check()
  await box.getByText('Haftayı oluştur').click()
  return box
}

test('weekly T2 shows dated limits and meal shares through renewal, undo, save and apply',async ({page})=>{
  const box=await weeklyCarbs(page)
  await expect(box.getByText('Toplam KH dağılımı · Kart A')).toBeVisible()
  await box.getByRole('button',{name:/2027-01-07/}).click()
  await expect(box.getByText('Toplam KH dağılımı · Kart B')).toBeVisible()
  await box.getByText('Yedi günün KH dağılımını karşılaştır').click()
  const table=box.getByRole('table',{name:/Öğün ve gün toplamları/})
  const last=table.locator('tbody tr').last().locator('td')
  await expect(table.locator('tbody tr')).toHaveCount(7)
  await expect(last).toHaveText(['…–20','10','40','%25'])
  await box.getByLabel('Karşılaştırılacak öğün').selectOption('1')
  await expect(last).toHaveText(['…–30','20','40','%50'])
  await expect.poll(()=>page.evaluate(()=>document.body.scrollWidth)).toBe(900)
  await box.getByText('Yalnız bu günü yenile').click()
  await expect(last).toHaveText(['…–30','10','40','%25'])
  await box.getByText(/Son yenilemeyi karşılaştır/).click()
  await box.getByText(/2027-01-07 · Öğünler ve toplamlar/).click()
  await expect(box.getByRole('row',{name:/Kahvaltı · KH payı/}).locator('td')).toHaveText(['%25','%50'])
  await box.getByText('Son yenilemeyi geri al').click()
  await expect(last).toHaveText(['…–30','20','40','%50'])
  page.once('dialog',async d=>{expect(d.message()).toContain('Günlük karşılaştırma hedefleri saklanır');await d.accept()})
  await box.getByText('Yedi günü kaydet').click()
  await expect(box.getByText(/Yedi gün kaydedildi/)).toBeVisible()
  await box.getByText('Yenilemeyi yinele').click()
  page.once('dialog',d=>d.accept())
  await box.getByText('Seçilen günü uygula').click()
  await expect(page.getByLabel('Plan tarihi')).toHaveValue('2027-01-07')
  const calls=await page.evaluate(()=>(window as any).generatorTest.calls.filter((p:any)=>p.action.startsWith('menu_week')))
  expect(calls.map((p:any)=>p.action)).toEqual(['menu_week','menu_week_renew','menu_week_save','menu_week_apply'])
  for (const {scenario} of calls) {
    expect(scenario).not.toHaveProperty('type2Carbs')
    expect(Object.keys(scenario.weekType2Carbs)).toHaveLength(7)
    expect(scenario.weekType2Carbs['2027-01-01'].source).toBe('Kart A')
    expect(scenario.weekType2Carbs['2027-01-07']).toMatchObject({source:'Kart B',date:'2027-01-07',client:'A',
      case:'v1',scope:true,matched:true,approved:true,profile:'T2',unit:'g',code:'carb_total'})
    expect(scenario.weekType2Carbs['2027-01-07'].limits[0]).toEqual({low:'',high:'20'})
    expect(scenario.dayTargets['2027-01-07'].carb_total.low).toBe('35')
  }
})

test('weekly T2 shows failed date, clears consent and resets dated declarations on a new week',async ({page})=>{
  const box=await weeklyCarbs(page)
  await box.getByLabel('2027-01-07 1. öğün KH üst sınırı').fill('9')
  const approve=box.getByLabel(/Bu vaka sürümü ve yedi tarih/)
  await expect(approve).not.toBeChecked()
  await expect(box.getByText('Seçilen günü uygula')).toHaveCount(0)
  await approve.check()
  await box.getByLabel(/Kurgusal hedefleri/).check()
  await box.getByText('Haftayı oluştur').click()
  await expect(box.getByRole('alert')).toContainText('2027-01-07')
  await expect(box.getByText('Toplam KH kaynağı · Kart B')).toBeVisible()
  await expect(box.getByText('Yedi günü kaydet')).toHaveCount(0)
  await box.getByLabel('Hafta başlangıcı').fill('2027-01-02')
  await expect(box.getByLabel('Ortak KH kaynağı')).toHaveValue('')
  await expect(box.getByLabel('2027-01-07 KH kaynağı')).toHaveValue('')
  await expect(box.getByLabel('2027-01-07 1. öğün KH üst sınırı')).toHaveValue('')
  await expect(box.getByLabel('1. öğün KH üst sınırı',{exact:true})).toHaveValue('30')
  await expect(approve).toBeDisabled()
})

async function weeklySodium(page:Page) {
  await page.setViewportSize({width:900,height:720})
  await nav(page,'Kayıtlar')
  await page.getByRole('button',{name:/Vaka A/}).click()
  await nav(page,'Menü editörü')
  const box=panel(page)
  await box.getByText(/Günlük menü oluştur/).click()
  await box.getByLabel('Haftalık menü oluştur').check()
  await box.getByLabel('Hafta başlangıcı').fill('2027-01-01')
  await box.getByText('Örnek hedefleri doldur').click()
  await box.getByLabel('Yedi günün sodyum sınırlarını dene').check()
  await box.getByLabel('2027-01-01 karşılaştırma').selectOption('<')
  await box.getByLabel('2027-01-01 sodyum sınırı (mg)').fill('1200')
  await box.getByLabel('2027-01-01 plan dışı tuz (g)').fill('0')
  await box.getByLabel('2027-01-01 sınırın kaynağı').fill('Kart A')
  await box.getByLabel('2027-01-07 plan dışı tuz (g)').fill('1')
  await box.getByRole('button',{name:'İlk günü boş günlere kopyala (5)'}).click()
  await expect(box.getByText(/6\/7 gün dolu/)).toBeVisible()
  await expect(box.getByLabel('2027-01-06 plan dışı tuz (g)')).toHaveValue('0')
  await expect(box.getByLabel('2027-01-07 plan dışı tuz (g)')).toHaveValue('1')
  await expect(box.getByLabel('2027-01-07 sodyum sınırı (mg)')).toHaveValue('')
  for (const name of [/Kurgusal yetişkinin/,/Tuz kaybı/,/Hastalık ve ilaç/,/Yalnız plan dışındaki/]) {
    await box.getByLabel(name).check()
  }
  const approval=box.getByLabel(/Bu vaka sürümü için yedi/)
  await expect(approval).toBeDisabled()
  await box.getByLabel('2027-01-07 karşılaştırma').selectOption('<=')
  await box.getByLabel('2027-01-07 sodyum sınırı (mg)').fill('1400')
  await box.getByLabel('2027-01-07 sınırın kaynağı').fill('Kart B')
  await expect(box.getByText(/7\/7 gün dolu/)).toBeVisible()
  await approval.check()
  await box.getByLabel(/Kurgusal hedefleri/).check()
  await box.getByText('Haftayı oluştur').click()
  return box
}

test('week sodium stays with its date on renewal, comparison, undo, save and apply',async ({page})=>{
  const box=await weeklySodium(page)
  await expect(box.getByText('Günlük sodyum < 1200 mg · Kart A')).toBeVisible()
  await box.getByRole('button',{name:/2027-01-07/}).click()
  await expect(box.getByText('Günlük sodyum ≤ 1400 mg · Kart B')).toBeVisible()
  await box.getByText('Yedi günün sodyum toplamları').click()
  const totals=box.getByRole('table',{name:/Sodyum \(mg\)/})
  await expect(totals.locator('tbody tr')).toHaveCount(7)
  await expect(totals.locator('tbody tr').last().locator('td')).toHaveText(['606','400','1006','≤ 1400'])
  await expect.poll(()=>page.evaluate(()=>document.body.scrollWidth)).toBe(900)
  await expect(box.getByText(/Sodyum sınırları, kaynaklar/)).toBeVisible()
  page.once('dialog',async d=>{expect(d.message()).toContain('plan dışı tuz aktarılmaz');await d.accept()})
  await box.getByText('Yedi günü kaydet').click()
  await expect(box.getByText(/Yedi gün kaydedildi/)).toBeVisible()
  await box.getByText('Yalnız bu günü yenile').click()
  await expect(box.getByText('1007 mg',{exact:true})).toBeVisible()
  await box.getByText(/Son yenilemeyi karşılaştır/).click()
  await box.getByText(/2027-01-07 · Öğünler ve toplamlar/).click()
  await expect(box.getByRole('row',{name:/Dış katkı dahil/}).locator('td')).toHaveText(['1006','1007'])
  await box.getByText('Son yenilemeyi geri al').click()
  await expect(box.getByText('1006 mg',{exact:true})).toBeVisible()
  await box.getByText('Yenilemeyi yinele').click()
  page.once('dialog',async d=>{expect(d.message()).toContain('plan dışı tuz aktarılmaz');await d.accept()})
  await box.getByText('Seçilen günü uygula').click()
  await expect(page.getByLabel('Plan tarihi')).toHaveValue('2027-01-07')
  const calls=await page.evaluate(()=>(window as any).generatorTest.calls.filter(
    (p:any)=>p.action.startsWith('menu_week')))
  expect(calls.map((p:any)=>p.action)).toEqual(['menu_week','menu_week_save','menu_week_renew','menu_week_apply'])
  for (const {scenario} of calls) {
    expect(scenario).not.toHaveProperty('sodium')
    expect(Object.keys(scenario.weekSodium)).toHaveLength(7)
    expect(scenario.weekSodium['2027-01-07']).toEqual({client:'A',case:'v1',date:'2027-01-07',
      sign:'<=',upperMg:'1400',saltG:'1',source:'Kart B',scope:true,eligible:true,exclusions:true,
      saltConfirmed:true,approved:true})
  }
})

test('week sodium edits invalidate approval, highlight an impossible day and clear after a date change',async ({page})=>{
  const box=await weeklySodium(page)
  const approval=box.getByLabel(/Bu vaka sürümü için yedi/)
  const consent=box.getByLabel(/Kurgusal hedefleri/)
  await expect(box.getByText('Seçilen günü uygula')).toBeVisible()
  await box.getByLabel('2027-01-07 sodyum sınırı (mg)').fill('400')
  await expect(box.getByText('Seçilen günü uygula')).toHaveCount(0)
  await expect(approval).not.toBeChecked()
  await expect(consent).toBeDisabled()
  await approval.check()
  await consent.check()
  await box.getByText('Haftayı oluştur').click()
  await expect(box.getByRole('alert')).toContainText('2027-01-07')
  await expect(box.getByText('Günlük sodyum ≤ 400 mg · Kart B')).toBeVisible()
  await expect(box.getByText(/Sodyum sınırı sağlanmadı · 8/)).toBeVisible()
  await expect(box.getByText('Yedi günü kaydet')).toHaveCount(0)
  await box.getByLabel('Hafta başlangıcı').fill('2027-01-02')
  await expect(box.getByText(/0\/7 gün dolu/)).toBeVisible()
  await expect(box.getByLabel('2027-01-07 plan dışı tuz (g)')).toHaveValue('')
  await expect(box.getByLabel(/Tuz kaybı/)).not.toBeChecked()
  await expect(approval).toBeDisabled()
  await box.getByLabel('Yedi günün sodyum sınırlarını dene').uncheck()
  await consent.check()
  await box.getByText('Haftayı oluştur').click()
  expect(await page.evaluate(()=>(window as any).generatorTest.calls.at(-1).scenario)).not.toHaveProperty('weekSodium')
})

test('target priority reorders inputs, explains the ranking and keeps kcal and selected rows aligned',async ({page})=>{
  await page.setViewportSize({width:900,height:720})
  await nav(page,'Menü editörü')
  await prepare(page)
  const box=panel(page)
  const consent=box.getByLabel(/Kurgusal hedefleri/)
  const order=box.getByLabel('Protein önceliği')
  await order.selectOption('1')
  await expect(box.getByText('Editöre uygula')).toHaveCount(0)
  await expect(consent).not.toBeChecked()
  await expect(box.locator('.goal-priority strong')).toHaveText(['Protein (g)','Enerji (kcal)','Toplam KH (g)','Yağ (g)'])
  await expect(box.getByLabel('Protein hedefi')).toHaveValue('80')
  await expect(box.getByLabel('Enerji hedefi')).toHaveValue('1750')
  await consent.check()
  await box.getByText('Alternatifleri oluştur').click()
  await expect(box.getByRole('button',{name:'Alternatif 1 · 150 kcal'})).toBeVisible()
  await box.getByText('Alternatiflerin hedeflerini karşılaştır').click()
  const table=box.getByRole('table',{name:'Alternatiflerin hedef farkları'})
  await expect(table.locator('thead th')).toHaveText(['Alternatif','Protein (g)','Enerji (kcal)'])
  await expect(table).toContainText('üstünde (+1,25)')
  await expect(table).toContainText('altında (-1.600)')
  await expect(box.getByText(/İlk fark Protein hedefinde/)).toBeVisible()
  await table.getByRole('radio',{name:'2. alternatifi incele'}).check()
  await box.getByText('Alternatiflerin hedeflerini karşılaştır').click()
  await expect(box.locator('.goal-comparison table')).toHaveCount(0)
  await box.getByText('Alternatiflerin hedeflerini karşılaştır').click()
  await expect(table.getByRole('radio').last()).toBeChecked()
  await expect(box.getByRole('button',{name:'Alternatif 2 · 225 kcal'})).toHaveAttribute('aria-pressed','true')
  await expect(box.getByText('Yeni 1 · 75 g').first()).toBeVisible()
  await expect.poll(()=>page.evaluate(()=>document.body.scrollWidth)).toBe(900)
  const last=await page.evaluate(()=>(window as any).generatorTest.calls.filter((p:any)=>p.action==='menu_preview').at(-1))
  expect(last.scenario.targetOrder).toEqual(['protein','energy','carb_total','fat'])
  await box.getByText('Varsayılan sıraya dön').click()
  await expect(order).toHaveValue('2')
  await expect(consent).not.toBeChecked()
  await expect(table).toHaveCount(0)
})

test('weekly comparison follows dates, selection, renewal and undo',async ({page})=>{
  await nav(page,'Menü editörü')
  await prepareWeek(page)
  const box=panel(page)
  await box.getByLabel('Tarihe özel hedefler').selectOption('2027-01-07')
  await box.getByLabel('Enerji için güne özel hedef').check()
  await box.getByLabel('2027-01-07 Enerji hedefi').fill('1800')
  await box.getByLabel('Yağ önceliği').selectOption('1')
  await box.getByLabel(/Kurgusal hedefleri/).check()
  await box.getByText('Haftayı oluştur').click()
  await box.getByText('Yedi günün hedeflerini karşılaştır').click()
  const table=box.getByRole('table',{name:'Haftanın hedef farkları'})
  const days=table.locator('tbody tr')
  await expect(days).toHaveCount(7)
  await expect(days.first()).toContainText('Hedef 1750')
  await expect(days.last()).toContainText('Hedef 1800')
  await expect(days.last()).toContainText('altında (-100)')
  await days.last().getByRole('radio').check()
  await expect(box.getByRole('button',{name:/2027-01-07/})).toHaveAttribute('aria-pressed','true')
  await box.getByText('Yalnız bu günü yenile').click()
  await expect(days.last()).toContainText('1.701,25')
  await expect(days.last()).toContainText('altında (-98,75)')
  const renewal=await page.evaluate(()=>(window as any).generatorTest.calls.find((p:any)=>p.action==='menu_week_renew'))
  expect(renewal.scenario.targetOrder).toEqual(['fat','energy','protein','carb_total'])
  expect(renewal.index).toBe(6)
  await box.getByRole('button',{name:/yenilemeyi geri al/i}).click()
  await expect(days.last()).toContainText('1.700')
  await expect(days.last().getByRole('radio')).toBeChecked()
})

test('weekly targets follow calendar dates, invalidate consent and update counts with the selection',async ({page})=>{
  await page.setViewportSize({width:900,height:720})
  await nav(page,'Menü editörü')
  await prepareWeek(page)
  const box=panel(page)
  const day=box.getByLabel('Tarihe özel hedefler')
  const consent=box.getByLabel(/Kurgusal hedefleri/)
  const run=box.getByText('Haftayı oluştur')
  const cap=box.getByLabel('Haftalık tekrar üst sınırı')
  await expect(cap).toHaveValue('4')
  await cap.selectOption('2')
  await expect(consent).not.toBeChecked()
  await expect(run).toBeDisabled()
  await day.selectOption('2027-01-07')
  await box.getByLabel('Enerji için güne özel hedef').check()
  const value=box.getByLabel('2027-01-07 Enerji hedefi')
  await expect(value).toHaveValue('1750')
  await value.fill('1690,5')
  await box.getByLabel('2027-01-07 Enerji üst değeri').fill('1710')
  await box.getByLabel('2027-01-07 Enerji zorunlu').check()
  await box.getByLabel('Enerji hedefi',{exact:true}).fill('1810')
  await expect(value).toHaveValue('1690,5')
  await expect.poll(()=>page.evaluate(()=>document.body.scrollWidth)).toBe(900)
  await consent.check()
  await run.click()
  const targets=box.getByRole('table',{name:'Günlük hedef karşılaştırması'})
  await expect(targets).toContainText('1810 kcal')
  await expect(box.getByText('8 farklı içerik')).toBeVisible()
  const options=box.getByRole('table',{name:/Öğün başına seçenek sayıları/})
  await expect(options).toBeHidden()
  await box.getByText('Öğün seçenekleri ve içerik çeşitliliği').click()
  await expect(options).toHaveAccessibleName('2027-01-01 · Öğün başına seçenek sayıları')
  await expect(options.locator('tbody tr').first().locator('td')).toHaveText(['4','0','0','0','0','4','4'])
  await box.getByRole('button',{name:/2027-01-07/}).click()
  await expect(targets).toContainText('1690,5–1710 kcal')
  await expect(options).toHaveAccessibleName('2027-01-07 · Öğün başına seçenek sayıları')
  await expect(options.locator('tbody tr').first().locator('td')).toHaveText(['4','0','0','0','1','3','3'])
  await expect(box.getByText('6 farklı içerik')).toBeVisible()
  await expect(box.getByText(/Enerji altında · 2/)).toBeVisible()
  await box.getByText('Yalnız bu günü yenile').click()
  await expect(box.getByText('Ürün 7 · 57 g').first()).toBeVisible()
  const settings=await page.evaluate(()=>(window as any).generatorTest.calls.find((p:any)=>p.action==='menu_week_renew').scenario)
  expect(settings.maxRepeats).toBe(2)
  expect(settings.dayTargets).toEqual({'2027-01-07':{energy:{low:'1690,5',high:'1710',required:true}}})
  await value.fill('9999')
  await box.getByLabel('2027-01-07 Enerji üst değeri').fill('')
  await expect(consent).not.toBeChecked()
  await consent.check()
  await run.click()
  await expect(box.getByRole('alert')).toContainText('2027-01-07')
  await expect(options).toHaveAccessibleName('2027-01-07 · Öğün başına seçenek sayıları')
  await expect(options.locator('tbody tr').first().locator('td')).toHaveText(['4','0','0','0','4','0','0'])
  await expect(box.getByText('Seçilen günü uygula')).toHaveCount(0)
  await day.selectOption('2027-01-01')
  await box.getByRole('button',{name:'Enerji ≥ 9999 kcal sınırını incele'}).click()
  await expect(day).toHaveValue('2027-01-07')
  await expect(value).toBeFocused()
  await expect(consent).toBeChecked()
  await box.getByLabel('Hafta başlangıcı').fill('2028-02-26')
  await expect(day.locator('option')).toHaveCount(7)
  await day.selectOption('2028-02-29')
  await expect(box.getByText(/1 tarih bu haftanın dışında/)).toBeVisible()
  await expect(box.getByLabel('Enerji için güne özel hedef')).not.toBeChecked()
  await consent.check()
  await run.click()
  expect(await page.evaluate(()=>(window as any).generatorTest.calls.at(-1).scenario.dayTargets)).toEqual({})
  await box.getByLabel('Hafta başlangıcı').fill('2027-01-01')
  await day.selectOption('2027-01-07')
  await expect(value).toHaveValue('9999')
  await box.getByLabel('Enerji için güne özel hedef').uncheck()
  await expect(value).toHaveCount(0)
  await box.getByLabel('Haftalık menü oluştur').uncheck()
  await consent.check()
  await box.getByText('Alternatifleri oluştur').click()
  const daily=await page.evaluate(()=>(window as any).generatorTest.calls.at(-1).scenario)
  expect(daily).not.toHaveProperty('dayTargets')
  expect(daily).not.toHaveProperty('maxRepeats')
})

test('weekly conflict points to date, main, options and limit without a partial plan or silent edits',async ({page})=>{
  await page.setViewportSize({width:900,height:720})
  await nav(page,'Menü editörü')
  const box=panel(page)
  const consent=box.getByLabel(/Kurgusal hedefleri/)
  const issue=box.getByRole('region',{name:'Haftalık çakışma'})
  await page.evaluate(()=>{(window as any).generatorTest.conflict=true})
  await box.getByText(/Günlük menü oluştur/).click()
  await box.getByLabel('Haftalık menü oluştur').check()
  await box.getByLabel('Hafta başlangıcı').fill('2027-01-01')
  await box.getByText('Örnek hedefleri doldur').click()
  await consent.check()
  await box.getByText('Haftayı oluştur').click()
  await expect(issue).toContainText('Tarif 2 · Sürüm 3')
  await expect(issue.getByRole('alert')).toContainText('İki gün için tek içerik')
  await expect(box.getByText('Seçilen günü uygula')).toHaveCount(0)
  await expect(box.getByText('Yedi günü kaydet')).toHaveCount(0)
  await issue.getByRole('button',{name:/2027-01-07/}).click()
  await expect(box.getByLabel('Tarihe özel hedefler')).toBeFocused()
  await expect(box.getByLabel('Tarihe özel hedefler')).toHaveValue('2027-01-07')
  await issue.getByText('Tekrar denetimine git').click()
  await expect(box.getByLabel('Tekrar denetimi')).toBeFocused()
  await issue.getByText('Öğün seçeneklerine git').click()
  await expect(box.locator('[data-menu-field="options:3"]')).toBeFocused()
  await issue.getByText('Tekrar sınırına git').click()
  const cap=box.getByLabel('Haftalık tekrar üst sınırı')
  await expect(cap).toBeFocused()
  await expect(consent).toBeChecked()
  await expect.poll(()=>page.evaluate(()=>document.body.scrollWidth)).toBe(900)
  await cap.selectOption('3')
  await expect(issue).toHaveCount(0)
  await expect(consent).not.toBeChecked()
  await consent.check()
  await pause(page,'menu_week')
  await box.getByText('Haftayı oluştur').click()
  await box.getByText('Vazgeç').click()
  await release(page)
  await expect(issue).toHaveCount(0)
  await expect(consent).not.toBeChecked()
})

test('failed renewal explains protected dates without overwriting the week or redo',async ({page})=>{
  await nav(page,'Menü editörü')
  await prepareWeek(page)
  const box=panel(page)
  const issue=box.getByRole('region',{name:'Haftalık çakışma'})
  const renew=box.getByText('Yalnız bu günü yenile')
  await renew.click()
  await box.getByText('Son yenilemeyi geri al').click()
  await page.evaluate(()=>Object.assign((window as any).generatorTest,{noChange:true,conflict:true}))
  await renew.click()
  await expect(issue).toContainText('Korunan · 1')
  await expect(issue).toContainText('Yeni içerik · 1')
  await expect(box.getByText('Seçilen günü uygula')).toBeEnabled()
  await box.getByLabel('Bu günü sabit tut').check()
  await expect(issue).toHaveCount(0)
  await box.getByLabel('Bu günü sabit tut').uncheck()
  await renew.click()
  await expect(issue).toBeVisible()
  await box.getByText('Yenilemeyi yinele').click()
  await expect(issue).toHaveCount(0)
  await box.getByText('Son yenilemeyi geri al').click()
  await expect(issue).toHaveCount(0)
})

test('a blocked rotation opens the affected day without silently pinning or changing it',async ({page})=>{
  await nav(page,'Menü editörü')
  await prepareWeek(page)
  const box=panel(page)
  const hold=box.getByLabel('Bu günü sabit tut')
  await hold.check()
  await page.evaluate(()=>{(window as any).generatorTest.blockRotate=true})
  await box.getByRole('button',{name:/Serbest günleri yenile/}).click()
  const issue=box.getByRole('region',{name:'Haftalık çakışma'})
  await expect(issue.getByRole('table')).toHaveCount(0)
  await issue.getByText('2027-01-02 gününü haftada aç').click()
  await expect(hold).toBeFocused()
  await expect(hold).not.toBeChecked()
  await expect(issue).toHaveCount(0)
  await expect(box.getByRole('button',{name:/2027-01-02 · .*kcal/})).toHaveAttribute('aria-pressed','true')
  await expect(box.getByRole('button',{name:/2027-01-07 .*Sabit/})).toBeVisible()
  await expect(box.getByText('Serbest günleri yenile (6)')).toBeEnabled()
})

test('held dates survive a group renewal and cannot be individually replaced',async ({page})=>{
  await nav(page,'Menü editörü')
  await prepareWeek(page)
  const box=panel(page)
  const hold=box.getByLabel('Bu günü sabit tut')
  const rotate=box.getByRole('button',{name:/Serbest günleri yenile/})
  const selectDay=(d:number)=>box.getByRole('button',{name:new RegExp('2027-01-0'+d)})
  await hold.check()
  await expect(box.getByText('Yalnız bu günü yenile')).toBeDisabled()
  await expect(selectDay(7)).toContainText('Sabit')
  await selectDay(2).click()
  await hold.check()
  await expect(rotate).toHaveText('Serbest günleri yenile (5)')
  await pause(page,'menu_week_rotate')
  await rotate.click()
  await expect(hold).toBeDisabled()
  await release(page)
  await expect(box.getByText('5 gün yenilendi.')).toBeVisible()
  await expect(hold).toBeChecked()
  await expect(box.getByText('Ürün 1 · 51 g').first()).toBeVisible()
  await selectDay(7).click()
  await expect(box.getByText('Ürün 6 · 56 g').first()).toBeVisible()
  const request=await page.evaluate(()=>(window as any).generatorTest.calls.find((p:any)=>p.action==='menu_week_rotate'))
  expect(request).toMatchObject({token:'first',heldDates:['2027-01-07','2027-01-02'],selection:[0,1,2,3,4,5,6]})
  await selectDay(1).click()
  await expect(box.getByText('Ürün 2 · 52 g').first()).toBeVisible()
  for(const d of [1,3,4,5,6]) {
    await selectDay(d).click()
    await hold.check()
  }
  await expect(rotate).toBeDisabled()
  await expect(box.getByText(/en az bir günü serbest bırak/)).toBeVisible()
  await box.getByText('Önizlemeyi kapat',{exact:true}).click()
  await box.getByLabel(/Kurgusal hedefleri/).check()
  await box.getByText('Haftayı oluştur').click()
  await expect(rotate).toHaveText('Serbest günleri yenile (7)')
  await expect(hold).not.toBeChecked()
  await expect(page.getByLabel('Net gram')).toHaveCount(0)
})

test('compare a renewal, undo and redo while respecting held dates and the active selection',async ({page})=>{
  await page.setViewportSize({width:900,height:720})
  await nav(page,'Menü editörü')
  await prepareWeek(page)
  const box=panel(page)
  const undo=box.getByRole('button',{name:'Son yenilemeyi geri al'})
  const redo=box.getByRole('button',{name:'Yenilemeyi yinele'})
  const hold=box.getByLabel('Bu günü sabit tut')
  await box.getByText('Yalnız bu günü yenile').click()
  await box.getByText('Son yenilemeyi karşılaştır · 1 gün').click()
  await box.getByText('2027-01-07 · Öğünler ve toplamlar').click()
  await expect(box.getByText('Önce · Ürün 6 · FDC 6 · 56 g')).toHaveCount(3)
  await expect(box.getByText('Sonra · Ürün 7 · FDC 7 · 57 g')).toHaveCount(3)
  await expect(box.getByRole('cell',{name:'1701,25',exact:true})).toBeVisible()
  await box.getByText('Alışverişte değişen miktarlar · 1 malzeme').click()
  await expect(box.getByText('56,00 g → 57,00 g')).toBeVisible()
  await expect.poll(()=>page.evaluate(()=>document.body.scrollWidth)).toBe(900)
  await hold.check()
  await expect(undo).toBeDisabled()
  await expect(box.getByText(/önce şu günleri serbest bırak/)).toContainText('2027-01-07')
  await hold.uncheck()
  await box.getByText(/Haftalık alışveriş listesi/).click()
  await undo.click()
  await expect(box.getByText('Armut · 56,00 g')).toBeVisible()
  await expect(box.locator('.generator-results')).toContainText('Ürün 6 · 56 g')
  await hold.check()
  await expect(redo).toBeDisabled()
  await hold.uncheck()
  await redo.click()
  await expect(box.getByText('Armut · 57,00 g')).toBeVisible()
  await expect(page.getByLabel('Net gram')).toHaveCount(0)
  page.once('dialog',d=>d.accept())
  await box.getByText('Seçilen günü uygula').click()
  await expect(page.getByLabel('Net gram').first()).toHaveValue('57')
  const calls=await page.evaluate(()=>(window as any).generatorTest.calls.filter((p:any)=>p.action.startsWith('menu_week')))
  expect(calls.map((p:any)=>p.action)).toEqual(['menu_week','menu_week_renew','menu_week_apply'])
  expect(calls[2]).toMatchObject({token:'renewed',selection:[0,1,2,3,4,5,7]})
})

test('shopping comparison separates sources and uses exact fractions even when rounded amounts match',async ({page})=>{
  await page.evaluate(()=>{(window as any).generatorTest.fractions=true})
  await nav(page,'Menü editörü')
  await prepareWeek(page)
  const box=panel(page)
  await box.getByText('Yalnız bu günü yenile').click()
  await box.getByText(/Son yenilemeyi karşılaştır/).click()
  await box.getByText('Alışverişte değişen miktarlar · 3 malzeme').click()
  await expect(box.getByText('≈0,33 g (tam 1/3 g) → ≈0,33 g (tam 331/1000 g)')).toBeVisible()
  await expect(box.getByText('Eklendi · 1,00 g')).toBeVisible()
  await expect(box.getByText('Çıkarıldı · 1,00 g')).toBeVisible()
})

test('group undo restores saved status without writes and rejects stale data on retry',async ({page})=>{
  await nav(page,'Kayıtlar')
  await page.getByRole('button',{name:/Vaka A/}).click()
  await nav(page,'Menü editörü')
  await prepareWeek(page)
  const box=panel(page)
  const save=box.getByText('Yedi günü kaydet',{exact:true})
  const hold=box.getByLabel('Bu günü sabit tut')
  const undo=box.getByText('Son yenilemeyi geri al')
  const redo=box.getByText('Yenilemeyi yinele')
  await hold.check()
  page.once('dialog',d=>d.accept())
  await save.click()
  await expect(box.getByText(/Yedi gün kaydedildi/)).toBeVisible()
  await box.getByText('Serbest günleri yenile (6)').click()
  await box.getByText('Son yenilemeyi karşılaştır · 6 gün').click()
  await expect(box.getByText(/Öğünler ve toplamlar/)).toHaveCount(6)
  await expect(box.getByText('Haftalık malzeme miktarları değişmedi.')).toBeVisible()
  await expect(save).toBeEnabled()
  await undo.click()
  await expect(hold).toBeChecked()
  await expect(save).toBeDisabled()
  await box.getByRole('button',{name:/2027-01-01/}).click()
  await expect(box.locator('.generator-results')).toContainText('Ürün 0 · 50 g')
  await redo.click()
  await expect(box.locator('.generator-results')).toContainText('Ürün 1 · 51 g')
  await expect(save).toBeEnabled()
  await undo.click()
  await page.evaluate(()=>{(window as any).generatorTest.stale=true})
  await box.getByText('Yalnız bu günü yenile').click()
  await expect(box.getByRole('alert')).toContainText('katalog değişti')
  await expect(redo).toHaveCount(0)
  await expect(save).toHaveCount(0)
  await expect(box.getByLabel(/Kurgusal hedefleri/)).not.toBeChecked()
  expect(await page.evaluate(()=>(window as any).generatorTest.calls.filter((p:any)=>p.action==='menu_week_save'))).toHaveLength(1)
})

test('a no-op or cancelled request retains redo until the search changes',async ({page})=>{
  await nav(page,'Menü editörü')
  await prepareWeek(page)
  const box=panel(page)
  const renew=box.getByText('Yalnız bu günü yenile')
  const redo=box.getByText('Yenilemeyi yinele')
  await renew.click()
  await box.getByText('Son yenilemeyi geri al').click()
  await page.evaluate(()=>{(window as any).generatorTest.noChange=true})
  await renew.click()
  await expect(box.getByText('Hafta korundu.')).toBeVisible()
  await expect(redo).toBeEnabled()
  await pause(page,'menu_week_renew')
  await page.evaluate(()=>{(window as any).generatorTest.noChange=false})
  await renew.click()
  await expect(redo).toBeDisabled()
  await box.getByText('Vazgeç').click()
  await release(page)
  await expect(redo).toBeEnabled()
  await box.getByLabel('Haftalık tekrar üst sınırı').selectOption('3')
  await expect(redo).toHaveCount(0)
  await box.getByLabel(/Kurgusal hedefleri/).check()
  await box.getByText('Haftayı oluştur').click()
  await expect(box.getByText(/Son yenilemeyi karşılaştır/)).toHaveCount(0)
})

test('weekly alternatives preview changes without applying, then pick, undo and redo',async ({page})=>{
  await page.setViewportSize({width:900,height:720})
  await nav(page,'Menü editörü')
  await prepareWeek(page)
  const box=panel(page)
  const options=box.getByRole('region',{name:'Gün alternatifleri'})
  const initial=box.locator('.generator-results')
  await box.getByText('Bu günün alternatiflerini incele').click()
  await expect(options).toContainText('2027-01-07 · 2 uygun alternatif')
  await expect(options).toContainText('Komşu günde tekrar · 1')
  await expect(options).toContainText('Haftalık tekrar sınırı · 2')
  await expect(options).toContainText('Ürün 8 · FDC 8 · 58 g')
  await options.getByText('2. seçenek · 1.701,25 kcal').click()
  await expect(options).toContainText('Ürün 7 · FDC 7 · 57 g')
  await expect(options).toContainText('Fark -48,75 kcal')
  await expect(initial).toContainText('Ürün 6 · 56 g')
  await expect.poll(()=>page.evaluate(()=>document.body.scrollWidth)).toBe(900)
  await options.getByText('Bu seçeneği haftaya al').click()
  await expect(options).toHaveCount(0)
  await expect(initial).toContainText('Ürün 7 · 57 g')
  await box.getByText('Son yenilemeyi geri al').click()
  await expect(initial).toContainText('Ürün 6 · 56 g')
  await box.getByText('Yenilemeyi yinele').click()
  await expect(initial).toContainText('Ürün 7 · 57 g')
  await expect(page.getByLabel('Net gram')).toHaveCount(0)
  const calls=await page.evaluate(()=>(window as any).generatorTest.calls.filter((p:any)=>p.action.startsWith('menu_week')))
  expect(calls.map((p:any)=>p.action)).toEqual(['menu_week','menu_week_options','menu_week_pick'])
  expect(calls[2]).toMatchObject({index:6,selection:[0,1,2,3,4,5,6],token:'first',option:'option7'})
})

test('a blocked day explains all dates, previews a two-day exchange, then supports undo and redo',async ({page})=>{
  await page.setViewportSize({width:900,height:720})
  await nav(page,'Menü editörü')
  await page.evaluate(()=>{(window as any).generatorTest.swap=true})
  await prepareWeek(page)
  const box=panel(page)
  const current=box.locator('.generator-results')
  const options=box.getByRole('region',{name:'Gün alternatifleri'})
  await box.getByRole('button',{name:/2027-01-06 · .*kcal/}).click()
  await box.getByLabel('Bu günü sabit tut').check()
  await box.getByRole('button',{name:/2027-01-07 · .*kcal/}).click()
  await box.getByText('Bu günün alternatiflerini incele').click()
  await expect(options).toContainText('0 uygun alternatif')
  await options.getByText(/Hangi günler engel/).click()
  const blocked=options.getByRole('table',{name:'Tek gün değişimini engelleyen tarihler'})
  await expect(blocked).toContainText('Çorba · Tarif 3 v4 · 125 g')
  await expect(blocked).toContainText('Sabit günle değişim yapılamaz.')
  await blocked.getByText('Örnekte değişenler').first().click()
  await expect(blocked.getByText(/Öğle · 1. satır · Ürün 0/)).toBeVisible()
  for (const reason of ['Aynı günlük içerik','Art arda tekrar','Tekrar sınırı dolu'])
    await expect(blocked).toContainText(reason+' · 2027-01-06 (sabit)')
  await expect(options.getByText('Bu seçeneği haftaya al')).toHaveCount(0)
  await options.getByText('2. seçenek · 2027-01-03').click()
  await expect(options).toContainText('2027-01-07 · Günlük sıra 3')
  await expect(options).toContainText('2027-01-03 · Günlük sıra 7')
  await expect(options).toContainText('Haftalık net malzeme miktarları aynı kalıyor.')
  await options.getByText('Haftalık maliyetleri karşılaştır').click()
  await expect(options.getByText('Maliyet değişmiyor.')).toHaveCount(2)
  await expect(current).toContainText('Ürün 6 · 56 g')
  await expect.poll(()=>page.evaluate(()=>document.body.scrollWidth)).toBe(900)
  await options.getByText('İki günü haftada değiştir').click()
  await expect(options).toHaveCount(0)
  await expect(current).toContainText('Ürün 2 · 52 g')
  await expect(box.getByText('Son yenilemeyi karşılaştır · 2 gün')).toBeVisible()
  const pick=await page.evaluate(()=>(window as any).generatorTest.calls.find((p:any)=>p.action==='menu_week_pick'))
  expect(pick).toMatchObject({option:'swap2',swapDate:'2027-01-03',index:6,heldDates:['2027-01-06'],token:'first'})
  await box.getByText('Son yenilemeyi geri al').click()
  await expect(current).toContainText('Ürün 6 · 56 g')
  await box.getByText('Yenilemeyi yinele').click()
  await box.getByRole('button',{name:/2027-01-03 · .*kcal/}).click()
  await expect(current).toContainText('Ürün 6 · 56 g')
  await box.getByLabel('Bu günü sabit tut').check()
  await expect(box.getByText('Son yenilemeyi geri al')).toBeDisabled()
})

test('weekly alternatives clear on date, pin, cancellation, or target change and explain an empty set',async ({page})=>{
  await nav(page,'Menü editörü')
  await prepareWeek(page)
  const box=panel(page)
  const options=box.getByRole('region',{name:'Gün alternatifleri'})
  const open=box.getByText('Bu günün alternatiflerini incele')
  const hold=box.getByLabel('Bu günü sabit tut')
  await open.click()
  await expect(options).toBeVisible()
  await hold.check()
  await expect(options).toHaveCount(0)
  await expect(open).toBeDisabled()
  await hold.uncheck()
  await open.click()
  await box.getByRole('button',{name:/2027-01-06/}).click()
  await expect(options).toHaveCount(0)
  await pause(page,'menu_week_options')
  await open.click()
  await expect(hold).toBeDisabled()
  await box.getByText('Vazgeç').click()
  await release(page)
  await expect(options).toHaveCount(0)
  await pause(page,'')
  await page.evaluate(()=>{(window as any).generatorTest.noChange=true})
  await open.click()
  await expect(options).toContainText('Hafta değişmedi.')
  await expect(options.getByText('Bu seçeneği haftaya al')).toHaveCount(0)
  await options.getByText('Seçenekleri kapat').click()
  await expect(box.getByText('Seçilen günü uygula')).toBeEnabled()
  await open.click()
  await box.getByLabel('Protein önceliği').selectOption('1')
  await expect(options).toHaveCount(0)
  await expect(box.getByText('Haftayı oluştur')).toBeDisabled()
})

test('weekly preview renews one day, applies its date and undoes without saving',async ({page})=>{
  await page.setViewportSize({width:900,height:720})
  await nav(page,'Kayıtlar')
  await page.getByRole('button',{name:/Vaka A/}).click()
  await nav(page,'Menü editörü')
  const day=page.getByLabel('Plan tarihi')
  await day.fill('2026-12-30')
  const box=panel(page)
  await prepareWeek(page)
  await expect(box.getByLabel('Tekrar denetimi')).toHaveValue('2')
  await box.getByText(/Haftalık alışveriş listesi/).click()
  await expect(box.getByText('Armut · 56,00 g')).toBeVisible()
  await box.getByText('Yalnız bu günü yenile').click()
  await box.getByText('Armut · 57,00 g').click()
  await expect(box.getByText(/Öğle · 1. satır · Tarif 1 v2 · 57 g/)).toBeVisible()
  await expect.poll(()=>page.evaluate(()=>document.body.scrollWidth)).toBe(900)
  await expect(day).toHaveValue('2026-12-30')
  page.once('dialog',d=>d.dismiss())
  await box.getByRole('button',{name:'Seçilen günü uygula'}).click()
  await expect(page.getByLabel('Net gram')).toHaveCount(0)
  page.once('dialog',d=>d.accept())
  await box.getByRole('button',{name:'Seçilen günü uygula'}).click()
  await expect(day).toHaveValue('2027-01-07')
  await expect(page.getByLabel('Net gram').first()).toHaveValue('57')
  await page.keyboard.press('Control+z')
  await expect(day).toHaveValue('2026-12-30')
  await expect(page.getByLabel('Net gram')).toHaveCount(0)
  await page.keyboard.press('Control+y')
  await expect(day).toHaveValue('2027-01-07')
  await expect(page.getByLabel('Net gram')).toHaveCount(3)
  const calls=await page.evaluate(()=>(window as any).generatorTest.calls)
  expect(calls.find((p:any)=>p.action==='menu_week_renew')).toMatchObject({index:6,date:'2027-01-01',token:'first'})
  expect(calls.some((p:any)=>p.action==='plan_save')).toBe(false)
})

test('cancelling group renewal preserves the week and ignores the late response',async ({page})=>{
  await nav(page,'Menü editörü')
  await prepareWeek(page)
  const box=panel(page)
  const hold=box.getByLabel('Bu günü sabit tut')
  await hold.check()
  await box.getByRole('button',{name:/2027-01-01/}).click()
  await box.getByText(/Haftalık alışveriş listesi/).click()
  await pause(page,'menu_week_rotate')
  await box.getByText('Serbest günleri yenile (6)').click()
  await box.getByText('Vazgeç').click()
  await release(page)
  await expect(box.getByText('Ürün 0 · 50 g').first()).toBeVisible()
  await expect(box.getByText('Armut · 56,00 g')).toBeVisible()
  await expect(box.getByLabel(/Kurgusal hedefleri/)).toBeChecked()
  await box.getByRole('button',{name:/2027-01-07/}).click()
  await expect(hold).toBeChecked()
  await expect(box.getByText('Yalnız bu günü yenile')).toBeDisabled()
  await pause(page,'')
  await box.getByText('Serbest günleri yenile (6)').click()
  await expect(box.getByText('6 gün yenilendi.')).toBeVisible()
  const retries=await page.evaluate(()=>(window as any).generatorTest.calls.filter((p:any)=>p.action==='menu_week_rotate'))
  expect(retries[1]).toMatchObject({token:'first',selection:[0,1,2,3,4,5,6],heldDates:['2027-01-07']})
})

test('a changed week invalidates consent and discards late renewal',async ({page})=>{
  await nav(page,'Menü editörü')
  await prepareWeek(page)
  await expect(panel(page).getByText('Yedi günü kaydet')).toHaveCount(0)
  await pause(page,'menu_week_renew')
  const box=panel(page)
  await box.getByText('Yalnız bu günü yenile').click()
  await box.getByText('Vazgeç').click()
  await expect(box.getByText('Ürün 6 · 56 g').first()).toBeVisible()
  await box.getByLabel('Hafta başlangıcı').fill('2027-01-02')
  await release(page)
  await expect(box.getByText('Seçilen günü uygula')).toHaveCount(0)
  await expect(box.getByText('Haftayı oluştur')).toBeDisabled()
  await expect(page.getByLabel('Net gram')).toHaveCount(0)
})

test('week save requires consent, locks navigation and reopens the selected snapshot',async ({page})=>{
  await page.setViewportSize({width:900,height:720})
  await nav(page,'Kayıtlar')
  await page.getByRole('button',{name:/Vaka A/}).click()
  await nav(page,'Menü editörü')
  await prepareWeek(page)
  const box=panel(page)
  const save=box.getByRole('button',{name:'Yedi günü kaydet'})
  await box.getByLabel('Hafta başlığı').fill('  ')
  await expect(save).toBeDisabled()
  await box.getByLabel('Hafta başlığı').fill('Ders haftası')
  page.once('dialog',d=>d.dismiss())
  await save.click()
  await expect(save).toBeEnabled()
  await pause(page,'menu_week_save')
  page.once('dialog',d=>d.accept())
  await save.click()
  await expect(page.locator('aside').getByText('Kayıtlar')).toBeDisabled()
  await expect(box.getByText('Vazgeç')).toHaveCount(0)
  await expect(page.getByLabel('Plan tarihi')).toBeDisabled()
  await release(page)
  await expect(box.getByText(/Yedi gün kaydedildi/)).toBeVisible()
  await expect(save).toBeDisabled()
  await expect(page.getByLabel('Net gram')).toHaveCount(0)
  const writes=await page.evaluate(()=>(window as any).generatorTest.calls.filter((r:any)=>r.action==='menu_week_save'))
  expect(writes).toHaveLength(1)
  expect(writes[0]).toMatchObject({client:'A',case:'v1',title:'Ders haftası',selection:[0,1,2,3,4,5,6]})
  await box.getByRole('button',{name:'Önizlemeyi kapat',exact:true}).click()
  await page.getByLabel('Arşiv görünümü').selectOption('week')
  const weeks=page.getByLabel('Kayıtlı haftalar')
  await expect(weeks.locator('option')).toHaveCount(2)
  await weeks.selectOption('d0')
  await page.getByText('2027-01-04 · 1.700 kcal',{exact:true}).click()
  await expect(page.getByText('Ürün 3 · 53 g').first()).toBeVisible()
  await page.getByText(/Haftalık alışveriş listesi/).click()
  await expect(page.getByText('Armut · 56,00 g')).toBeVisible()
  await expect.poll(()=>page.evaluate(()=>document.body.scrollWidth)).toBe(900)
  const open=page.getByRole('button',{name:'2027-01-04 gününü aç'})
  page.once('dialog',d=>d.dismiss())
  await open.click()
  await expect(page.getByLabel('Net gram')).toHaveCount(0)
  page.once('dialog',d=>d.accept())
  await open.click()
  await expect(page.getByLabel('Plan tarihi')).toHaveValue('2027-01-04')
  await expect(page.getByLabel('Net gram').first()).toHaveValue('53')
})

async function enterPurchase(page:Page) {
  await page.getByText(/Haftalık alışveriş listesi/).click()
  await page.getByText('Armut · 56,00 g').click()
  await page.getByText('Satın alma hesabı',{exact:true}).click()
  await page.getByLabel('Çiğ örnek (g)').fill('100,0')
  await page.getByLabel('Hazır net (g)').fill('80')
  const calculate=page.getByRole('button',{name:'Alım miktarını hesapla'})
  await expect(calculate).toBeDisabled()
  await page.getByLabel('Ölçüm dayanağı').fill('Kurgusal tartım')
  return calculate
}

test('purchase uses reviewed week, clears edited values and ignores late results after renewal',async ({page})=>{
  await page.setViewportSize({width:900,height:720})
  await nav(page,'Menü editörü')
  await prepareWeek(page)
  const calculate=await enterPurchase(page)
  await calculate.click()
  await expect(page.getByText('Çiğ alım · 70,00 g')).toBeVisible()
  await expect(page.getByText('Paket gramı belirtilmedi.')).toBeVisible()
  const input=await page.evaluate(()=>(window as any).generatorTest.calls.find((p:any)=>p.action==='menu_week_purchase'))
  expect(input).toMatchObject({token:'first',selection:[0,1,2,3,4,5,6],scenario:{mainMeal:2,reviewed:true}})
  expect(input.basis).toEqual({fdc:'7',source:'Örnek',net:'80',raw:'100,0',package:'',evidence:'Kurgusal tartım'})
  await page.getByLabel('Hazır net (g)').fill('0')
  await expect(page.getByText('Çiğ alım · 70,00 g')).toHaveCount(0)
  await calculate.click()
  await expect(panel(page).getByRole('alert')).toContainText('pozitif')
  await page.getByLabel('Hazır net (g)').fill('80')
  await page.getByLabel('Paket (g, isteğe bağlı)').fill('50')
  await calculate.click()
  await expect(page.getByText('2 paket × 50 g')).toBeVisible()
  await expect.poll(()=>page.evaluate(()=>document.body.scrollWidth)).toBe(900)
  await page.getByText('Ölçümü temizle').click()
  await expect(page.getByLabel('Ölçüm dayanağı')).toHaveValue('')
  await expect(page.getByText('2 paket × 50 g')).toHaveCount(0)
  await page.getByLabel('Çiğ örnek (g)').fill('100')
  await page.getByLabel('Hazır net (g)').fill('80')
  await page.getByLabel('Ölçüm dayanağı').fill('Deneme')
  await pause(page,'menu_week_purchase')
  await calculate.click()
  await page.getByText('Yalnız bu günü yenile').click()
  await expect(page.getByText('Armut · 57,00 g')).toBeVisible()
  await release(page)
  await expect(page.getByText('Çiğ alım · 70,00 g')).toHaveCount(0)
  await expect(page.getByLabel('Ölçüm dayanağı')).toHaveValue('')
  await expect(page.getByLabel('Net gram')).toHaveCount(0)
})

test('day options compare projected purchases before choosing and reset measurements with the week',async ({page})=>{
  await page.setViewportSize({width:900,height:720})
  await nav(page,'Menü editörü')
  await prepareWeek(page)
  const calculate=await enterPurchase(page)
  const box=panel(page)
  const open=box.getByText('Bu günün alternatiflerini incele')
  const options=box.getByRole('region',{name:'Gün alternatifleri'})
  const table=options.getByRole('table',{name:'Haftalık malzeme farkları'})
  const price=box.getByLabel('Paket fiyatı (TL)')
  await box.getByLabel('Paket (g, isteğe bağlı)').fill('35')
  await box.getByLabel('Paket fiyatı ekle').check()
  await price.fill('0')
  await box.getByLabel('Fiyat tarihi').fill('2027-01-01')
  await box.getByLabel('Bölge').fill('Ankara')
  await box.getByLabel('Fiyat kaynağı').fill('Örnek etiket')
  await calculate.click()
  await expect(box.getByText('Haftalık toplam · 0,00 TL')).toBeVisible()
  await open.click()
  await options.getByText(/Haftalık alışverişe etkisi/).click()
  await expect(table).toContainText('≈0,33 g (tam 1/3 g)')
  await expect(table).toContainText('Listede yok')
  await expect(options.getByText(/Maliyet farkı bilinmiyor/)).toBeVisible()
  await options.getByText(/2\. seçenek/).click()
  await expect(options.getByText(/toplam etkisi · Maliyet değişmiyor/)).toBeVisible()
  await price.fill('12,05')
  await expect(options).toHaveCount(0)
  await calculate.click()
  await expect(box.getByText('Haftalık toplam · 24,10 TL')).toBeVisible()
  await open.click()
  await options.getByText(/2\. seçenek/).click()
  await options.getByText(/Haftalık alışverişe etkisi/).click()
  await expect(table).toContainText('2 paket')
  await expect(table).toContainText('3 paket')
  await expect(table).toContainText('71,25 g (tam 285/4 g)')
  await expect(options.getByText(/toplam etkisi · 12,05 TL artış/)).toBeVisible()
  await expect(box.getByText('Haftalık toplam · 24,10 TL')).toBeVisible()
  await expect.poll(()=>page.evaluate(()=>document.body.scrollWidth)).toBe(900)
  await options.getByText('Bu seçeneği haftaya al').click()
  await expect(box.getByText('Armut · 57,00 g')).toBeVisible()
  await expect(box.getByText(/Haftalık maliyet bilinmiyor/)).toBeVisible()
  await box.getByText('Son yenilemeyi geri al').click()
  await open.click()
  await expect(options).toBeVisible()
  const calls=await page.evaluate(()=>(window as any).generatorTest.calls.filter((p:any)=>p.bases))
  expect(calls.map((p:any)=>p.action)).toEqual(['menu_week_options','menu_week_options','menu_week_pick','menu_week_options'])
  expect(calls[1].bases).toEqual(calls[2].bases)
  expect(calls[2].bases[0].price.amount).toBe('12,05')
  expect(calls[3].bases).toEqual([])
})

test('projected week costs compare the same local budget without changing the week or asking Python again',async ({page})=>{
  await page.setViewportSize({width:900,height:720})
  await nav(page,'Menü editörü')
  await prepareWeek(page)
  const calculate=await enterPurchase(page)
  const box=panel(page)
  await box.getByLabel('Paket (g, isteğe bağlı)').fill('35')
  await box.getByLabel('Paket fiyatı ekle').check()
  await box.getByLabel('Paket fiyatı (TL)').fill('12,05')
  await box.getByLabel('Fiyat tarihi').fill('2027-01-01')
  await box.getByLabel('Bölge').fill('Ankara')
  await box.getByLabel('Fiyat kaynağı').fill('Deneme')
  await calculate.click()
  await expect(box.getByText('Haftalık toplam · 24,10 TL')).toBeVisible()
  await box.getByText(/Haftalık alışveriş listesi/).click()
  const open=box.getByText('Bu günün alternatiflerini incele')
  await open.click()
  const options=box.getByRole('region',{name:'Gün alternatifleri'})
  await options.getByText('Haftalık maliyetleri karşılaştır').click()
  const table=options.getByRole('table',{name:'Yedi günlük maliyet ve bütçe'})
  const rows=table.locator('tbody tr')
  await expect(rows).toHaveCount(3)
  await expect(rows.first()).toContainText('24,10 TL')
  await expect(rows.nth(1)).toContainText('24,10 TL ara toplam')
  await expect(rows.last()).toContainText('36,15 TL')
  await options.getByRole('button',{name:'Bütçe gir',exact:true}).click()
  const limit=box.getByLabel('Haftalık bütçe (TL, isteğe bağlı)')
  await expect(limit).toBeFocused()
  await limit.fill('24,10')
  await expect(rows.first()).toContainText('Toplam bütçeye eşit.')
  await expect(rows.nth(1)).toContainText('uygunluk doğrulanamadı')
  await expect(rows.last()).toContainText('Bütçe 12,05 TL aşıldı.')
  await limit.fill('24,09')
  await expect(rows.nth(1)).toContainText('Bütçe en az 0,01 TL aşıldı.')
  await limit.fill('24,091')
  await expect(options.getByText(/Bütçe geçersiz/)).toBeVisible()
  await expect(table.getByText('Bütçe durumu')).toHaveCount(0)
  await limit.fill('36,16')
  await expect(rows.last()).toContainText('Kalan bütçe · 0,01 TL')
  await rows.last().getByRole('button').click()
  await expect(options.getByRole('button',{name:/2. seçenek ·/})).toHaveAttribute('aria-pressed','true')
  await expect(box.locator('.generator-results')).toContainText('Ürün 6 · 56 g')
  await expect.poll(()=>page.evaluate(()=>document.body.scrollWidth)).toBe(900)
  await options.getByText('Bu seçeneği haftaya al').click()
  await box.getByText('Son yenilemeyi geri al').click()
  await open.click()
  await options.getByText('Haftalık maliyetleri karşılaştır').click()
  await expect(options.getByText('Haftalık bütçe girilmedi.')).toBeVisible()
  await expect(rows.first()).toContainText('Tutar bilinmiyor')
  const requests=await page.evaluate(()=>(window as any).generatorTest.calls.filter((p:any)=>p.action.startsWith('menu_week')))
  expect(requests.filter((p:any)=>p.action==='menu_week_options')).toHaveLength(2)
  expect(JSON.stringify(requests)).not.toContain('36,16')
  expect(JSON.stringify(requests)).not.toContain('budget')
})

test('missing prices open the correct preparation and keep new products separate',async ({page})=>{
  await nav(page,'Menü editörü')
  await page.evaluate(()=>{(window as any).generatorTest.pricing=true})
  await prepareWeek(page)
  const box=panel(page)
  await box.getByText('Bu günün alternatiflerini incele').click()
  const options=box.getByRole('region',{name:'Gün alternatifleri'})
  await options.getByText('Haftalık maliyetleri karşılaştır').click()
  await options.getByText('Eksik fiyatları incele · 3 malzeme').click()
  await expect(options.getByText('Seçenek için hesapla')).toBeVisible()
  await expect(options.getByText('Hesaba git')).toHaveCount(2)
  const row=box.locator('details.py-2').filter({hasText:'FDC 7 · B'})
  const go=options.getByText('Hesaba git').last()
  await go.click()
  await expect(row.getByLabel('Çiğ örnek (g)')).toBeFocused()
  await row.getByLabel('Çiğ örnek (g)').fill('100')
  await box.getByText(/Haftalık alışveriş listesi/).click()
  await go.click()
  await expect(row.getByLabel('Hazır net (g)')).toBeFocused()
  await expect(row.getByLabel('Çiğ örnek (g)')).toHaveValue('100')
  await expect(box.locator('details.py-2').first().getByLabel('Çiğ örnek (g)')).toBeHidden()
  await options.getByRole('button',{name:/2. seçenek ·/}).click()
  await expect(options.getByText('Eksik fiyatları incele · 2 malzeme')).toBeVisible()
  await expect(options.getByText('Seçenek için hesapla')).toHaveCount(0)
})

async function openOptionPurchase(page:Page) {
  const box=panel(page)
  await box.getByText('Bu günün alternatiflerini incele').click()
  const options=box.getByRole('region',{name:'Gün alternatifleri'})
  await options.getByText('Haftalık maliyetleri karşılaştır').click()
  await options.getByText(/Eksik fiyatları incele/).click()
  await options.getByText('Seçenek için hesapla').click()
  await expect(options.getByText('Bu seçeneği haftaya al')).toBeDisabled()
  await options.getByLabel('Çiğ örnek (g)').fill('100')
  await options.getByLabel('Hazır net (g)').fill('80')
  await options.getByLabel('Paket (g, isteğe bağlı)').fill('0,416')
  await options.getByLabel('Ölçüm dayanağı').fill('Yeni ürün ölçümü')
  return options
}

test('an option-only purchase sets a conservative package limit and updates the pick without changing the week',async ({page})=>{
  await page.setViewportSize({width:900,height:720})
  await nav(page,'Menü editörü')
  await prepareWeek(page)
  const box=panel(page)
  const calculate=await enterPurchase(page)
  const budget=box.getByLabel('Haftalık bütçe (TL, isteğe bağlı)')
  await budget.fill('48,21')
  await box.getByLabel('Paket (g, isteğe bağlı)').fill('35')
  await box.getByLabel('Paket fiyatı ekle').check()
  await box.getByLabel('Paket fiyatı (TL)').fill('12,05')
  await box.getByLabel('Fiyat tarihi').fill('2027-01-01')
  await box.getByLabel('Bölge').fill('Ankara')
  await box.getByLabel('Fiyat kaynağı').fill('Deneme')
  await calculate.click()
  await expect(box.getByText('Haftalık toplam · 24,10 TL')).toBeVisible()
  const options=await openOptionPurchase(page)
  const update=options.getByText('Karşılaştırmayı güncelle')
  const rows=options.getByRole('table',{name:'Yedi günlük maliyet ve bütçe'}).locator('tbody tr')
  const projected=rows.nth(1)
  await options.getByLabel('Hazır net (g)').fill('0')
  await update.click()
  await expect(options.getByRole('alert')).toContainText('Gramlar pozitif')
  await expect(options.getByLabel('Ölçüm dayanağı')).toHaveValue('Yeni ürün ölçümü')
  await options.getByLabel('Hazır net (g)').fill('80')
  await update.click()
  await expect(projected).toContainText('uygunluk doğrulanamadı')
  await expect(projected).toContainText('2 paket için paket başına en çok 12,05 TL')
  await budget.fill('24,10')
  await expect(projected).toContainText('paket başına en çok 0,00 TL')
  await budget.fill('24,09')
  await expect(projected).not.toContainText('paket başına')
  await budget.fill('48,21')
  await options.getByText('Seçenek hesabını düzenle').click()
  await options.getByLabel('Paket fiyatı ekle').check()
  await expect(update).toBeDisabled()
  await options.getByLabel('Paket fiyatı (TL)').fill('12,05')
  await options.getByLabel('Fiyat tarihi').fill('2027-01-02')
  await options.getByLabel('Bölge').fill('Ankara')
  await options.getByLabel('Fiyat kaynağı').fill('Yeni etiket')
  await update.click()
  await expect(projected).toContainText('48,20 TL')
  await expect(projected).toContainText('Kalan bütçe · 0,01 TL')
  await expect(projected).toContainText('24,10 TL artış')
  await expect(rows.first()).toContainText('24,10 TL')
  await expect(rows.last()).toContainText('36,15 TL')
  await expect(options.getByText(/Eksik fiyatları incele/)).toHaveCount(0)
  await expect(box.getByText('Haftalık toplam · 24,10 TL')).toBeVisible()
  await expect.poll(()=>page.evaluate(()=>document.body.scrollWidth)).toBe(900)
  await rows.last().getByRole('button').click()
  await expect(options.getByText('Seçenek hesabını düzenle')).toHaveCount(0)
  await projected.getByRole('button').click()
  await options.getByText('Bu seçeneği haftaya al').click()
  await expect(box.locator('.generator-results')).toContainText('Ürün 8 · 58 g')
  await expect(budget).toHaveValue('')
  const pick=await page.evaluate(()=>(window as any).generatorTest.calls.find((p:any)=>p.action==='menu_week_pick'))
  expect(pick.option).toBe('priced8')
  expect(pick.bases.map((b:any)=>b.fdc)).toEqual(['7'])
  expect(pick.extraBases).toEqual([{fdc:'8',source:'Örnek',net:'80',raw:'100',package:'0,416',evidence:'Yeni ürün ölçümü',
    price:{amount:'12,05',date:'2027-01-02',currency:'TRY',region:'Ankara',source:'Yeni etiket'}}])
})

test('option measurements can be removed and cancelled requests cannot restore them',async ({page})=>{
  await nav(page,'Menü editörü')
  await prepareWeek(page)
  const box=panel(page)
  const options=await openOptionPurchase(page)
  const update=options.getByText('Karşılaştırmayı güncelle')
  const edit=options.getByText('Seçenek hesabını düzenle')
  await update.click()
  await options.getByRole('button',{name:'Bütçe gir',exact:true}).click()
  await box.getByLabel('Haftalık bütçe (TL, isteğe bağlı)').fill('50')
  await expect(options).not.toContainText('paket başına')
  await edit.click()
  await options.getByText('Seçenek hesabını kaldır').click()
  await expect(edit).toHaveCount(0)
  await options.getByText('Seçenek için hesapla').click()
  await expect(options.getByLabel('Çiğ örnek (g)')).toHaveValue('')
  await options.getByLabel('Çiğ örnek (g)').fill('1')
  await options.getByLabel('Hazır net (g)').fill('1')
  await options.getByLabel('Ölçüm dayanağı').fill('Geç yanıt')
  await pause(page,'menu_week_options')
  await update.click()
  await box.getByText('Vazgeç').click()
  await options.getByText('Düzenlemeyi iptal et').click()
  await release(page)
  await expect(edit).toHaveCount(0)
  await expect(options.getByText('Bu seçeneği haftaya al')).toBeEnabled()
  await expect(options.getByText('Seçenek için hesapla')).toBeVisible()
})

test('stale catalog during repricing invalidates the entire weekly preview',async ({page})=>{
  await nav(page,'Menü editörü')
  await prepareWeek(page)
  const options=await openOptionPurchase(page)
  await page.evaluate(()=>{(window as any).generatorTest.stale=true})
  await options.getByText('Karşılaştırmayı güncelle').click()
  await expect(panel(page).getByRole('alert')).toContainText('katalog değişti')
  await expect(options).toHaveCount(0)
  await expect(panel(page).getByText('Haftayı oluştur')).toBeDisabled()
})

test('late purchase completion invalidates the open shopping projection',async ({page})=>{
  await nav(page,'Menü editörü')
  await prepareWeek(page)
  const calculate=await enterPurchase(page)
  await pause(page,'menu_week_purchase')
  await calculate.click()
  const box=panel(page)
  const options=box.getByRole('region',{name:'Gün alternatifleri'})
  await box.getByText('Bu günün alternatiflerini incele').click()
  await expect(options).toBeVisible()
  await release(page)
  await expect(box.getByText('Çiğ alım · 70,00 g')).toBeVisible()
  await expect(options).toHaveCount(0)
  await expect(box.getByText('Seçilen günü uygula')).toBeEnabled()
})

test('weekly budget validates exact TL amounts, keeps zero distinct from blank and is local',async ({page})=>{
  await nav(page,'Menü editörü')
  await prepareWeek(page)
  const calculate=await enterPurchase(page)
  const budget=page.getByLabel('Haftalık bütçe (TL, isteğe bağlı)')
  await expect(budget).toHaveValue('')
  await expect(page.getByText(/Haftalık bütçe ·/)).toHaveCount(0)
  await budget.fill('0')
  await expect(page.getByText(/Haftalık bütçe · 0,00 TL/)).toBeVisible()
  await expect(page.getByText(/bütçeye uygunluk doğrulanamadı/)).toBeVisible()
  await page.getByLabel('Paket (g, isteğe bağlı)').fill('50')
  await page.getByLabel('Paket fiyatı ekle').check()
  await page.getByLabel('Paket fiyatı (TL)').fill('0')
  await page.getByLabel('Fiyat tarihi').fill('2026-12-31')
  await page.getByLabel('Bölge').fill('Ankara')
  await page.getByLabel('Fiyat kaynağı').fill('Kurgusal örnek')
  await calculate.click()
  await expect(page.getByText('Toplam bütçeye eşit.')).toBeVisible()
  for (const value of ['-1','0,001','1.000,50','1e3','1.','1000000000',' ']) {
    await budget.fill(value)
    await expect(budget).toHaveAttribute('aria-invalid','true')
    await expect(page.getByText(/Bütçe geçersiz/)).toBeVisible()
    await expect(page.getByText(/Haftalık bütçe ·/)).toHaveCount(0)
    await expect(page.getByText('Haftalık toplam · 0,00 TL')).toBeVisible()
  }
  await budget.fill('999999999.99')
  await expect(page.getByText('Kalan bütçe · 999.999.999,99 TL')).toBeVisible()
  await page.getByRole('button',{name:'Bütçeyi temizle'}).click()
  await expect(budget).toHaveValue('')
  await expect(page.getByText(/Kalan bütçe/)).toHaveCount(0)
  await expect(page.getByText('Haftalık toplam · 0,00 TL')).toBeVisible()
  const requests=await page.evaluate(()=>(window as any).generatorTest.calls.filter((p:any)=>p.action==='menu_week_purchase'))
  expect(requests).toHaveLength(1)
  expect(JSON.stringify(requests)).not.toContain('budget')
})

test('weekly price distinguishes missing and zero, separates preparations and clears on renewal',async ({page})=>{
  await page.setViewportSize({width:900,height:720})
  await nav(page,'Menü editörü')
  await page.evaluate(()=>{(window as any).generatorTest.pricing=true})
  await prepareWeek(page)
  await page.getByText(/Haftalık alışveriş listesi/).click()
  await expect(page.getByText(/Haftalık maliyet bilinmiyor/)).toBeVisible()
  const budget=page.getByLabel('Haftalık bütçe (TL, isteğe bağlı)')
  await budget.fill('24,1')
  const rows=page.locator('details.py-2').filter({hasText:'FDC 7 ·'})
  for (const [i,amount] of ['12,05','0'].entries()) {
    const row=rows.nth(i)
    await row.getByText('Armut · 56,00 g').click()
    await row.getByText('Satın alma hesabı').click()
    await row.getByLabel('Çiğ örnek (g)').fill('100')
    await row.getByLabel('Hazır net (g)').fill('80')
    await row.getByLabel('Ölçüm dayanağı').fill('Örnek')
    await row.getByLabel('Paket fiyatı ekle').check()
    const button=row.getByRole('button',{name:'Alım miktarını hesapla'})
    await row.getByLabel('Paket fiyatı (TL)').fill(amount)
    await row.getByLabel('Fiyat tarihi').fill('2026-12-31')
    await row.getByLabel('Bölge').fill('İzmir')
    await expect(button).toBeDisabled()
    await row.getByLabel('Fiyat kaynağı').fill('Kurgusal etiket')
    await expect(button).toBeDisabled()
    await row.getByLabel('Paket (g, isteğe bağlı)').fill('50')
    await button.click()
    await expect(row.getByText('Fiyat · İzmir · 2026-12-31 · Kurgusal etiket')).toBeVisible()
    if (!i) {
      await expect(page.getByText('Bilinen ara toplam · 24,10 TL')).toBeVisible()
      await expect(page.getByText(/1 malzemenin fiyatı eksik/)).toBeVisible()
      await expect(rows.last().locator('summary').first()).toContainText('Fiyat eksik')
      await expect(page.getByText(/bütçeye uygunluk doğrulanamadı/)).toBeVisible()
      await budget.fill('24,09')
      await expect(page.getByText('Bütçe en az 0,01 TL aşıldı.')).toBeVisible()
      await budget.fill('24.11')
      await expect(page.getByText(/bütçeye uygunluk doğrulanamadı/)).toBeVisible()
      await expect(page.getByText(/Kalan bütçe/)).toHaveCount(0)
    }
  }
  await expect(page.getByText('Haftalık toplam · 24,10 TL')).toBeVisible()
  await expect(page.getByText('Kalan bütçe · 0,01 TL')).toBeVisible()
  await expect(page.getByText(/Fiyat eksik/)).toHaveCount(0)
  await expect(page.getByText('2 × 0,00 TL = 0,00 TL')).toBeVisible()
  await rows.last().getByLabel('Paket fiyatı (TL)').fill('0,01')
  await expect(page.getByText('Bilinen ara toplam · 24,10 TL')).toBeVisible()
  await expect(page.getByText(/Kalan bütçe/)).toHaveCount(0)
  await rows.last().getByText('Alım miktarını hesapla').click()
  await expect(page.getByText('Haftalık toplam · 24,12 TL')).toBeVisible()
  await expect(page.getByText('Bütçe 0,01 TL aşıldı.')).toBeVisible()
  await budget.fill('24,12')
  await expect(page.getByText('Toplam bütçeye eşit.')).toBeVisible()
  const request=await page.evaluate(()=>(window as any).generatorTest.calls.find((p:any)=>p.action==='menu_week_purchase'))
  expect(request.basis.price).toEqual({amount:'12,05',currency:'TRY',date:'2026-12-31',region:'İzmir',source:'Kurgusal etiket'})
  expect(await page.evaluate(()=>document.body.scrollWidth)).toBe(900)
  await page.getByText('Yalnız bu günü yenile').click()
  await expect(page.getByText(/Haftalık maliyet bilinmiyor/)).toBeVisible()
  await expect(page.getByLabel('Paket fiyatı (TL)')).toHaveCount(0)
  await expect(budget).toHaveValue('')
})

test('archive prints the measured purchase only in shopping and drops it after editing',async ({page})=>{
  await nav(page,'Kayıtlar')
  await page.getByRole('button',{name:/Vaka A/}).click()
  await nav(page,'Menü editörü')
  await prepareWeek(page)
  page.once('dialog',d=>d.accept())
  await panel(page).getByText('Yedi günü kaydet').click()
  await expect(panel(page).getByText(/Yedi gün kaydedildi/)).toBeVisible()
  await panel(page).getByText('Önizlemeyi kapat',{exact:true}).click()
  await page.getByLabel('Arşiv görünümü').selectOption('week')
  await page.getByLabel('Kayıtlı haftalar').selectOption('d0')
  const calculate=await enterPurchase(page)
  await page.getByLabel('Paket (g, isteğe bağlı)').fill('50')
  await page.getByLabel('Paket fiyatı ekle').check()
  await expect(page.getByLabel('Paket fiyatı ekle')).toHaveCSS('width','18px')
  await page.getByLabel('Paket fiyatı (TL)').fill('12,05')
  await page.getByLabel('Fiyat tarihi').fill('2026-12-31')
  await page.getByLabel('Bölge').fill('Ankara')
  await page.getByLabel('Fiyat kaynağı').fill('Kurgusal etiket')
  await calculate.click()
  await expect(page.getByText('2 paket × 50 g')).toBeVisible()
  const trigger=page.getByRole('button',{name:'Haftalık çıktı önizlemesi'})
  const modal=page.getByRole('dialog',{name:'Haftalık çıktı'})
  const budget=page.getByLabel('Haftalık bütçe (TL, isteğe bağlı)')
  await budget.fill('25')
  await trigger.click()
  await expect(modal).not.toContainText('Haftalık bütçe')
  await expect(modal).not.toContainText('Kurgusal tartım')
  await expect(modal).not.toContainText('24,10 TL')
  await modal.getByRole('button',{name:'Alışveriş listesi'}).click()
  await expect(modal).toContainText('Çiğ alım · 70,00 g')
  await expect(modal).toContainText('2 paket × 50 g')
  await expect(modal).toContainText('Kurgusal tartım')
  await expect(modal).toContainText('Haftalık toplam · 24,10 TL')
  await expect(modal).toContainText('Haftalık bütçe · 25,00 TL')
  await expect(modal).toContainText('Kalan bütçe · 0,90 TL')
  await expect(modal).toContainText('Fiyat · Ankara · 2026-12-31 · Kurgusal etiket')
  await page.keyboard.press('Escape')
  await page.getByLabel('Ölçüm dayanağı').fill('Düzeltilmiş')
  await trigger.click()
  await modal.getByRole('button',{name:'Alışveriş listesi'}).click()
  await expect(modal).not.toContainText('Kurgusal tartım')
  await expect(modal).not.toContainText('Düzeltilmiş')
  await expect(modal).not.toContainText('24,10 TL')
  await expect(modal).toContainText('Haftalık maliyet bilinmiyor')
  await expect(modal).toContainText('bütçeye uygunluk doğrulanamadı')
  await expect(modal).not.toContainText('Kalan bütçe')
  await expect(modal).toContainText('paket sayısı hesaplanmadı')
  await page.keyboard.press('Escape')
  await budget.fill('geçersiz değer')
  await trigger.click()
  await modal.getByRole('button',{name:'Alışveriş listesi'}).click()
  await expect(modal).toContainText('Bütçe geçersiz. Karşılaştırma yapılmadı.')
  await expect(modal).not.toContainText('geçersiz değer')
  await expect(modal).not.toContainText('25,00 TL')
  await page.keyboard.press('Escape')
  await page.getByLabel('Kayıtlı haftalar').selectOption('')
  await page.getByLabel('Kayıtlı haftalar').selectOption('d0')
  await expect(budget).toHaveValue('')
  await expect(page.getByLabel('Ölçüm dayanağı')).toHaveValue('')
  const calls=await page.evaluate(()=>(window as any).generatorTest.calls)
  expect(calls.filter((p:any)=>p.action.endsWith('_save'))).toHaveLength(1)
})

test('weekly A4 print separates seven days from shopping and hides the active editor',async ({page})=>{
  await nav(page,'Kayıtlar')
  await page.getByRole('button',{name:/Vaka A/}).click()
  await nav(page,'Menü editörü')
  await prepareWeek(page)
  const box=panel(page)
  await box.getByLabel('Tarihe özel hedefler').selectOption('2027-01-07')
  await box.getByLabel('Enerji için güne özel hedef').check()
  await box.getByLabel('2027-01-07 Enerji hedefi').fill('1690,5')
  await box.getByLabel(/Kurgusal hedefleri/).check()
  await box.getByText('Haftayı oluştur').click()
  page.once('dialog',d=>d.accept())
  await panel(page).getByRole('button',{name:'Yedi günü kaydet'}).click()
  await expect(panel(page).getByText(/Yedi gün kaydedildi/)).toBeVisible()
  await page.getByLabel('Arşiv görünümü').selectOption('week')
  await page.getByLabel('Kayıtlı haftalar').selectOption('d0')
  const trigger=page.getByRole('button',{name:'Haftalık çıktı önizlemesi'})
  await trigger.click()
  const modal=page.getByRole('dialog',{name:'Haftalık çıktı'})
  await expect(modal.locator('table')).toHaveCount(7)
  await expect(modal).not.toContainText('Vaka A')
  await expect(modal).not.toContainText('Armut')
  await expect(modal).toContainText('2027-01-07 · 7/7')
  await expect(modal.getByText(/Karşılaştırma hedefleri/)).toHaveCount(7)
  await expect(modal).toContainText('Protein 80–90 g')
  await expect(modal.getByText(/Enerji 1750 kcal/)).toHaveCount(6)
  await expect(modal.locator('.week-day').last()).toContainText('Enerji 1690,5 kcal')
  await expect(page.locator('#root')).toHaveJSProperty('inert',true)
  await page.evaluate(()=>{window.print=()=>{(window as any).didPrint=true}})
  const print=modal.getByRole('button',{name:'Yazdır / PDF kaydet'})
  await print.click()
  expect(await page.evaluate(()=>(window as any).didPrint)).toBe(true)
  async function checkPages(count:number) {
    await page.emulateMedia({media:'print'})
    await expect(page.locator('#root')).toBeHidden()
    await expect(modal.locator('.report-tools')).toBeHidden()
    const pdf=(await page.pdf({preferCSSPageSize:true})).toString('latin1')
    expect(pdf.match(/\/Type\s*\/Page\b/g)).toHaveLength(count)
    const size=pdf.match(/\/MediaBox\s*\[0 0 ([\d.]+) ([\d.]+)\]/)
    expect(Math.abs(Number(size?.[1])-595)).toBeLessThan(2)
    expect(Math.abs(Number(size?.[2])-842)).toBeLessThan(2)
    await page.emulateMedia({media:'screen'})
  }
  await checkPages(7)
  await modal.getByRole('button',{name:'Alışveriş listesi'}).click()
  await expect(modal.locator('table')).toHaveCount(1)
  await expect(modal).toContainText('Armut')
  await expect(modal).not.toContainText('Ürün 3')
  await checkPages(1)
  await page.keyboard.press('Escape')
  await expect(modal).toHaveCount(0)
  await expect(page.locator('#root')).toHaveJSProperty('inert',false)
  await expect(trigger).toBeFocused()
})

test('long archived menus wrap Turkish entries and keep the last shopping item printable',async ({page})=>{
  await page.setViewportSize({width:900,height:720})
  await nav(page,'Kayıtlar')
  await page.getByRole('button',{name:/Vaka A/}).click()
  await nav(page,'Menü editörü')
  await prepareWeek(page)
  page.once('dialog',d=>d.accept())
  await panel(page).getByRole('button',{name:'Yedi günü kaydet'}).click()
  await expect(panel(page).getByText(/Yedi gün kaydedildi/)).toBeVisible()
  await page.evaluate(()=>{
    const week=(window as any).generatorTest.week
    week.shopping=Array.from({length:78},(_,i)=>({
      fdc:String(800000+i),name:'Ürün '+i+' · İı Şş Çç Öö Ğğ Üü · '+'UzunMetin'.repeat(10),
      source:'Kurgusal kaynak · Deneme kaydı',display:'0.01',grams:'1/100',parts:[]
    }))
    week.days[0].meals[0].lines=week.shopping.map((r:any)=>({name:r.name,grams:'0.01'}))
  })
  await page.getByLabel('Arşiv görünümü').selectOption('week')
  await page.getByLabel('Kayıtlı haftalar').selectOption('d0')
  await page.getByRole('button',{name:'Haftalık çıktı önizlemesi'}).click()
  const modal=page.getByRole('dialog',{name:'Haftalık çıktı'})
  for (const shopping of [false,true]) {
    if (shopping) await modal.getByRole('button',{name:'Alışveriş listesi'}).click()
    await page.emulateMedia({media:'print'})
    const table=modal.locator('table').first()
    await expect(table).toContainText('Ürün 77 · İı Şş Çç Öö Ğğ Üü')
    expect(await table.evaluate(t=>t.scrollWidth<=t.clientWidth+1)).toBe(true)
    await expect(table.locator('thead')).toHaveCSS('display','table-header-group')
    await expect(table.locator('tbody tr').last()).toHaveCSS('break-inside','avoid')
    const data=(await page.pdf({preferCSSPageSize:true})).toString('latin1')
    expect(data.match(/\/Type\s*\/Page\b/g)!.length).toBeGreaterThan(shopping?1:7)
    await page.emulateMedia({media:'screen'})
  }
})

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

test('food preference displays actual meals and forgets the selected meal after removal',async ({page})=>{
  await page.setViewportSize({width:900,height:720})
  await nav(page,'Menü editörü')
  const box=panel(page)
  await prepare(page)
  await box.getByText(/Eşitlikte tercih et/).click()
  async function add() {
    await box.getByLabel('Tercih edilecek besin').fill('99')
    await box.getByRole('button',{name:/^Ders malzemesi/}).click()
  }
  await add()
  const picker=box.getByLabel('Ders malzemesi için tercih edilen öğün')
  const consent=box.getByLabel(/Kurgusal hedefleri/)
  const run=box.getByText('Alternatifleri oluştur')
  await expect(picker).toHaveValue('')
  await expect(picker.locator('option')).toHaveText([
    'Herhangi bir öğün','08:00 · Kahvaltı','12:30 · Öğle','19:00 · Akşam'])
  await picker.selectOption('2')
  await consent.check()
  await run.click()
  await expect(box.getByText('Karşılanan tercihler · 1 / 1')).toBeVisible()
  await expect(box.getByText('İstenen öğün · 12:30 · Öğle')).toBeVisible()
  await expect(box.getByText('Bulunduğu öğünler · 12:30 · Öğle, 19:00 · Akşam')).toBeVisible()
  await box.getByText(/Alternatif 2 ·/).click()
  await expect(box.getByText('Karşılanan tercihler · 0 / 1')).toBeVisible()
  await expect(box.getByText('Ders malzemesi · Karşılanmadı')).toBeVisible()
  await expect(box.getByText('Bulunduğu öğünler · 19:00 · Akşam')).toBeVisible()
  await expect(box.getByText('Editöre uygula')).toBeEnabled()
  await expect.poll(()=>page.evaluate(()=>document.body.scrollWidth)).toBe(900)
  await picker.selectOption('3')
  await expect(consent).not.toBeChecked()
  await expect(box.getByText('Editöre uygula')).toHaveCount(0)
  await box.getByRole('button',{name:/Tercihi kaldır/}).click()
  await add()
  await expect(picker).toHaveValue('')
  await consent.check()
  await run.click()
  await expect(box.getByText('Bu menüde yok.')).toBeVisible()
  const inputs=await page.evaluate(()=>(window as any).generatorTest.calls
    .filter((p:any)=>p.action==='menu_preview').map((p:any)=>p.scenario.preferredMeals))
  expect(inputs).toEqual([{}, {'99':2}, {}])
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

test('daily diversity compares changed sources to the first day and clears with consent',async ({page})=>{
  await page.setViewportSize({width:900,height:720})
  await page.evaluate(()=>{(window as any).generatorTest.diversity=true})
  await nav(page,'Menü editörü')
  await prepare(page)
  const box=panel(page)
  const changes=box.getByText('İlk alternatiften farklı içerikler')
  await expect(box.getByText('Öğünler arasında 1 tekrar')).toBeVisible()
  await expect(changes).toHaveCount(0)
  await box.getByText(/Alternatif 2 ·/).click()
  await expect(box.getByText('Öğünler arasında 0 tekrar')).toBeVisible()
  await expect(changes).toBeVisible()
  const comparison=changes.locator('..')
  await expect(comparison.locator('b')).toHaveText(['08:00 · Kahvaltı','12:30 · Öğle'])
  await expect(comparison.locator('p')).toHaveText([
    'Çıkan · Yeni 0','Eklenen · Yeni 1','Çıkan · Mercimek çorbası','Eklenen · Nohut'])
  await expect.poll(()=>page.evaluate(()=>document.body.scrollWidth)).toBe(900)
  await box.getByText(/Alternatif 1 ·/).click()
  await expect(changes).toHaveCount(0)
  await box.getByLabel(/Kurgusal hedefleri/).uncheck()
  await expect(box.getByText(/Öğünler arasında/)).toHaveCount(0)
  await expect(box.getByText('Editöre uygula')).toHaveCount(0)
})

test('few daily menus reveal meal outcomes before applying a candidate',async ({page})=>{
  await page.setViewportSize({width:900,height:720})
  await page.evaluate(()=>{(window as any).generatorTest.portions=true})
  await nav(page,'Menü editörü')
  await prepare(page)
  const box=panel(page)
  const table=box.getByRole('table',{name:'Öğün başına seçenek sayıları'})
  await expect(table).toBeVisible()
  await expect(table.locator('tbody th')).toHaveText(['Kahvaltı08:00','Öğle12:30','Akşam19:00'])
  await expect(table.locator('td')).toHaveText([
    '5','1','2','1','0','1','1', '2','0','0','0','1','1','1', '2','0','0','0','0','2','2'])
  await expect.poll(()=>page.evaluate(()=>document.body.scrollWidth)).toBe(900)
  await box.getByText(/Alternatif 2 ·/).click()
  await expect(table).toBeVisible()
  await expect(box.getByText('Editöre uygula')).toBeEnabled()
  await box.getByLabel(/Kurgusal hedefleri/).uncheck()
  await expect(table).toHaveCount(0)
})

test('an excluded meal stops the search before any suitability counts',async ({page})=>{
  await page.evaluate(()=>{(window as any).generatorTest.blocked=true})
  await nav(page,'Menü editörü')
  await prepare(page)
  const box=panel(page)
  await expect(box.getByText(/Arama yapılmadı/)).toBeVisible()
  const table=box.getByRole('table',{name:'Öğün başına seçenek sayıları'})
  await expect(table.locator('thead th')).toHaveText(['Öğün','Toplam','Dışlanan'])
  await expect(table.locator('td')).toHaveText(['2','2','2','0','2','0'])
  await expect(box.getByText(/sınır ihlali|farklı içerik/i)).toHaveCount(0)
  await expect(box.getByRole('region',{name:'Eleme adımları'})).toHaveCount(0)
  await box.getByRole('button',{name:'Kahvaltı seçeneklerini aç'}).click()
  await expect(box.locator('.generator-slot').first().getByText(/Besin ve gramları seç/)).toBeFocused()
  await expect(box.getByLabel(/Kurgusal hedefleri/)).toBeChecked()
  await expect(box.getByText('Editöre uygula')).toHaveCount(0)
})

test('missing recipe contributions stay separate from usable alternatives',async ({page})=>{
  await page.setViewportSize({width:900,height:720})
  await page.evaluate(()=>{(window as any).generatorTest.recipeGap=true})
  await nav(page,'Menü editörü')
  const box=panel(page)
  await prepare(page)
  const table=box.getByRole('table',{name:'Eksik katkılar'})
  const summary=box.getByText('Eksik verinin kaynakları · 1 kayıt')
  await expect(summary).toBeVisible()
  await expect(table).toBeHidden()
  await summary.click()
  await expect(table.locator('tbody th')).toContainText('Öğle')
  await expect(table.getByText('Tarif 1 v2')).toBeVisible()
  await expect(table.locator('td > div')).toHaveText([
    'Enerji (kcal)2. malzeme · FDC 170000','Yağ (g)4. malzeme · FDC 171413'])
  await expect(table.locator('td').last()).toHaveText('3')
  await expect.poll(()=>page.evaluate(()=>document.body.scrollWidth)).toBe(900)
  await box.getByText(/Alternatif 2 ·/).click()
  await expect(box.getByText('Editöre uygula')).toBeEnabled()
  await box.getByLabel(/Kurgusal hedefleri/).uncheck()
  await expect(summary).toHaveCount(0)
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

test('empty search connects real portions and joint daily failures to their inputs',async ({page})=>{
  await page.setViewportSize({width:900,height:720})
  await nav(page,'Menü editörü')
  await prepare(page)
  const box=panel(page)
  const slot=box.locator('.generator-slot').first()
  const toggle=slot.getByText(/Öğün sınırları/)
  await toggle.click()
  const low=slot.getByLabel('Kahvaltı Enerji alt sınırı')
  await low.fill('55')
  await slot.getByLabel('Kahvaltı Protein alt sınırı').fill('3')
  await toggle.click()
  await box.getByLabel('Enerji zorunlu').check()
  await box.getByLabel('Yağ zorunlu').check()
  const consent=box.getByLabel(/Kurgusal hedefleri/)
  await consent.check()
  await box.getByText('Alternatifleri oluştur').click()
  const report=box.getByRole('region',{name:'Eleme adımları'})
  await expect(report.locator('dd')).toHaveText(['0','4','8'])
  const daily=report.getByRole('table',{name:'Günlük koşullarda elenen birleşimler'})
  await expect(daily.locator('tbody')).toHaveCount(2)
  await expect(daily.locator('tbody').first().locator('td')).toHaveText(['1800–2050 kcal','6','45–54,99 g'])
  await expect(daily.locator('tbody').last().locator('td')).toHaveText(['1760–1770 kcal','2'])
  await daily.getByRole('button',{name:/Enerji ≤ 1750/}).first().click()
  await expect(box.getByLabel('Enerji hedefi',{exact:true})).toBeFocused()
  await report.getByText(/Kahvaltı · 2 seçenek/).click()
  const local=report.getByRole('table',{name:/Öğün sınırında elenen seçenekler/})
  await expect(local).toContainText('FDC 169118 · Sabit satır')
  await expect(local).toContainText('Ders çorbası · 75,5 g')
  await expect(local).toContainText('Tarif 5 v2')
  await expect(local).toContainText('52,45 kcal')
  await expect(local).toContainText('2,1 g')
  await expect.poll(()=>page.evaluate(()=>document.body.scrollWidth)).toBe(900)
  await local.getByRole('button',{name:/Enerji ≥ 55/}).click()
  await expect(low).toBeFocused()
  await expect(consent).toBeChecked()
  await expect(box.getByText('Editöre uygula')).toHaveCount(0)
  await low.fill('56')
  await expect(consent).not.toBeChecked()
  await expect(report).toHaveCount(0)
  await expect(page.getByLabel('Net gram')).toHaveCount(0)
})

test('an empty search with only multiple failures never offers a single limiting value',async ({page})=>{
  await nav(page,'Menü editörü')
  await prepare(page)
  const box=panel(page)
  await box.getByText(/Öğün sınırları/).first().click()
  await box.getByLabel('Kahvaltı Enerji alt sınırı').fill('62')
  await box.getByLabel('Enerji zorunlu').check()
  await box.getByLabel(/Kurgusal hedefleri/).check()
  await box.getByText('Alternatifleri oluştur').click()
  await expect(box.getByText(/8 birleşimin her biri en az iki sınırı ihlal ediyor/)).toBeVisible()
  await expect(box.getByRole('table',{name:/Tek sınırda elenen/})).toHaveCount(0)
  await expect(box.getByText(/Günlük denetime geçilemedi/)).toContainText('08:00 Kahvaltı')
  await expect(box.getByRole('table',{name:/Öğün sınırında elenen seçenekler/})).toBeVisible()
  await expect(box.getByRole('table',{name:'Günlük koşullarda elenen birleşimler'})).toHaveCount(0)
  await expect(box.getByText('Editöre uygula')).toHaveCount(0)
})

test('empty preview distinguishes a gap between amounts from incompatible goals',async ({page})=>{
  await nav(page,'Menü editörü')
  await prepare(page)
  const box=panel(page)
  const slot=box.locator('.generator-slot').first()
  await slot.getByText(/Öğün sınırları/).click()
  await slot.getByLabel('Kahvaltı Enerji alt sınırı').fill('60')
  await slot.getByLabel('Kahvaltı Enerji üst sınırı').fill('61')
  await box.getByLabel(/Kurgusal hedefleri/).check()
  await box.getByText('Alternatifleri oluştur').click()
  await expect(box.getByText(/60–61 kcal için uygun miktar yok/)).toContainText('4 tanesi altta, 4 tanesi üstte')
  await slot.getByLabel('Kahvaltı Enerji üst sınırı').fill('80')
  await box.getByLabel('Protein zorunlu').check()
  await box.getByLabel(/Kurgusal hedefleri/).check()
  await box.getByText('Alternatifleri oluştur').click()
  await expect(box.getByText(/her zorunlu aralık ayrı ayrı/)).toBeVisible()
  await expect(box.getByText('Editöre uygula')).toHaveCount(0)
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
