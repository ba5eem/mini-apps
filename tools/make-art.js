// Draws the two pictures the site can't make as text: the link preview (og.png) and the home screen
// icon (touch-icon.png). Run it when apps are added, so the mosaic in the preview stays current:
//   node tools/make-art.js
// It needs Playwright, which isn't installed with this project: npm install --no-save playwright
const fs = require('fs'), path = require('path'), { chromium } = require('playwright'), { mosaic, loadApp } = require('./build-site');
const dir = path.join(__dirname, 'site'), font = f => `data:font/woff2;base64,${fs.readFileSync(path.join(dir, f)).toString('base64')}`;
(async () => {
  const apps = [];
  for (const entry of JSON.parse(fs.readFileSync(path.join(__dirname, '../apps/catalog.json'), 'utf8'))) apps.push(await loadApp(entry));
  const browser = await chromium.launch(), shoot = async (html, width, height, file) => {
    const page = await browser.newPage({ viewport: { width, height } });
    await page.setContent(html); await page.evaluate(() => document.fonts.ready);
    await page.screenshot({ path: path.join(dir, file) }); await page.close(); console.log(file);
  };
  await shoot(`<style>@font-face{font-family:F;src:url(${font('fraunces.woff2')});font-weight:800}@font-face{font-family:F;src:url(${font('fraunces-italic.woff2')});font-style:italic}
body{margin:0;width:1200px;height:630px;background:#fff;color:#0b0c0e;display:flex;align-items:center;gap:56px;padding:0 64px;box-sizing:border-box;font-family:F}
h1{margin:0;font-size:86px;line-height:.94;letter-spacing:-.02em;font-weight:800}em{font-weight:400}p{margin:28px 0 0;font:500 30px system-ui}svg{width:470px;height:470px;flex:none}svg rect{animation:none!important}</style>
<div><h1>Apps so small they fit inside a <em>QR code.</em></h1><p>bitzy · tiny digital things</p></div>${mosaic(apps)}`, 1200, 630, 'og.png');
  await shoot(`<body style="margin:0">${fs.readFileSync(path.join(dir, 'icon.svg'), 'utf8').replace('<svg ', '<svg width="180" height="180" ')}`, 180, 180, 'touch-icon.png');
  await browser.close();
})();
