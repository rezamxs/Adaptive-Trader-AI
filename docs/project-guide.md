# راهنمای جامع فنی Adaptive Trader AI

> این سند نسخه کامل و تفصیلی مستندات فنی پروژه است که برای خلوت نگه داشتن صفحه اصلی مخزن ([README.md](../README.md)) به پوشه `docs/` منتقل شده است.

### سامانه پژوهشی معاملات الگوریتمی با خط لوله داده، یادگیری ماشین، ارزیابی زمانی و کنترل ریسک

[![Python](https://img.shields.io/badge/Python-%3E%3D3.11-3776AB?logo=python&logoColor=white)](https://www.python.org/)
[![FastAPI](https://img.shields.io/badge/FastAPI-API-009688?logo=fastapi&logoColor=white)](https://fastapi.tiangolo.com/)
[![MetaTrader 5](https://img.shields.io/badge/Market_Data-MetaTrader_5-blue)](https://www.metatrader5.com/)
[![Execution](https://img.shields.io/badge/Default_Execution-SIGNAL_ONLY-success)](#مدل-ایمنی-و-مرزهای-اجرا)
[![Core Regression CI](https://github.com/rezamxs/Adaptive-Trader-AI/actions/workflows/core-regression.yml/badge.svg?branch=main)](https://github.com/rezamxs/Adaptive-Trader-AI/actions/workflows/core-regression.yml?query=branch%3Amain)
[![License: MIT](https://img.shields.io/badge/license-MIT-blue.svg)](../LICENSE)

> [!WARNING]
> **Research software, not financial advice.** Adaptive Trader AI is a research and engineering project. It does not promise or demonstrate profitability: the current research backtests are **negative after costs** (see [Research results](#research-results-english)). Nothing here is a recommendation to trade. Trading leveraged instruments can lose more than you invest. Use it at your own risk.
>
> **نرم‌افزار پژوهشی است، نه توصیه مالی.** این پروژه سودآوری را وعده نمی‌دهد و اثبات نکرده است؛ نتایج بکتست‌های پژوهشی فعلی **پس از کسر هزینه‌ها منفی** هستند. هیچ بخشی از آن توصیه به معامله نیست و مسئولیت هر استفاده با خود کاربر است.

**[English summary](#english-summary)** | فارسی (متن اصلی)

**Adaptive Trader AI** یک سامانه پژوهشی و مهندسی برای تبدیل داده و دانش معاملاتی به فرایندهای قابل‌اندازه‌گیری، تکرارپذیر و ممیزی‌پذیر است. معماری آن اجزای دریافت داده بازار از MetaTrader 5، پالایش و ساخت دیتاست، استخراج و بازیابی دانش، آموزش و ارزیابی مدل‌های ML، بکتست هزینه‌محور، مدیریت ریسک، تولید سیگنال و داشبورد عملیاتی را از هم جدا می‌کند.

هدف سامانه صرفاً تولید یک پیش‌بینی نیست؛ هدف، حفظ زنجیره شواهد از منبع داده و تعریف برچسب تا ارزیابی خارج از نمونه، ثبت متریک‌ها و تصمیم حاکمیتی درباره مدل است. **سبز بودن تست‌ها یا عبور یک مدل از گیت‌های فنی، به‌تنهایی اثبات‌کننده مزیت معاملاتی یا سودآوری نیست.**

---

## English summary

**Adaptive Trader AI** is a research system for algorithmic-trading experiments on MetaTrader 5 data. Its goal is a traceable evidence chain, not a trading bot: a FastAPI backend with MT5 market-data providers, dataset validation and barrier labeling, purged temporal splits, baseline / logistic-regression / random-forest models with ML walk-forward, a cost-aware event-driven backtester (spread, slippage, commission), a model registry with promotion gates, a BM25 knowledge base with human approval of extracted rules, and a Persian single-page dashboard.

- **Execution is off by default:** `EXECUTION_MODE=SIGNAL_ONLY`, `DEMO_TRADING_ENABLED=false`. Live trading is out of scope.
- **Rules are not approved:** all 52 records in [`docs/strategy/rule_registry.json`](strategy/rule_registry.json) are `UNAPPROVED`.

<a id="research-results-english"></a>
**Research results.** The Phase P2.1 purged walk-forward backtest ([`artifacts/reports/phase-p2.1-threshold-summary.csv`](../artifacts/reports/phase-p2.1-threshold-summary.csv)) loses money after costs at every tested probability threshold (0.25, 0.45, 0.50, 0.55): the win rate is 32–38% and net P&L is negative in all four runs. Passing tests or promotion gates is not evidence of a trading edge.

**Quick start (Windows, PowerShell)**: needs Python ≥ 3.11 (the lock file and CI use 3.14) and, for real market data, the MetaTrader 5 desktop terminal:

```powershell
git clone https://github.com/rezamxs/Adaptive-Trader-AI.git
cd Adaptive-Trader-AI
py -3.14 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements-lock.txt
Copy-Item .env.example .env   # set API_TOKEN, METRIC_SIGNING_KEY, DATABASE_URL, MT5_PATH, MT5_SERVER
$env:ALEMBIC_DATABASE_URL = "sqlite:///C:/absolute/path/to/Adaptive-Trader-AI/adaptive_trader.db"  # same DB as DATABASE_URL
python -m alembic upgrade head
python -m backend.app.main     # dashboard: http://127.0.0.1:8000/dashboard, API docs: /docs
python -m pytest backend/tests -q
```

Licensed under the [MIT License](../LICENSE). The detailed documentation below is in Persian.

---

## وضعیت و دامنه فعلی

| حوزه | وضعیت پیاده‌سازی |
|---|---|
| دریافت داده بازار | اتصال MT5 با لایه Provider، کنترل تازگی داده و اعتبارسنجی زمان |
| تحقیق داده و ویژگی‌ها | اعتبارسنجی OHLC، مهندسی ویژگی و ساخت دیتاست نسخه‌دار |
| برچسب‌گذاری | Barrier Labeling فعلی برای موفقیت سناریوی BUY |
| تقسیم زمانی | تقسیم Train / Validation / Test با Purge در مرزها |
| یادگیری ماشین | Baseline، Logistic Regression و Random Forest |
| ارزیابی مدل | متریک‌های مستقل Validation و Test و ارزیابی ML Walk-Forward |
| حاکمیت مدل | ثبت نسخه، کنترل یکپارچگی متریک‌ها و گیت Promotion |
| بکتست | موتور رویدادمحور با مدل‌سازی Spread، Slippage و Commission |
| ارزیابی استراتژی | Strategy Walk-Forward با Foldهای ثبت‌شده در دیتابیس |
| دانش معاملاتی | Parser چندفرمتی، ذخیره Chunk، جست‌وجوی BM25 و گردش‌کار تأیید انسانی |
| پایش بازار | Worker پس‌زمینه با چرخه‌های قابل ممیزی و تولید سیگنال |
| اجرای سفارش | Executor دمو به‌صورت مجزا و پشت گیت‌های ایمنی؛ در پیکربندی فعلی غیرفعال |

**وضعیت قواعد استخراج‌شده:** رجیستری فعلی شامل ۵۲ رکورد با وضعیت UNAPPROVED است. این رکوردها به‌معنای استراتژی تأییدشده یا فعال نیستند و تا تصمیم صریح انسانی نباید مبنای اجرای معاملاتی قرار گیرند.

## اصول طراحی

- **Fail-Closed:** نبود اطلاعات حساب، قیمت، مشخصات قرارداد، وضعیت اتصال یا شواهد معتبر باید به رد عملیات منجر شود؛ نه جایگزینی مقادیر گمشده با صفر یا داده ساختگی.
- **Temporal Integrity:** آموزش و ارزیابی باید ترتیب زمانی را رعایت کنند؛ برچسب‌های دارای افق آینده نباید نتیجه پنجره OOS را به بخش آموزش نشت دهند.
- **Evidence-Based Governance:** متریک‌ها، مدل، دیتاست و شواهد Walk-Forward باید قابل ردیابی و بازبینی باشند.
- **Human Approval:** استخراج دانش، تفسیر قانون و فعال‌سازی استراتژی سه مرحله متفاوت‌اند. استخراج یک قانون به‌معنای تصویب آن نیست.
- **Separation of Concerns:** دریافت داده، سیگنال‌دهی، ارزیابی ریسک، بکتست و ارسال سفارش در ماژول‌های جداگانه نگهداری می‌شوند.
- **Reproducibility:** نسخه وابستگی‌ها، دیتاست، تنظیمات ارزیابی و خروجی متریک‌ها باید برای بازتولید نتیجه ثبت شوند.

---

## معماری نرم‌افزار

سامانه از یک Backend مبتنی بر FastAPI و یک داشبورد تک‌صفحه‌ای فارسی (HTML/CSS/JavaScript) استفاده می‌کند. Frontend مبتنی بر React یا Next.js نیست.

    Adaptive-Trader-AI/
    ├── backend/
    │   ├── app/
    │   │   ├── api/v1/endpoints/   # REST API
    │   │   ├── core/               # تنظیمات، احراز هویت، امنیت و یکپارچگی متریک‌ها
    │   │   ├── db/                 # Engine، Session و راه‌اندازی پایگاه داده
    │   │   ├── models/             # مدل‌های ORM و رکوردهای دامنه
    │   │   ├── schemas/            # قراردادهای ورودی/خروجی و اعتبارسنجی
    │   │   ├── services/
    │   │   │   ├── market_data/    # Providerهای MT5 و داده آزمایشی
    │   │   │   ├── knowledge/      # Parser، استخراج، ذخیره و بازیابی دانش
    │   │   │   ├── dataset/        # Feature Engineering، Labeling و Dataset Pipeline
    │   │   │   ├── ml/             # Trainer، Evaluator، Registry و ML Walk-Forward
    │   │   │   ├── backtest/       # موتور بکتست، متریک‌ها و Strategy Walk-Forward
    │   │   │   ├── risk/           # Risk Engine، Position Sizing و Circuit Breaker
    │   │   │   ├── signal/         # تولید سیگنال و کنترل Idempotency
    │   │   │   ├── worker/         # پایش پیوسته بازار و چرخه‌های پردازش
    │   │   │   └── execution/      # Executor مستقل و محدود دمو
    │   │   └── main.py             # FastAPI، Lifespan و سرو داشبورد
    │   └── tests/
    │       ├── unit/
    │       ├── integration/
    │       ├── security/
    │       └── data_ml/
    ├── frontend/index.html
    ├── frontend/app.js
    ├── migrations/                 # زنجیره مهاجرت‌های Alembic
    ├── docs/                       # معماری، پروتکل ارزیابی، ممیزی و محدودیت‌ها
    ├── reports/                    # گزارش‌های پژوهشی و ممیزی
    ├── data/                       # داده خام و پردازش‌شده
    ├── artifacts/                  # مدل‌ها و خروجی گزارش‌ها
    ├── .agents/skills/             # مهارت‌ها و دانش مهندسی پروژه
    ├── requirements-lock.txt       # قفل نسخه‌های وابستگی
    └── pyproject.toml

### مسیر سطح‌بالای پردازش

    MT5 / Historical Data
            │
            ▼
    Market Data Provider
            │  timestamp, symbol, freshness, OHLC validation
            ▼
    Dataset Pipeline ─────── Knowledge Ingestion / Rule Registry
            │                              │
            ▼                              ▼
    Features + Barrier Labels        Human Review / Approval
            │                              │
            ▼                              │
    Temporal Train / Validation / Test     │
            │                              │
            ▼                              ▼
    Model Training + ML Walk-Forward   Approved Strategy Rules
            │                              │
            ▼                              │
    Model Registry                       │
            │                              │
            └──────────────┬───────────────┘
                           ▼
                 Signal / Risk Assessment
                           │
                ┌──────────┴──────────┐
                ▼                     ▼
           SIGNAL_ONLY         Research Backtesting
        (current worker mode)   + Strategy Walk-Forward

این نمودار نمای معماری است، نه تضمین فعال بودن همه مسیرها در Runtime. مسیر پایش بازار فعلی به‌صورت سخت‌گیرانه در SIGNAL_ONLY اجرا می‌شود.

---

## خط لوله داده و یادگیری ماشین

### ۱. Market Data و کیفیت داده

لایه market_data قرارداد مشترکی برای Provider داده تعریف می‌کند و پیاده‌سازی MT5 را از منطق مدل و API جدا نگه می‌دارد. Provider شامل کنترل هم‌زمانی فراخوانی‌های کتابخانه MT5، خواندن مشخصات نماد و قرارداد، دریافت کندل و Quote و بررسی تازگی داده است.

زمان‌های Epoch دریافتی از MT5 به‌صورت صریح مدیریت می‌شوند. برای سرور پیکربندی‌شده YourBroker-MT5، اختلاف ساعت اندازه‌گیری‌شده در تنظیمات سرور اعمال می‌شود؛ این اصلاح، Offset عمومی برای همه بروکرها یا همه سرورها نیست. داده با زمان نامعتبر، آینده‌دار، کهنه یا ناسازگار با نماد مورد انتظار نباید وارد تصمیم‌گیری شود.

### ۲. Dataset و Labeling

DatasetPipeline داده خام را پیش از ساخت ویژگی‌ها بررسی می‌کند؛ از جمله وجود ستون‌های OHLC، شاخص زمانی، مثبت و متناهی بودن قیمت‌ها و سازگاری High/Low با Open/Close.

BarrierLabeler فعلی، مسئله مشخصی را برچسب‌گذاری می‌کند: آیا قیمت در افق زمانی تعریف‌شده به Take Profit می‌رسد، پیش از آنکه Stop Loss لمس شود؟ ورود BUY با درنظرگرفتن هزینه Spread محاسبه می‌شود و در برخورد مبهم هم‌زمان TP و SL، برچسب محافظه‌کارانه منفی در نظر گرفته می‌شود. Spread تاریخی هر کندل، در صورت وجود و اعتبار، بر Spread پیش‌فرض اولویت دارد.

**محدودیت مهم:** این Labeler فعلی، طبقه‌بند موفقیت سناریوی BUY است؛ خروجی آن یک طبقه‌بند عمومی BUY/SELL نیست و نباید به‌عنوان سیگنال SELL تعبیر شود.

تقسیم داده بر اساس زمان انجام می‌شود. برای جلوگیری از هم‌پوشانی افق برچسب‌گذاری با مرز ارزیابی، پنجره‌های Purge در مرزهای Train، Validation و Test اعمال می‌شوند. ویژگی‌ها و تبدیل‌ها نیز باید بدون استفاده از اطلاعات آینده محاسبه شوند.

### ۳. Training و ارزیابی زمانی

مدل‌های پایه پروژه شامل Baseline، Logistic Regression و Random Forest هستند. در ثبت نتایج، متریک‌های Train، Validation و Test از یکدیگر تفکیک می‌شوند؛ امتیاز Validation جایگزین Test مستقل نیست.

ماژول ML Walk-Forward در هر Fold یک مدل تازه و یک Baseline تازه آموزش می‌دهد و سپس آن‌ها را روی پنجره زمانی بعدی ارزیابی می‌کند:

- پنجره‌های OOS به ترتیب زمانی و بدون هم‌پوشانی ارزیابی می‌شوند.
- مرز آموزش با Purge حداقل برابر افق Label از پنجره آزمون فاصله می‌گیرد.
- Embargo اضافه نیز بین انتهای آموزش و شروع OOS اعمال می‌شود.
- Scaler فقط روی بخش آموزش همان Fold Fit می‌شود.
- Threshold در ارزیابی فعلی ثابت و برابر ۰٫۵ است؛ روی OOS تنظیم نمی‌شود.
- متریک Foldها، متریک Baseline، مرزهای زمانی و موقعیتی، Fingerprint دیتاست، ویژگی‌ها و پارامترهای مدل در Payload شواهد ثبت می‌شوند.

### ۴. Model Registry و Promotion

ModelRegistry وضعیت Candidate و Active را مدیریت می‌کند و Promotion را به عبور از گیت‌های کمی و یکپارچگی شواهد وابسته می‌سازد. گیت‌های کد فعلی شامل موارد زیر هستند:

- حداقل تعداد نمونه برای Validation و Test مستقل؛
- حداقل ROC-AUC تعریف‌شده در تنظیمات Registry و حداکثر Brier Score؛
- شواهد Walk-Forward ساختاری معتبر؛
- برای ارزیابی استراتژی: Foldها و تعداد معاملات کافی، سود خالص مثبت پس از هزینه‌ها، Profit Factor بزرگ‌تر از ۱ و Drawdown در محدوده مجاز؛
- ثبت هزینه‌های Spread، Slippage و Commission؛
- کنترل تطابق متریک‌های ذخیره‌شده با Artifact و Digest مربوط به مدل.

Digest متریک‌ها با HMAC-SHA256 و در صورت تنظیم METRIC_SIGNING_KEY امضا می‌شود. اگر کلید تنظیم نشود، سامانه به SHA-256 معمولی تنزل می‌کند که برای تشخیص خرابی تصادفی مفید است، اما در برابر نویسنده‌ای که قادر به تغییر دیتابیس و محاسبه مجدد Digest باشد، اثبات دست‌کاری‌ناپذیری رمزنگاری‌شده فراهم نمی‌کند.

---

## بکتست و ارزیابی استراتژی

RealisticBacktestEngine یک موتور رویدادمحور مبتنی بر کندل است. در محاسبات، موارد زیر لحاظ می‌شوند:

- Spread و Slippage با پارامترهای قابل تنظیم؛
- Commission بر اساس حجم معامله؛
- مشخصات اقتصادی قرارداد، Tick Size و Tick Value در صورت دسترسی؛
- محدودیت‌های حجم و گام لات؛
- جهت اجرای خرید و فروش با توجه به مبنای قیمت Bid در داده OHLC؛
- بستن پوزیشن بازمانده در آخرین کندل با علت END_OF_DATA.

Strategy Walk-Forward از یک مسیر مستقل استفاده می‌کند: Foldهای زمانی با همان موتور بکتست اجرا و به‌صورت رکوردهای BacktestRun ذخیره می‌شوند. رکورد تجمیعی، مشخصات Foldها و Fingerprint دیتاست را نگه می‌دارد تا Registry بتواند منشأ شواهد را هنگام اتصال و Promotion دوباره بررسی کند.

**محدودیت مدل هزینه:** بکتست OHLC فعلی از پارامتر Spread قابل تنظیم استفاده می‌کند و معادل شبیه‌سازی کامل Spread شناور Tick-by-Tick نیست. کیفیت نتیجه به کیفیت داده تاریخی، مشخصات واقعی قرارداد، لغزش، کمیسیون و تطابق تنظیمات با حساب هدف وابسته است.

---

## دانش معاملاتی و حاکمیت قواعد

لایه Knowledge برای ورود و بازیابی دانش از فایل‌های PDF، DOCX، TXT/Markdown، CSV و XLSX طراحی شده است. Parserها متن و اطلاعات محل منبع را استخراج می‌کنند؛ پردازش سند، ذخیره Chunkها، استخراج قواعد و بازیابی در سرویس‌های جداگانه قرار دارند.

قابلیت‌های موجود:
- محدودیت اندازه فایل و ایمن‌سازی نام فایل در مسیر ذخیره‌سازی؛
- نگهداری محتوای سند و Chunkهای قابل جست‌وجو؛
- شناسه و هش محتوا برای تشخیص ورودی تکراری؛
- بازیابی مبتنی بر Okapi BM25 و گسترش واژگان فارسی/انگلیسی؛
- نگهداری مرجع صفحه یا محل منبع برای بازبینی؛
- وضعیت مستقل برای استخراج، ابهام‌زدایی و تأیید انسانی.

OCR در پیکربندی فعلی به‌صورت پیش‌فرض خاموش است. بنابراین استخراج متن دیجیتال از PDF را نباید با OCR کامل اسناد اسکن‌شده یا فهم قطعی نمودارها و تصاویر یکسان دانست.

تمام 52 رکورد رجیستری فعلی ([`docs/strategy/rule_registry.json`](strategy/rule_registry.json)) UNAPPROVED هستند. تا زمانی که کاربر هر قانون را بازبینی و تأیید نکرده باشد، آن قانون نباید وارد استراتژی فعال شود.

---

## Worker، API و داشبورد

Worker در چرخه عمر FastAPI راه‌اندازی می‌شود و مسئول پایش بازار، تشخیص کندل بسته‌شده جدید، ارزیابی تازگی داده، اجرای مسیر سیگنال و ثبت چرخه‌های پردازش است. برای جلوگیری از پردازش تکراری، کلید کندل و منطق Idempotency استفاده می‌شود.

وضعیت عملیاتی در چند بُعد گزارش می‌شود:
- **Liveness:** آیا فرایند Worker و Heartbeat آن زنده است؟
- **Service Readiness:** آیا زیرساخت Worker برای پردازش آماده است؟
- **Market Data Readiness:** آیا اتصال و Quote تازه در دسترس‌اند؟
- **Trading Readiness:** آیا شروط لازم برای ارزیابی و تولید سیگنال برقرارند؟

نقطه‌های ورود اصلی:

| مسیر | کاربرد |
|---|---|
| / و /dashboard | داشبورد فارسی |
| /health | وضعیت سلامت و تفکیک Readiness |
| /docs | مستندات Swagger / OpenAPI |
| /api/v1 | REST API |

درخواست‌های تغییردهنده وضعیت به هدر X-API-TOKEN نیاز دارند. توکن از تنظیمات API_TOKEN خوانده می‌شود. اگر این مقدار خالی باشد، برنامه یک توکن تصادفی در شروع فرایند تولید می‌کند و آن را در لاگ نمی‌نویسد؛ برای استفاده عملی از داشبورد، مقدار پایدار و محرمانه‌ای در فایل .env تنظیم کنید. داشبورد توکن واردشده را فقط در حافظهٔ همان صفحه نگه می‌دارد و پس از Reload باید دوباره وارد شود.

---

## مدل ایمنی و مرزهای اجرا

پیکربندی پایه پروژه عمداً محافظه‌کارانه است:

| کنترل | مقدار پیش‌فرض |
|---|---|
| EXECUTION_MODE | SIGNAL_ONLY |
| DEMO_TRADING_ENABLED | False |
| DEBUG | False |
| اجرای LIVE | ممنوع و خارج از معماری مجاز |

Worker پایش بازار فقط در حالت SIGNAL_ONLY و با غیرفعال بودن Demo Trading اجرا می‌شود. Executor دمو ماژولی مستقل است و پیش از هر تلاش اجرایی، حساب، سرور، اتصال، وضعیت توقف اضطراری، Quote، مشخصات نماد و ریسک را دوباره بررسی می‌کند. وجود این ماژول به‌معنای مجاز بودن اجرای سفارش نیست.

این README هیچ مجوزی برای فعال‌سازی معامله دمو یا واقعی ایجاد نمی‌کند. تنظیمات ایمنی را برای دور زدن تست یا گیت‌های ریسک تغییر ندهید.

---

## نصب و راه‌اندازی در Windows

### پیش‌نیازها

- Windows 10/11
- Python 3.11 یا بالاتر
- MetaTrader 5 Desktop برای دریافت داده واقعی از ترمینال
- دسترسی محلی به مخزن و امکان نصب وابستگی‌های Python

فایل requirements-lock.txt نسخه‌های دقیق وابستگی‌های Runtime و ابزار تست را قفل می‌کند و برای محیط Windows x64 با Python 3.14.4 تولید شده است. این Lockfile را با نسخه‌های دیگر Python یا سیستم‌عامل، بدون بررسی سازگاری Wheelها، معادل یک محیط کاملاً بازتولیدپذیر تلقی نکنید.

### ۱. ساخت محیط Python و نصب وابستگی‌ها

    py -3.14 -m venv .venv
    .\.venv\Scripts\Activate.ps1
    python -m pip install --upgrade pip
    python -m pip install -r requirements-lock.txt

اگر Python 3.14 نصب نیست، از یک محیط پشتیبانی‌شده با Python حداقل 3.11 استفاده کنید و سازگاری نسخه‌های قفل‌شده را بررسی کنید.

### ۲. ساخت فایل تنظیمات

    Copy-Item .env.example .env

فایل .env را باز کنید و حداقل موارد زیر را متناسب با محیط خود تنظیم کنید:

- DATABASE_URL: مسیر دیتابیس مورد استفاده برنامه؛
- API_TOKEN: یک Secret تصادفی و محرمانه برای درخواست‌های تغییردهنده وضعیت؛
- METRIC_SIGNING_KEY: کلید مستقل و تصادفی برای HMAC متریک‌ها؛
- MT5_PATH و MT5_SERVER: مسیر ترمینال و نام دقیق سرور MT5.

برای تولید Secret تصادفی می‌توانید از دستور زیر استفاده کنید و خروجی را مستقیماً در فایل .env قرار دهید:

    python -c "import secrets; print(secrets.token_urlsafe(32))"

برای API_TOKEN و METRIC_SIGNING_KEY دو مقدار جداگانه تولید کنید. فایل .env و Secretهای واقعی را در Git Commit نکنید.

### ۳. اجرای Migrationها

Alembic در این پروژه مقصد دیتابیس را حدس نمی‌زند. قبل از اجرای Migration باید متغیر ALEMBIC_DATABASE_URL را صریحاً روی همان دیتابیسی تنظیم کنید که DATABASE_URL برنامه به آن اشاره می‌کند.

نمونه برای یک دیتابیس SQLite با مسیر مطلق:

    $env:ALEMBIC_DATABASE_URL = "sqlite:///C:/absolute/path/to/Adaptive-Trader-AI/adaptive_trader.db"
    python -m alembic upgrade head

مطمئن شوید مقدار DATABASE_URL در فایل .env دقیقاً به همان فایل دیتابیس اشاره می‌کند. این کنترل عمدی است تا اجرای تصادفی Migration روی دیتابیس اشتباه رخ ندهد.

**هشدار:** Migration پایه هنگام downgrade base مخرب است و جداول و داده‌ها را حذف می‌کند. این دستور را روی دیتابیس دارای داده اجرا نکنید. برای بررسی Migrationها فقط از دیتابیس موقت و ایزوله استفاده کنید.

### ۴. اجرای Backend و داشبورد

    python -m backend.app.main

سپس:

- داشبورد: http://127.0.0.1:8000/dashboard
- سلامت سرویس: http://127.0.0.1:8000/health
- مستندات API: http://127.0.0.1:8000/docs

برای استفاده از عملیات تغییردهنده وضعیت در داشبورد، توکن تنظیم‌شده در API_TOKEN را از دکمه «توکن API» وارد کنید.

---

## تست، CI و بازتولیدپذیری

اجرای کامل تست‌های Backend:

    python -m pytest backend/tests -q

اجرای تست‌ها همراه با جزئیات:

    python -m pytest backend/tests -v

بررسی Compile و Import ماژول‌ها:

    python -m compileall -q backend migrations

Workflow گیت‌هاب در .github/workflows/core-regression.yml مجموعه کامل تست‌های Backend را اجرا می‌کند، ماژول‌ها را Compile/Import می‌کند و Migration را روی دیتابیس SQLite موقت می‌آزماید. CI روی دو Runner اجرا می‌شود: Ubuntu و Windows، هر دو با Python 3.14 و نصب دقیق وابستگی‌ها از requirements-lock.txt (روی Windows پکیج MetaTrader5 هم نصب می‌شود). تست‌هایی که به ترمینال واقعی MT5 وابسته‌اند، در هر دو محیط به‌صورت شرطی Skip می‌شوند؛ بنابراین CI سبز، جایگزین اعتبارسنجی عملیاتی روی Windows و ترمینال MT5 واقعی نیست.

برای بررسی نتیجه جاری، از صفحه [GitHub Actions](https://github.com/rezamxs/Adaptive-Trader-AI/actions/workflows/core-regression.yml) استفاده کنید. وضعیت Badge بالای README به شاخه main متصل است.

---

## محدودیت‌های شناخته‌شده و کارهای باز

این موارد باید پیش از اتکا به خروجی سامانه در هر تصمیم معاملاتی در نظر گرفته شوند:

1. **عدم اثبات سودآوری:** عبور از تست‌ها یا Promotion Gate، اثبات‌کننده وجود Edge پایدار در بازار نیست. بکتست پژوهشی فاز P2.1 ([`artifacts/reports/phase-p2.1-threshold-summary.csv`](../artifacts/reports/phase-p2.1-threshold-summary.csv)) در هر چهار آستانه‌ی آزموده‌شده (0.25، 0.45، 0.50 و 0.55) پس از کسر هزینه‌ها زیان خالص داشته و نرخ برد آن بین ۳۲ تا ۳۸ درصد بوده است. نتایج باید روی داده خارج از نمونه و با هزینه واقعی مستقل ارزیابی شوند.
2. **عدم تقارن برچسب‌ها:** Barrier Labeling فعلی برای سناریوی BUY است؛ مسیر SELL و تعریف هدف متناظر هنوز مسئله جداگانه‌ای است.
3. **Embargo در Split ایستا:** مسیر Static Dataset Split دارای Purge است؛ وجود Embargo مستقل در این مسیر هنوز به‌عنوان یک شکاف طراحی/تصمیم ثبت شده است. این موضوع را با Purge و Embargo پیاده‌سازی‌شده در ML Walk-Forward اشتباه نگیرید.
4. **Spread بکتست:** مدل OHLC فعلی، معادل اجرای Tick-by-Tick با Spread تاریخی شناور نیست و ممکن است در دوره‌های خبر یا نقدشوندگی پایین، هزینه واقعی را کم‌برآورد کند.
5. **اعتبارسنجی MT5 در CI:** job ویندوز فعال شده و سبز است، اما ترمینال واقعی بروکر داخل CI اجرا نمی‌شود؛ تست‌های وابسته به ترمینال در CI خود-skip هستند و اعتبارسنجی کامل آن‌ها در محیط عملیات با ترمینال واقعی انجام می‌شود.
6. **کلید امضای متریک‌ها:** بدون METRIC_SIGNING_KEY، Digest از نوع SHA-256 معمولی است و در برابر مهاجم دارای دسترسی نوشتن به دیتابیس، امضای ضد دست‌کاری محسوب نمی‌شود (هشدار صریح در startup ثبت می‌شود).
7. **قواعد تأییدنشده:** 52 قانون فعلی هنوز UNAPPROVED هستند و نباید خودکار فعال یا به استراتژی اجرایی تبدیل شوند.

**بسته‌شده‌های اخیر (برای جلوگیری از بازگشت ادعاهای قدیمی):**

- **NaN/±Infinity در اعتبارسنجی شواهد ML Walk-Forward** (Hardening Defect سابق): در نقطهٔ گلوگاه `verify_ml_walk_forward_payload` بسته شد — هر مقدار عددی fold و aggregate باید finite و در بازهٔ [0,1] باشد؛ تست‌های پارامتری در `test_buglist_21_46.py` این قرارداد را pin کرده‌اند (2026-11-06).
- **اتصال شواهد ML Walk-Forward به Run پایدار:** از طریق جدول `ml_walk_forward_runs` (migration 20261104_mlwfr) بسته شده — اتصال شواهد فقط با یک evaluation پایدارشده و digest-تأییدشده ممکن است.
- **Windows CI:** job ویندوز در `core-regression.yml` فعال است و روی شاخه `main` اجرا می‌شود.

جزئیات معماری، پروتکل‌ها و گزارش‌های فنی در اسناد زیر نگهداری می‌شوند:

- [معماری سامانه](architecture.md)
- [پروتکل ارزیابی مدل](core-model-evaluation-protocol.md)
- [ممیزی هدف و Label](core-model-target-audit.md)
- [محدودیت‌های فنی](limitations.md)
- [گزارش تست‌ها](testing.md)
- [مشخصات استراتژی‌ها](strategy/strategy_spec.md)
- [رجیستری قواعد](strategy/rule_registry.json)
- [نقشه کتابخانه‌ها و مهارت ML](engineering/ml-library-map.md)
- [حافظه مرجع پروژه](PROJECT_MEMORY.md)

---

## مسئولیت استفاده

Adaptive Trader AI یک پروژه پژوهشی و مهندسی نرم‌افزار است، نه توصیه سرمایه‌گذاری یا تضمین بازده. هر خروجی مدل، سیگنال یا بکتست تابع کیفیت داده، فرض‌های هزینه، مشخصات بروکر و محدودیت‌های مستندشده است. استفاده از حساب واقعی و فعال‌سازی مسیرهای اجرایی خارج از دامنه مجاز فعلی پروژه است.

نتایج گذشته، چه در بکتست و چه در اجرای آزمایشی، تضمینی برای نتایج آینده نیست. معامله در بازارهای اهرمی می‌تواند به زیانی بیش از سرمایه اولیه منجر شود.

---

## مجوز

این پروژه تحت [مجوز MIT](../LICENSE) منتشر شده است. مجوز MIT نرم‌افزار را «همان‌گونه که هست» و بدون هیچ ضمانتی ارائه می‌کند.
