# ksta-mcp 📰

mcp-name: io.github.mohammad-abbasi-sh/ksta-mcp

سرور MCP **فقط‌خواندنی** و غیررسمی برای **[ksta.de](https://www.ksta.de)** (کولنر اشتات‌انتسایگر) — روزنامهٔ روزانه با بیشترین تیراژ در منطقهٔ کلان‌شهری کلن–بن — از طریق فیدهای رسمی RSS (بدون کلید، بدون ورود) و صفحات مقالات که متن کامل آن‌ها از articleBody در JSON-LD NewsArticle صفحه می‌آید. تازه‌ترین خبرها، خبرها بر اساس بخش، جست‌وجوی کلیدواژه، خبرها بر اساس نویسنده، فهرست بخش‌ها و متن کامل مقالات. بدون کلید، بدون ورود.

> ساختهٔ محمد عباسی، بخشی از «کارخانهٔ MCP آلمان». وابسته به ksta.de نیست.

## برای ایجنت‌های هوش مصنوعی

به پیکربندی کلاینت MCP اضافه کنید (stdio):

```json
{
  "mcpServers": {
    "ksta": {
      "command": "uvx",
      "args": ["ksta-mcp==0.1.0"]
    }
  }
}
```

یا به‌صورت محلی اجرا کنید: `python -m ksta_mcp.server` (نیازمند `mcp<2` و `httpx`).

## ابزارها

| ابزار | توضیح |
|------|-------------|
| `ksta_latest` | تازه‌ترین خبرهای ksta.de (فید اصلی RSS، ۱٬۶۱۲ مورد، حدود ۱۲ روز)، جدیدترین اول — `limit` بین ۱ تا ۴۰. هر مورد عنوان، لینک مقاله، خلاصه، بخش (از مسیر لینک)، نویسنده (dc:creator — در حدود نیمی از موارد خالی)، آدرس تصویر (media:content / enclosure، image.ds.dumont.de) و زمان انتشار دارد، به‌علاوهٔ پرچم پولی‌بودن (دستهٔ content-restriction: «paid» در ۱۵ مورد از ۱٬۶۱۲ مورد فید اصلی) |
| `ksta_by_section` | تازه‌ترین خبرهای ksta.de از یک بخش (فید رسمی RSS همان بخش) — `section`: ‏`politik`‏، ‏`wirtschaft`‏، ‏`sport`‏، ‏`kultur-medien`‏، ‏`panorama`‏، ‏`koeln`‏، ‏`region`‏، ‏`1-fc-koeln`‏، ‏`fussball`‏، ‏`rhein-sieg-bonn`‏، ‏`leverkusen`‏، ‏`rhein-berg`‏، ‏`rhein-erft`‏، ‏`oberberg`‏، ‏`euskirchen-eifel`‏ یا ‏`gesundheit`‏؛ `limit` بین ۱ تا ۴۰. نه فید کوچک محله‌های کلن (کورویلر، ارنفلد، کالک و…) و bayer-04-leverkusen و verbraucher و familie بخش نیستند (هر کدام ۵ تا ۲۳ مورد؛ تجمیع‌های koeln و region آن‌ها را پوشش می‌دهند) |
| `ksta_search_news` | جست‌وجوی خبرهای ksta.de با کلیدواژه (عنوان + خلاصه + بخش + نویسنده) در فید اصلی RSS (۱٬۶۱۲ مورد، حدود ۱۲ روز) — ‏`query`‏ (مثلاً «Köln» یا «1. FC Köln»)، `limit` بین ۱ تا ۴۰. جدیدترین اول، بدون تکرار لینک |
| `ksta_by_author` | تازه‌ترین خبرهای ksta.de از یک نویسنده (فیلد dc:creator فیدها) در فید اصلی — ‏`author`‏ (مثلاً «Carolin Vogel»، تطابق زیررشته‌ای، بدون حساسیت به بزرگی و کوچکی حروف)، `limit` بین ۱ تا ۴۰. حدود نیمی از موارد فید نویسنده ندارند و هرگز تطابق نمی‌یابند |
| `ksta_sections` | بخش‌های ksta.de با آدرس فیدهای رسمی RSS آن‌ها — politik, wirtschaft, sport, kultur-medien, panorama, koeln, region, 1-fc-koeln, fussball, rhein-sieg-bonn, leverkusen, rhein-berg, rhein-erft, oberberg, euskirchen-eifel, gesundheit |
| `ksta_get_article` | متن کامل یک صفحهٔ مقالهٔ ksta.de (articleBody در JSON-LD NewsArticle صفحه، با پاراگراف‌های `<article>` رندرشده در سرور به‌عنوان جایگزین) — ‏`url`‏: یک آدرس مقالهٔ ksta.de (/politik/<slug>-<id> — آدرس مقالات KStA پسوند ‎.html‎ ندارند). عنوان، زمان انتشار، نویسنده (در خبرهای خبرگزاری بدون بایلاین «»)، بخش، متن و تعداد کلمات را برمی‌گرداند. صفحهٔ پولی (KSTA+) مقدار `paywalled: true` را فقط با خلاصه برمی‌گرداند (روی یک مقالهٔ واقعی KSTA+ به‌صورت زنده تأیید شده). آدرس‌های فید، صفحهٔ اصلی و لینک‌های خارجی رد می‌شوند |
| `ksta_health` | بررسی دسترس‌پذیری (ok / blocked / error) — یک درخواست مؤدبانه |

نمونهٔ خروجی (`ksta_latest` با `limit` برابر ۱):

```json
{"feed_title": "Kölner Stadt-Anzeiger", "total_results": 1612, "count": 1,
 "items": [
  {"title": "E-Bike jetzt zinsfrei finanzieren: Rebike 0%-Finanzierung nur im Dezember: Refurbished E-Bikes bis 67% günstiger im Sale",
   "link": "https://www.ksta.de/shoppingwelt/0-prozent-finanzierung-bei-rebike-e-bike-fahrrad-sale-ohne-zinsen-zinsfrei-15-1276298",
   "description": "Rebike Sale mit zinsloser Finanzierung: Sichern Sie sich Ihr Premium-E-Bike und zahlen Sie über Alma in bis zu 12 Monatsraten ab. Hochwertige refurbished Modelle, sofort verfügbar. Nur für kurze Zeit.",
   "published": "2026-12-10T09:28:54+00:00",
   "section": "shoppingwelt", "author": "Carolin Vogel",
   "image_url": "https://image.ds.dumont.de/2026/12/02/0ff65b4a-de9b-49e6-84ef-bd934f9cd80f.jpg?w=1200&auto=format&q=75&format=auto&s=3e6a58b96d1222f8a9c66050e92d5b5c",
   "paywalled": false},
  ...]}
```

نکته‌ها:
- سرور فیدهای رسمی **RSS** را می‌خواند — فید اصلی `https://feed.ksta.de/feed/rss/index.rss` (۱٬۶۱۲ مورد، حدود ۱۲ روز، عنوان کانال «Kölner Stadt-Anzeiger»، تأیید زنده در ۲۰۲۶-۱۲-۱۰) و شانزده فید بخش `https://feed.ksta.de/feed/rss/<section>/index.rss` (politik ‏۱۶۷‏، wirtschaft ‏۷۶‏، sport ‏۱۲۲‏، kultur-medien ‏۸۴‏، panorama ‏۴۱۸‏، koeln ‏۲۸۴‏، region ‏۴۷۲‏، 1-fc-koeln ‏۵۹‏، fussball ‏۶۲‏، rhein-sieg-bonn ‏۷۳‏، leverkusen ‏۱۱۰‏، rhein-berg ‏۸۵‏، rhein-erft ‏۶۲‏، oberberg ‏۷۰‏، euskirchen-eifel ‏۷۱‏، gesundheit ‏۲۲‏ — همه تأیید زنده در ۲۰۲۶-۱۲-۱۰).
- **فید اصلی تقریباً همهٔ موارد بخش‌ها را دارد** (هم‌پوشانی ۱۰۰٪ برای politik ‏۱۶۷ از ۱۶۷‏، wirtschaft ‏۷۶ از ۷۶‏، sport ‏۱۲۲ از ۱۲۲‏، koeln ‏۲۸۴ از ۲۸۴‏؛ region ‏۴۷۱ از ۴۷۲‏، panorama ‏۴۱۵ از ۴۱۸‏) — فیدهای بخش فیلتری روی همان حدود ۱۲ روز هستند، نه محتوای جداگانه. جست‌وجو و جست‌وجو بر اساس نویسنده پس فقط روی فید اصلی اجرا می‌شوند که تقریباً همه‌چیز را پوشش می‌دهد.
- **موارد فید نویسنده، تصویر و پرچم پولی‌بودن دارند، ولی دستهٔ موضوعی ندارند** — بخش از مسیر لینک به دست می‌آید (/politik/ ،/koeln/ ،/region/ ،/sport/ و…). حدود نیمی از موارد فید اصلی نویسندهٔ `dc:creator` دارند؛ همه تصویر `media:content` / `enclosure` دارند (image.ds.dumont.de). پرچم پولی‌بودن مقدار `<category domain="https://www.dumont.de/content-restriction">` است: «paid» در ۱۵ مورد از ۱٬۶۱۲ مورد و «free» در ۱٬۵۹۷ مورد. هر ۱٬۶۱۲ لینک نمونه‌برداری‌شدهٔ فید به ksta.de اشاره می‌کنند — هیچ لینک خارجی دیده نشد، ولی نگهبان باقی می‌ماند. آدرس مقالات KStA **پسوند ‎.html‎ ندارند** (به ‎-<digits>‎ ختم می‌شوند)؛ واکشی مقاله این را اجبار می‌کند.
- **متن مقاله، صادقانه:** صفحات ksta.de **یک بلوک JSON-LD دارند — یک ‎@graph‎ با NewsArticle** (headline, description, datePublished, articleBody به‌صورت متن ساده، isAccessibleForFree) به‌علاوهٔ گره‌های Person که شناسهٔ @id نویسنده به آن‌ها ارجاع می‌دهد. نمونه‌ها: یک مقالهٔ Politik ‏۱٬۳۴۴ کاراکتر / ۱۹۴ کلمه‏، یک مقالهٔ Shoppingwelt ‏۲٬۸۱۸ کاراکتر / ۳۸۲ کلمه‏. متن همان articleBody در JSON-LD است؛ پاراگراف‌های `<article>` رندرشده در سرور جایگزین‌اند (بلاب «Kommentare…» ابزار اشتراک‌گذاری، اعتبار «Copyright:» تصویر، افشای وابسته و تبلیغ PLUS حذف می‌شوند). نویسندهٔ JSON-LD در قطعات دارای نام یک Person است («Carolin Vogel») ولی در خبرهای خبرگزاری یک Organization است — نام سازمان نادیده گرفته می‌شود، پس خبرهای خبرگزاری نویسندهٔ «» گزارش می‌کنند. تاریخ از datePublished در JSON-LD می‌آید («2026-12-10T10:28:51+01:00») و در صورت نبود، از برچسب `<time datetime="…">` و خط سربرگ «DD.MM.YYYY · HH:MM Uhr».
- **پی‌وال (روی یک مقالهٔ واقعی KSTA+ به‌صورت زنده تأیید شده، نه مصنوعی):** مقالهٔ نمونهٔ KSTA+ مقدار isAccessibleForFree=false، articleBody خالی (۰ کاراکتر) و پرچم JSON توکار `"isPaywallVisible":true` دارد — ‏`ksta_get_article`‏ مقدار `paywalled: true` را فقط با خلاصه برمی‌گرداند، هرگز متن ساختگی. بلوک `<article>` صفحهٔ پولی فقط قطعه‌های خلاصه دارد (۷ کلمه)، پس صفحهٔ پرچم‌دار با بدنهٔ خالی در JSON-LD فقط خلاصه را برمی‌گرداند، حتی اگر پاراگراف‌های SSR وجود داشته باشند؛ صفحهٔ پرچم‌داری که articleBody در JSON-LD آن متن دارد، آن متن را به‌عنوان نمونهٔ رایگان برمی‌گرداند (با فیکسچر مصنوعی به‌صورت تست واحد پوشش داده شده).
- **بدون صفحهٔ ویدیویی:** در فید اصلی ۱٬۶۱۲ موردی هیچ لینک «/video/» پیدا نشد — شاخهٔ ویدیو وجود ندارد.
- **نکتهٔ نام:** ‏`ksta-mcp`‏ در PyPI و npm آزاد است (هر دو ۴۰۴) و رجیستری رسمی MCP هیچ سروری برای ksta.de ندارد — یک لاین کاملاً آزاد.
- داده‌ها: فیدهای عمومی RSS و صفحات مقالات ksta.de — بدون کلید، بدون ورود، فقط‌خواندنی.

## توسعه

```bash
python3 -m venv .venv && .venv/bin/pip install "mcp<2" httpx pytest
.venv/bin/pip install -e .
.venv/bin/python -m pytest tests/ -q
```

- ‏`tests/test_domain.py`‏ — آفلاین، فیدهای واقعی ضبط‌شده را تجزیه می‌کند (فید اصلی ۵ مورد شامل یک مورد پولی، Politik ‏۵ مورد) به‌علاوهٔ سه صفحهٔ مقالهٔ واقعی (Politik رایگان، KSTA+ پولی، Shoppingwelt) و فیکسچرهای مصنوعی پی‌وال
- ‏`tests/test_live.py`‏ — درخواست‌های زندهٔ محتاطانه به ksta.de

تست‌ها: ۲۳ از ۲۳ سبز (۱۴ آفلاین + ۹ زنده، ۲۰۲۶-۱۲-۱۰).

## مجوز

[PolyForm Noncommercial 1.0.0](https://polyformproject.org/licenses/noncommercial/1.0.0/) — رایگان برای استفادهٔ شخصی و غیرتجاری؛ استفادهٔ تجاری به مجوز جداگانه نیاز دارد (به LICENSE نگاه کنید).

---

ساختهٔ [محمد عباسی](https://github.com/mohammad-abbasi-sh) — [آلمانی‌باما](https://almanibama.ir) · [mabbasi.ir](https://mabbasi.ir)
