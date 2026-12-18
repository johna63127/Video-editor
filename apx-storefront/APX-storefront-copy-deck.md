# APX BIKE: storefront redesign, v1

Wireframe, final copy and Shopify build notes for apxbike.com.
Mockup (homepage + product page, clickable): https://claude.ai/artifact/Jx6ty9soFD3KYBSvFy5F6r
CSS: `apx-overrides.css` in this folder.

Anything in `[BRACKETS]` is a fact I didn't have. Fill it in before launch, and don't guess it.

---

## 0. System

| Token | Value | Use |
|---|---|---|
| Background | `#0B0B0C` | Page |
| Card | `#141416` | Cards, fitment box, inputs |
| Image well | `#1B1B1E` | Behind product photos |
| Hairline | `#242428` | Every border and divider, 1px |
| Strong line | `#3A3A40` | Ghost buttons, hover borders, swatch edges |
| Text | `#F5F5F7` | Headlines, body on cards |
| Secondary | `#8E8E93` | Sub-copy, spec labels, fitment tags |
| Accent | `#FF5500` | Primary buttons and active tags. Nothing else. |

- **Display:** Barlow Condensed 800, uppercase, line-height 0.92.
- **Body:** Inter 400/500/600.
- **Specs, tags, prices:** JetBrains Mono.
- **Corners:** 2px everywhere (4px max). No pills, no drop shadows.
- **Orange buttons get dark text (`#0B0B0C`).** White on `#FF5500` is about 3.2:1 and fails contrast.
- **Banned words:** elevate, unleash, game-changer, curated, seamless, ultimate, dropshipping.

---

## 1. Wireframe (desktop, 1440)

```
┌──────────────────────────────────────────────────────────────────────────────┐
│ ATL RIDER-RUN / FACTORY-DIRECT PRICING — NO MIDDLEMAN MARKUP / FREE US $70+  │ utility bar (mono 11px)
├──────────────────────────────────────────────────────────────────────────────┤
│ APX BIKE [ATL]   SHOP PARTS  RIDING KITS  FRAME KEEPERS [SOON]  BUILDS  [⌕] [CART (0)] │ header 68px
├─────────────────────────────────────┬────────────────────────────────────────┤
│ APX / ATLANTA, GA / MTB + E-MOTO    │                                        │
│ FACTORY-DIRECT PARTS.               │          HERO PHOTO (full bleed)       │ hero, 50/50 split
│ ATL RIDER-RUN.                      │                                        │
│ one-line subhead                    │                                        │
│ [SHOP ALL PARTS] [NEXT: EVA KEEPERS]│  [SHOT ON: LOCATION, ATL]              │
├────────────────────────┬────────────┴───────────┬────────────────────────────┤
│ 01                     │ 02                     │ 03                         │ numbered value strip
│ CUT OUT THE MIDDLEMAN  │ FITMENT FIRST          │ ATL RIDER-RUN              │ (hairline columns)
├────────────────────────┴────────────────────────┴────────────────────────────┤
│ APX / ATLANTA                                                                │
│ BUILT BY APX                                     one-line intro              │
│ ┌──────────────────────────────────┐ ┌──────────────────────────────────┐    │ built-by-APX block
│ │ photo 4:3                        │ │ mockup 4:3  [MOCKUP, NOT FINAL]  │    │ (2 cards)
│ │ [IN STOCK] [APX KITS]            │ │ [PROTOTYPE] [IN-HOUSE / 001]     │    │
│ │ APX RIDING KITS                  │ │ EVA FOAM FRAME KEEPERS           │    │
│ │ copy / 4 kits + prices (mono)    │ │ copy / status, material, TBD     │    │
│ │ FROM $24.99   [SHOP RIDING KITS] │ │ [email......] [NOTIFY ME]        │    │
│ └──────────────────────────────────┘ └──────────────────────────────────┘    │
├──────────────────────────────────────────────────────────────────────────────┤
│ SHOP BY SYSTEM                                                               │
│ [01 COCKPIT] [02 FRAME PROTECTION] [03 E-MOTO CARBON] [04 RIDING KITS]       │ 4 square tiles
├──────────────────────────────────────────────────────────────────────────────┤
│ COCKPIT, IN STOCK                                          VIEW ALL 14 →     │
│ [card] [card] [card] [card]                                                  │ product grid
├──────────────────────────────────────────────────────────────────────────────┤
│ APX BIKE / RIDER-RUN / ATLANTA, GA        SHIPPING  RETURNS  FITMENT HELP  CONTACT │ footer
└──────────────────────────────────────────────────────────────────────────────┘
```

Mobile: the hero stacks (text first, photo second), the value strip stacks with hairlines between rows, and grids go to 1–2 columns. The nav moves into Horizon's drawer.

---

## 2. Exact copy

### 2.1 Utility bar (one line)
> ATL RIDER-RUN / FACTORY-DIRECT PRICING — NO MIDDLEMAN MARKUP / FREE US SHIPPING OVER $70

($70 is your live General-profile threshold. Standard shipping is $4.99 under that.)

### 2.2 Header
- Logo: **APX BIKE** + small mono tag `ATL`
- Nav (4 links only, no mega-menu):
  - **Shop Parts** → `/collections/all`
  - **Riding Kits** → `/collections/riding-kits`
  - **Frame Keepers** + small mono `SOON` tag → `/pages/frame-keepers` (prototype page with the email signup; switch it to a collection when they're for sale)
  - **Builds** → `/blogs/builds` (rider bikes, build lists, part links)
- Right side: Search icon, `CART (0)`

### 2.3 Hero
- Eyebrow (mono): `APX / ATLANTA, GA / MTB + E-MOTO`
- **H1:** FACTORY-DIRECT PARTS. ATL RIDER-RUN.
- Subhead: *Stems, riser bars and carbon e-moto trim at factory-direct rider pricing, picked and tested by riders in Atlanta.*
- Primary button: **SHOP ALL PARTS**
- Ghost button: `NEXT` **EVA FRAME KEEPERS** (goes to the prototype page)
- Photo tag (mono, bottom-left of image): `SHOT ON: [LOCATION], ATL`

Alt headlines if you want to A/B:
- BARS, STEMS, KITS. NO MIDDLEMAN.
- PRO HARDWARE. NO SHOP MARKUP.

### 2.4 Numbered value strip
**01 / CUT OUT THE MIDDLEMAN**
We buy straight from the factory. No distributor cut, no shop markup, so our house lines land 30–40% under what a shop charges for the same spec.

**02 / FITMENT FIRST**
Clamp size, width, rise, material grade and bike compatibility sit at the top of every page. If we can't confirm it fits, we say so.

**03 / ATL RIDER-RUN**
Tested on Atlanta trails and street lines before it goes on the site. Next up: our own EVA frame keepers, in prototype here now.

Long-form pricing line (About page, FAQ, PDP "why the price" block):
> **Factory-Direct Rider Pricing.** We cut out the middleman and distributor markups, so you get pro-level hardware without shop markups.

### 2.5 Built by APX (spotlight)
Section eyebrow: `APX / ATLANTA`
**H2:** BUILT BY APX
Intro: *Kits we put together for the jobs riders actually do, and the first part we're designing ourselves.*

**Card 1**: tags `IN STOCK` · `APX KITS`
- **APX RIDING KITS**
- One order, one job done: fix a flat on the trail, go tubeless, or clean and lube a chain.
- Mono list: `TRAIL FLAT FIX KIT $41.99` · `TUBELESS UPGRADE KIT $38.99` · `CHAIN CARE KIT $49.99` · `SEALANT REFRESH KIT $24.99`
- `FROM $24.99` · button **SHOP RIDING KITS** (primary)

**Card 2**: tags `PROTOTYPE` (orange, active) · `IN-HOUSE / 001` · label on the image `MOCKUP, NOT FINAL PRODUCT`
- **EVA FOAM FRAME KEEPERS**
- Closed-cell EVA that wraps your tubes so racks, tailgate pads and lay-downs don't eat your paint. We're prototyping them in Atlanta now.
- `STATUS` PROTOTYPE · `MATERIAL` CLOSED-CELL EVA · `PRICE / DROP` TBD
- Email field + **NOTIFY ME** (primary). Label: *Get one email when they drop. Nothing else.*
- Shopify: use a Newsletter / Email signup block and tag signups `frame-keepers` (Customers › segment by tag) so you can email only that list at launch.
- Keep the mockup label on every keeper image until real product photos exist.

### 2.6 Numbered category grid
**H2:** SHOP BY SYSTEM

| # | Tile title | Mono sub-tag | Links to |
|---|---|---|---|
| 01 | COCKPIT & CONTROLS | STEMS / BARS | `/collections/saddles-handlebars` (rename to Cockpit & Controls) |
| 02 | FRAME PROTECTION | 18 PARTS | `/collections/frame-bike-protection` |
| 03 | E-MOTO CARBON & TRIM | SUR-RON / TALARIA | `/collections/e-moto-carbon` (new) |
| 04 | RIDING KITS | FLAT / TUBELESS / CHAIN | `/collections/riding-kits` |

### 2.7 Product grid
**H2:** COCKPIT, IN STOCK · link `VIEW ALL 14 →`

Cards in the mockup use your live catalog:

| Fitment tag | Title on card | Price | Swatches |
|---|---|---|---|
| `31.8MM CLAMP / 780MM / 25MM RISE` | SHYFTWORKS v1 Aluminum Riser Bar | $58.99 | Matte Black, Chrome, Gloss Black |
| `31.8MM CLAMP / 780MM WIDE` | APX Alloy Riser Bar | $29.99 | Black |
| `9/16" SPINDLE / SEALED BEARING` | ROCKBROS Alloy Flat Pedals | $34.99 | Black, Blue, Red, Purple, Titanium |
| `30MM / 50G / SILICONE` | ESI Racer's Edge Grips | $17.99 | Black, Aqua, Orange, Red, White |

### 2.8 Footer
APX BIKE · `RIDER-RUN / ATLANTA, GA` · Shipping · Returns · Fitment help · Contact

### 2.9 SEO
- Home title (≤60): `APX Bike | Factory-Direct MTB & E-Moto Parts, Atlanta`
- Meta description (≤155): `Stems, riser bars, carbon e-moto trim and riding kits at factory-direct pricing, from a rider-run shop in Atlanta.`

---

## 3. Product card spec (strict)

Four things only, top to bottom under the photo:

1. **Fitment tag:** JetBrains Mono 11px, uppercase, `#8E8E93`. Format: `CLAMP / WIDTH / RISE` or `BIKE / BIKE`. Examples: `31.8 / 35MM CLAMP`, `SUR-RON / TALARIA`.
2. **Title:** Inter 15px/500, `#F5F5F7`, 2 lines max. `Brand + Product`, with the spec living in the tag.
3. **Price:** JetBrains Mono 16px/700. If a compare-at price is real, it shows muted beside it. No red, no % OFF.
4. **Swatches:** 22px squares, 2px radius, 1px `#3A3A40` edge, selected = 1px `#F5F5F7` ring offset 2px, color name in mono beside them.

Card: `#141416`, 1px `#242428` border, photo well `#1B1B1E` at 1:1, hover = border to `#3A3A40`. No stars, no badges, no "x sold", no quick-add bubble.

**Shopify setup for the fitment tag:**
1. Settings › Custom data › Products › Add definition: name `Fitment tag`, key `custom.fitment_tag`, type single-line text.
2. Fill it on each product (e.g. `31.8MM CLAMP / 780MM WIDE`).
3. Theme editor › Collection / product grid › product card: add a **Text** block above the title, click the dynamic-source icon › Product › Fitment tag. Move it to the top.
4. To style it, on that section's **Custom CSS** add: `p { font-family: 'JetBrains Mono', monospace; font-size: 11px; text-transform: uppercase; color: #8E8E93; letter-spacing: .04em; }`. If you use a Custom Liquid block instead, output `<span class="apx-fitment">{{ product.metafields.custom.fitment_tag }}</span>` and the main CSS file handles it.

---

## 4. Product page (PDP)

### Above the fold (right column, in this order)
1. Fitment tag (mono): `31.8MM CLAMP / 780MM WIDE / MTB + E-MOTO`
2. H1: **APX ALLOY RISER BAR**
3. Price `$29.99` + mono note `FACTORY-DIRECT RIDER PRICING`
4. **Fitment check box** (see snippet below)
5. Quantity stepper + **ADD TO CART** (only orange on the page besides the selected clamp)
6. Shipping box:
   - **Direct-from-factory batch fulfillment: 5–9 business days**
   - *That's how we keep prices below shop retail. Orders ship in batches straight from the factory, with tracking from day one.*
   - Mono row: `FREE US SHIPPING $70+ · $4.99 UNDER $70 · [XX]-DAY RETURNS`

Left column: 1:1 main photo + 4 thumbs (clamp close-up, rise profile, width marks, on bike).

### Below the fold
**SPEC SHEET** (table, mono)

| Label | Value |
|---|---|
| MATERIAL | [ALLOY GRADE, e.g. 6061-T6] |
| DIMENSIONS | 780MM WIDE / 31.8MM CLAMP / [__]MM RISE / [__]° BACKSWEEP / [__]° UPSWEEP |
| COMPATIBILITY | Any stem with a 31.8mm bar clamp, MTB or e-moto. 22.2mm grip area for standard grips + controls. |
| WEIGHT | [___] G |
| IN THE BOX | 1× bar. No grips, no hardware. |

**WHY IT'S $29.99**
*A bar like this usually passes through a distributor and a shop before it reaches you, and each one adds a cut. We buy from the factory and ship to you. Same spec, fewer hands.*
*Cut to width? Mark it, cut with a pipe cutter or fine-tooth blade, and leave room for grips, brake and shifter clamps.*

### Metafields to create (Products)
| Key | Type | Example |
|---|---|---|
| `custom.fitment_tag` | Single-line text | `31.8MM CLAMP / 780MM WIDE` |
| `custom.bar_clamp` | Single-line text | `31.8` |
| `custom.material` | Single-line text | `6061-T6 ALLOY` |
| `custom.dimensions` | Single-line text | `780MM WIDE / 31.8MM CLAMP / 25MM RISE` |
| `custom.compatibility` | Multi-line text | `Any stem with a 31.8mm bar clamp…` |
| `custom.weight` | Single-line text | `340 G` |
| `custom.fulfillment` | Single-line text | `factory` or `atl` (switches the shipping box; `atl` for anything you pack yourselves) |

### Snippet: fitment checker (PDP › Add block › Custom Liquid, under the price)
```liquid
{%- assign need = product.metafields.custom.bar_clamp.value -%}
{%- if need != blank -%}
<div class="apx-fit">
  <div style="display:flex;justify-content:space-between;gap:12px;flex-wrap:wrap">
    <span style="font-family:var(--apx-display);text-transform:uppercase;font-size:20px;font-weight:700">Fitment check</span>
    <span class="apx-tag">Stem bar clamp</span>
  </div>
  <div class="apx-fit__opts" role="group" aria-label="Your stem's bar clamp size">
    {%- assign sizes = '22.2,28.6,31.8,35' | split: ',' -%}
    {%- for s in sizes -%}
      <button type="button" aria-pressed="false" data-size="{{ s }}">{{ s }}MM</button>
    {%- endfor -%}
  </div>
  <p class="apx-fit__result" aria-live="polite" data-need="{{ need }}">→ PICK YOUR STEM CLAMP TO CHECK FIT.</p>
  <p class="apx-muted" style="margin:0;font-size:13px">Not sure? The size is stamped on the stem face plate, or measure the bar opening with calipers.</p>
</div>
<script>
  document.querySelectorAll('.apx-fit').forEach(function (box) {
    var out = box.querySelector('.apx-fit__result');
    var need = out.dataset.need;
    box.querySelectorAll('button[data-size]').forEach(function (b) {
      b.addEventListener('click', function () {
        box.querySelectorAll('button[data-size]').forEach(function (x) { x.setAttribute('aria-pressed', 'false'); });
        b.setAttribute('aria-pressed', 'true');
        var s = b.dataset.size;
        if (s === need) {
          out.dataset.state = 'yes';
          out.textContent = '✓ FITS. ' + s + 'MM MATCHES THIS PART.';
        } else {
          out.dataset.state = 'no';
          out.textContent = '✕ NO FIT. THIS PART IS ' + need + 'MM AT THE CLAMP. YOU NEED A ' + s + 'MM PART.';
        }
      });
    });
  });
</script>
{%- endif -%}
```

### Snippet: spec table (Custom Liquid block, below the description)
```liquid
<h2 style="margin:0 0 16px">Spec sheet</h2>
<table class="apx-spec">
  <tbody>
    {%- if product.metafields.custom.material != blank -%}<tr><th scope="row">Material</th><td>{{ product.metafields.custom.material }}</td></tr>{%- endif -%}
    {%- if product.metafields.custom.dimensions != blank -%}<tr><th scope="row">Dimensions</th><td>{{ product.metafields.custom.dimensions }}</td></tr>{%- endif -%}
    {%- if product.metafields.custom.compatibility != blank -%}<tr><th scope="row">Compatibility</th><td>{{ product.metafields.custom.compatibility }}</td></tr>{%- endif -%}
    {%- if product.metafields.custom.weight != blank -%}<tr><th scope="row">Weight</th><td>{{ product.metafields.custom.weight }}</td></tr>{%- endif -%}
  </tbody>
</table>
```

### Snippet: shipping box (Custom Liquid, under Add to cart)
```liquid
<div class="apx-ship">
  {%- if product.metafields.custom.fulfillment == 'atl' -%}
    <strong>Ships from Atlanta: [X]–[X] business days</strong>
    <span>Packed by us in Atlanta.</span>
  {%- else -%}
    <strong>Direct-from-factory batch fulfillment: 5–9 business days</strong>
    <span>That's how we keep prices below shop retail. Orders ship in batches straight from the factory, with tracking from day one.</span>
  {%- endif -%}
  <span class="apx-mono">FREE US SHIPPING $70+ · $4.99 UNDER $70</span>
</div>
```

### Snippet: numbered value strip (homepage › Add section › Custom Liquid)
```html
<div class="apx-strip">
  <div><span class="apx-num">01</span><h3>Cut out the middleman</h3><p>We buy straight from the factory. No distributor cut, no shop markup, so our house lines land 30–40% under what a shop charges for the same spec.</p></div>
  <div><span class="apx-num">02</span><h3>Fitment first</h3><p>Clamp size, width, rise, material grade and bike compatibility sit at the top of every page. If we can't confirm it fits, we say so.</p></div>
  <div><span class="apx-num">03</span><h3>ATL rider-run</h3><p>Tested on Atlanta trails and street lines before it goes on the site. Next up: our own EVA frame keepers, in prototype here now.</p></div>
</div>
```

---

## 5. Theme

**Build on Horizon, the free theme you already run.** Duplicate your newest APX copy ("Updated copy of APX – Riding Kits chips fix 1.8") so you keep the category, payment-icon and delivery-estimate fixes. Don't start from stock Horizon.

Why Horizon:
- It's a blocks-everywhere theme, so every section above (split hero, 3-column strip, 2-card spotlight, 4-tile grid) is built from stock sections plus the Custom Liquid blocks in section 4. You don't need to fork section files.
- Its colors, radii, fonts and shadows all run through `:root` variables, which is why one override file can restyle the whole store.
- Shopify ships its updates, and it's free.

If you'd rather pay for a theme that's industrial out of the box, look at **Impact** (Maestrooo) in the Theme Store. It needs less CSS for this look, but you'd redo the fixes you've already made on Horizon, so I wouldn't switch.

### Homepage section map (Horizon)
| Design section | Horizon section to use |
|---|---|
| Utility bar | Announcement bar (header group), 1 announcement, no rotation |
| Header | Header: menu = 4 links, logo left, search + cart icons |
| Hero | Hero, split layout (text left, image right), 2 buttons |
| Value strip | Custom Liquid section with the `apx-strip` snippet |
| Built by APX | Section with 2 columns → each: image, text (tags), heading, text; button on kits, email signup block on keepers |
| Category grid | Collection list, 4 columns, titles typed with numbers (`01 Cockpit & Controls`) |
| Product grid | Product list / Featured collection, 4 columns, collection = Cockpit |
| Footer | Footer: 1 menu, no newsletter clutter, no payment icons row on home |

---

## 6. Before you launch, check these

1. **The 30–40% claim.** Only make it where you can show a comparable shop price for the same spec, and apply it only to your factory-direct house lines. Branded items you stock (ESI, Fenix, ROCKBROS, Shyftworks, Ground Keeper) sell at or near their brand's own price, so the strip says "our house lines" on purpose. Keep 2–3 price screenshots on file.
2. **The 5–9 day shipping copy** applies to factory-direct items only. Shyftworks ships next day, and Collective vendors set their own times. Use the `custom.fulfillment` metafield switch so the wrong promise doesn't show on those.
3. **Missing specs:** riser-bar alloy grade, rise, sweep and weight, and your return window. Frame keeper specs and price stay TBD until the prototype is final.
4. **To create:** an E-Moto Carbon & Trim collection and a Frame Keepers page with the email signup. Rename Cockpit & Saddle to Cockpit & Controls.
5. **Contrast:** `#8E8E93` on `#0B0B0C` is about 6:1 and passes. Keep it off `#1B1B1E` image wells below 12px.
6. **No in-house product is for sale yet.** Copy everywhere says frame keepers are a prototype. Don't switch it to "made in-house" or show a price until you can ship them.
