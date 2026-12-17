const {chromium}=require('playwright')
const fs=require('node:fs')
async function record(){
  const browser=await chromium.launch({channel:'chrome',headless:true})
  try{
    for(const width of [390,1280]){
      const context=await browser.newContext({viewport:{width,height:900},...(width===1280?{recordVideo:{dir:'recordings',size:{width,height:900}}}:{})})
      const page=await context.newPage()
      await page.goto('http://127.0.0.1:8000/')
      await page.locator('h1').waitFor()
      const tabs=page.locator('nav button')
      for(let i=0;i<await tabs.count();i++){
        await tabs.nth(i).click()
        await page.locator('nav button[aria-pressed=true]').waitFor()
        if(await page.evaluate(()=>document.documentElement.scrollWidth>innerWidth))throw Error('Horizontal overflow')
        if(width===1280)await page.waitForTimeout(3200)
      }
      const video=page.video()
      await context.close()
      if(video)await video.saveAs('public/walkthrough.webm')
    }
  }finally{await browser.close()}
}
record().catch(e=>{console.error(e);process.exitCode=1})
