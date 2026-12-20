<div align="center">

# Mini apps

**Whole games and utilities, packed inside a single QR code.**

Scan one, and it's on your phone. No app store, no server and no internet.

[**See the site**](https://ba5eem.github.io/mini-apps/) · [**Open the library**](https://ba5eem.github.io/mini-apps/library/)

</div>

## What's inside

Every picture opens the library, where you can scan the app's code.

**Games**

<table><tr>
<td align="center"><a href="https://ba5eem.github.io/mini-apps/library/#orbit"><img src="apps/previews/orbit.jpg" width="110" alt="Orbit"></a><br><b>Orbit</b></td>
<td align="center"><a href="https://ba5eem.github.io/mini-apps/library/#dodge"><img src="apps/previews/dodge.jpg" width="110" alt="DODGE"></a><br><b>DODGE</b></td>
<td align="center"><a href="https://ba5eem.github.io/mini-apps/library/#stack"><img src="apps/previews/stack.jpg" width="110" alt="Stack"></a><br><b>Stack</b></td>
<td align="center"><a href="https://ba5eem.github.io/mini-apps/library/#flap"><img src="apps/previews/flap.jpg" width="110" alt="Flap"></a><br><b>Flap</b></td>
<td align="center"><a href="https://ba5eem.github.io/mini-apps/library/#snake"><img src="apps/previews/snake.jpg" width="110" alt="Snake"></a><br><b>Snake</b></td>
<td align="center"><a href="https://ba5eem.github.io/mini-apps/library/#echo"><img src="apps/previews/echo.jpg" width="110" alt="Echo"></a><br><b>Echo</b></td>
<td align="center"><a href="https://ba5eem.github.io/mini-apps/library/#bricks"><img src="apps/previews/bricks.jpg" width="110" alt="Bricks"></a><br><b>Bricks</b></td>
</tr></table>

**Utilities**

<table><tr>
<td align="center"><a href="https://ba5eem.github.io/mini-apps/library/#tip"><img src="apps/previews/tip.jpg" width="110" alt="Tip Split"></a><br><b>Tip Split</b></td>
<td align="center"><a href="https://ba5eem.github.io/mini-apps/library/#tally"><img src="apps/previews/tally.jpg" width="110" alt="Tally"></a><br><b>Tally</b></td>
<td align="center"><a href="https://ba5eem.github.io/mini-apps/library/#list"><img src="apps/previews/list.jpg" width="110" alt="Checklist"></a><br><b>Checklist</b></td>
<td align="center"><a href="https://ba5eem.github.io/mini-apps/library/#timer"><img src="apps/previews/timer.jpg" width="110" alt="Timer"></a><br><b>Timer</b></td>
<td align="center"><a href="https://ba5eem.github.io/mini-apps/library/#dice"><img src="apps/previews/dice.jpg" width="110" alt="Dice"></a><br><b>Dice</b></td>
<td align="center"><a href="https://ba5eem.github.io/mini-apps/library/#convert"><img src="apps/previews/convert.jpg" width="110" alt="Convert"></a><br><b>Convert</b></td>
<td align="center"><a href="https://ba5eem.github.io/mini-apps/library/#breathe"><img src="apps/previews/breathe.jpg" width="110" alt="Breathe"></a><br><b>Breathe</b></td>
</tr></table>

**Samples for businesses**

<table><tr>
<td align="center"><a href="https://ba5eem.github.io/mini-apps/library/#pizza"><img src="apps/previews/pizza.jpg" width="110" alt="Pizza Rush"></a><br><b>Pizza Rush</b></td>
<td align="center"><a href="https://ba5eem.github.io/mini-apps/library/#coffee"><img src="apps/previews/coffee.jpg" width="110" alt="Coffee Match"></a><br><b>Coffee Match</b></td>
<td align="center"><a href="https://ba5eem.github.io/mini-apps/library/#hotel"><img src="apps/previews/hotel.jpg" width="110" alt="Room Guide"></a><br><b>Room Guide</b></td>
</tr></table>

## How it works

A QR code can hold 2,953 characters. That's enough for a complete web page, if you squeeze it:

1. Each mini app is one HTML file, with its styles and code inside it.
2. The file is compressed and written out as text, starting with `miniapp:`.
3. That text *is* the QR code. It isn't a link to something online.
4. Mini Reader, an iPhone app, unpacks the code, runs it and keeps it for next time.

Mini Reader also blocks mini apps from reaching the internet, and gives each one its own separate storage.

> [!NOTE]
> Mini Reader isn't available to download yet, and its code isn't in this repository.

## Make your own

Start from any file in [`apps/`](apps) and keep to these rules:

- **Stay small.** The packed app has to fit in 2,953 characters. The ones here use between 900 and 1,700.
- **Bring everything.** No images, libraries, fonts or links, because nothing can be downloaded.
- **Give it a face.** Add a `<title>`, plus an icon and a color, with no quotes around the values:
  ```html
  <meta name=icon content=🪐><meta name=theme-color content=#123>
  ```
- **Leave the top 120 pixels clear** for the reader's Close button.
- **Saving is optional.** `localStorage` works, but wrap it in `try`/`catch`, so the app still runs where storage is switched off.

Then make its code:

```bash
npm install
npm run qr -- apps/orbit.html orbit.png
```

To put it in the library, add it to [`apps/catalog.json`](apps/catalog.json), save a tall phone screenshot as `apps/previews/<name>.jpg`, and run `npm run build`.

## What's where

| | |
|---|---|
| [`apps/`](apps) | The mini apps, their pictures, and the library list |
| [`tools/`](tools) | Packs an app into a code, and builds the website |
| [`site/`](site) | The finished website. `npm run deploy` puts the committed version online |
