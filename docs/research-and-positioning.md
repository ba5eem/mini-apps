# Bitzy: audit, research and positioning

Milestone 1. Written 2026-12-20. Bitzy is the working name for what the repository still calls Mini Reader and Nano Apps.

## 1. What exists today

### This repository (`mini-apps`)

| Part | What it is |
|---|---|
| `apps/` | 76 tiny apps at the time of the audit, each one HTML file: 35 games, 37 utilities, 4 business samples. 23 use iPhone hardware. (348 since.) |
| `tools/pack.js` | Compresses an app with Brotli and writes it as `miniapp:` text in 41 characters that a QR code stores tightly. Hard limit 2,854 bytes, which is the most the biggest QR code holds this way. |
| `tools/make-qr.js` | Makes a PNG code, or a printable SVG sheet with a small "Get the reader" code beside it. |
| `tools/build-site.js` | A 100-line static generator with no framework. It fills the templates in `tools/site/` and writes `site/`. |
| `site/` | The built site, served from GitHub Pages by `npm run deploy`. Five pages: home, library, about, privacy, get. |

Packed sizes run from 0.5 KB to 1.9 KB, so "under 2 KB" is an honest headline number.

The reader's name is one value, `readerName` in `package.json`, and the build swaps it into every page. The App Store link is `readerLink`, which is empty, so every page says the app is "coming to the App Store".

### The iPhone app

**Its source is not in this repository, and no repository this session can reach contains it.** The README says so directly. What is known about it comes from the README and the privacy page:

- Scans a code, unpacks it, runs it and keeps it in a collection.
- Also takes a pasted code, a code in a photo, and `miniapp:` links from the library page.
- Blocks tiny apps from the network and gives each its own storage.
- Asks before a tiny app uses the camera, microphone, motion, location, steps or air pressure, and remembers the answer for that app only.
- Adds `mini(name, value)` for torch, vibration, location, steps, altitude, Face ID and NFC.
- Touch and hold a tiny app for Delete, Reset Permissions and Save Icon. Siri and Shortcuts can open tiny apps.
- Shows a Close button over the running app. Apps leave the top 120 px clear for it.

The app can't be audited, redesigned in code or built until its source is available, and building it needs a Mac with Xcode. This cloud session is Linux.

### Problems with the current site, measured against the Bitzy brief

1. **It sells a service, not a product.** The home page headline is "A game for the wait" and the main button is "Tell me your idea". A traveller landing on it doesn't learn there is an app for them.
2. **The offline idea is buried.** It is the second section, under a list of business ideas.
3. **No sense of place.** There is no photography and nothing that suggests travel or discovery.
4. **No social or search metadata.** Pages have a title and description only: no Open Graph tags, no canonical link, no social image, no sitemap.
5. **Three names for one thing.** Mini Reader, mini apps and Nano Apps are all in use.
6. **The About page is half a hiring pitch.** It is useful to the author and should stay, but it shouldn't be the second thing in the main navigation of a consumer brand.

What already works and should be kept: the tiny generator, the system of each app carrying its own colour, real scannable codes on the page, honest FAQ answers, the Gabarito typeface, and a site that is already very light.

## 2. Market research

Figures below come from one round of web searches. Several are from vendors with something to sell, and they are marked.

### QR codes: used everywhere, liked by few

- Ipsos tracks QR menu use rising from 42% (2022) to 65% of diners, while 58% say they would rather go back to paper and only 39% hope the codes stay. ([Ipsos](https://www.ipsos.com/en-us/qr-code-menus-are-growing-even-less-popular))
- The complaints are slow or awkward pages, privacy worries and damage to the mood of the room. One restaurant group saw average bills fall 10% with QR menus. ([PYMNTS](https://www.pymnts.com/?p=1951730), [Food Network](https://www.foodnetwork.com/fn-dish/news/paper-menu-qr-code))
- 58% of consumers say they feel confident QR codes are safe to scan, so a large minority don't. (Uniqode, a QR vendor: [State of QR Codes 2026](https://www.uniqode.com/unique-angles/playbooks/state-of-qr-codes-2026/consumer-behaviour))

What this means for Bitzy: people are tired of codes that lead to a slow web page that wants something from them. A code that opens at once, asks for nothing and can't go online answers the three main complaints. Bitzy should not position against paper menus. It should be the pleasant thing printed *on* the paper.

### Travel: most people ration their data abroad

- Roaming is still the most common way to get online abroad at 43%, Wi-Fi only is 25%, travel eSIM 17%. (Holafly, an eSIM vendor: [report](https://esim.holafly.com/inside/market-reports/connectivity-challenges-abroad-traveler-data/))
- Kaleido Intelligence is reported as finding that almost three quarters of travellers restrict phone use abroad to avoid roaming costs. (Secondary source: [Alertify](https://alertify.eu/why-travel-esim-is-becoming-the-new-roaming-default/))
- In a survey of 2,000 football fans planning overseas trips, 82% expected to switch off their main SIM abroad. (eSIM.net, a vendor, and a narrow sample: [release](https://tools.prnewswire.com/en-us/live/20813/release/20260610EN80398))

What this means: "just landed, roaming off, no Wi-Fi yet" is a real and common moment. It is exactly when a hotel key card with the Wi-Fi password inside the code is useful.

### Competitors and prior art

| Who | What they do | How Bitzy differs |
|---|---|---|
| The iPhone camera | Opens web links from codes | Returns "no usable data" for a code that holds a page rather than a link |
| QR scanner apps | Open links, usually with ads and subscriptions | Bitzy has neither, and runs what's in the code |
| QR menu and QR marketing platforms | Hosted pages behind a code, with analytics | No hosting, no analytics, works offline |
| App Clips | A small native app fetched when a code is scanned | Needs the internet, an Apple developer account and App Review |
| [The Backdooms](https://boingboing.net/2025/04/18/doom-in-a-qr-code.html/amp), [qrapps](https://worldemar.github.io/qrapps), QR Flashcards | Hobby projects that pack a page into a code as a `data:` link | They prove people enjoy the idea. They don't open with the iPhone camera, and pages opened that way can't save anything |
| [TagDrop](https://f-droid.org/hu/packages/com.github.mofosyne.tagdrop), [QRGame](https://github.com/thisaislan/qrgame) | Android apps that read a file or a game from a code | Android only, and aimed at hobbyists |

Nobody found in this search offers a consumer iPhone reader with a library of ready apps, storage, sensors and a safety model. That is the gap.

### Risks to settle before launch

1. **App Review.** Apple's guideline 4.7 covers HTML5 and JavaScript mini apps and mini games, and was tightened in late 2025. Bitzy runs code that Apple hasn't reviewed, from codes anyone can print. The network block, per-app storage and permission prompts are the right defences, but the current wording of 4.7 should be read in full before submission. ([Apple guidelines](https://developer.apple.com/app-store/review/guidelines/), [Apple's notice](https://developer.apple.com/news/?id=ey6d8onl))
2. **The name.** No "Bitzy" app or trademark turned up, but **Bitzee** is a registered name for a digital pet toy (US serial 97531607). It is a different class of goods and a different spelling, and it sounds the same. A proper trademark and App Store name search is needed before printing anything.
3. **The first scan needs the app.** Offline only begins after Bitzy is installed, and installing needs the internet. Every printed code needs the small "Get Bitzy" code beside it, which the tools already produce.
4. **iPhone only.** A café can't put a Bitzy code on a table and expect every guest to open it.
5. **Dense codes are hard to scan.** A typical 1.4 KB app makes a code about 129 squares wide, and the biggest one 149. The print tool already asks for 75 mm. A coaster works, a business card doesn't.

## 3. Positioning

**For** curious people and travellers with an iPhone, **Bitzy is** the reader that opens tiny apps living entirely inside printed QR codes. **Unlike** an ordinary code, which is only a link, **a Bitzy code is the thing itself**, so it opens at once, works with no internet and can't track you.

### The one idea

> Most codes point somewhere. This one is the thing.

Everything else follows from it: offline, instant, private, nothing to host.

### Who it's for, in order

1. **The curious scanner.** Sees a code and wants to know what's in it. The website's job is to make them want Bitzy on their phone.
2. **The traveller.** Data off, between Wi-Fi networks. Proof: the hotel, the train, the café.
3. **The place.** A café, hotel or museum that wants something on the table worth scanning. They are a reader of the site, not its main audience.

### What Bitzy can truthfully claim today

- The whole app is in the code. No link, no server.
- Works with no internet once Bitzy is installed.
- Tiny apps can't go online and each has its own storage.
- No ads, no tracking, no account.
- 76 tiny apps to start with, the biggest 2.8 KB.

### What it must not claim yet

- **A multilingual menu or a city-wide treasure hunt.** Neither exists in the library. A two-language menu would fit in one code. A hunt would be one code per stop, each stop a separate tiny app, and it could not know which stops you had visited unless that was designed in. Build a sample first, then tell the story.
- **Android.** There is no Android reader.
- **Colour codes as a product.** They are an experiment with their own page, `/color/`. They read back in tests on pretend photos and on a screen. Nothing has been printed, and the reader's side has not been tried on a phone.
- **Anything that needs a server:** orders, bookings, live prices, analytics for the business.
- **That it works with the iPhone camera alone.** It needs Bitzy installed. With Bitzy installed, the Camera app does open `miniapp:` codes and hands them to Bitzy (confirmed by the owner on a phone, 20 December 2026), and the site says so.

### Naming

- The app and brand: **Bitzy**.
- What's in a code: **a nano app**, the name the README already uses.
- What the user has scanned: their **collection**.
- The `miniapp:` prefix inside codes stays as it is. Changing it would break every code already printed.
