# Adaptive Trader AI

### سامانه پژوهشی معاملات الگوریتمی با خط لوله داده، یادگیری ماشین، ارزیابی زمانی و کنترل ریسک

[![Python](https://img.shields.io/badge/Python-%3E%3D3.11-3776AB?logo=python&logoColor=white)](https://www.python.org/)
[![FastAPI](https://img.shields.io/badge/FastAPI-API-009688?logo=fastapi&logoColor=white)](https://fastapi.tiangolo.com/)
[![MetaTrader 5](https://img.shields.io/badge/Market_Data-MetaTrader_5-blue)](https://www.metatrader5.com/)
[![Execution](https://img.shields.io/badge/Default_Execution-SIGNAL_ONLY-success)](#مدل-ایمنی-و-مرزهای-اجرا)
[![Core Regression CI](https://github.com/rezamxs/Adaptive-Trader-AI/actions/workflows/core-regression.yml/badge.svg?branch=main)](https://github.com/rezamxs/Adaptive-Trader-AI/actions/workflows/core-regression.yml?query=branch%3Amain)
[![License: MIT](https://img.shields.io/badge/license-MIT-blue.svg)](LICENSE)

> [!WARNING]
> **Research software, not financial advice.** Adaptive Trader AI is a research and engineering project. It does not promise or demonstrate profitability: the current research backtests are **negative after costs** (see [Research results](#research-results-english)). Nothing here is a recommendation to trade. Trading leveraged instruments can lose more than you invest. Use it at your own risk.
>
> **نرم‌افزار پژوهشی است، نه توصیه مالی.** این پروژه سودآوری را وعده نمی‌دهد و اثبات نکرده است؛ نتایج بکتست‌های پژوهشی فعلی **پس از کسر هزینه‌ها منفی** هستند. هیچ بخشی از آن توصیه به معامله نیست و مسئولیت هر استفاده با خود کاربر است.

**[English summary](#english-summary)** | فارسی (متن اصلی) | **[راهنمای کامل فنی](docs/project-guide.md)**

**Adaptive Trader AI** یک سامانه پژوهشی و مهندسی برای تبدیل داده و دانش معاملاتی به فرایندهای قابل‌اندازه‌گیری، تکرارپذیر و ممیزی‌پذیر است. هدف سامانه حفظ زنجیره شواهد از دریافت داده بازار (MetaTrader 5) و تعریف برچسب تا ارزیابی خارج از نمونه، ثبت متریک‌ها و کنترل ریسک است. **سبز بودن تست‌ها یا عبور یک مدل از گیت‌های فنی، به‌تنهایی اثبات‌کننده مزیت معاملاتی یا سودآوری نیست.**

---

## English summary

**Adaptive Trader AI** is a research platform for algorithmic-trading experiments on MetaTrader 5 data. It separates market-data ingestion, dataset validation and barrier labeling, purged temporal splits, baseline / logistic-regression / random-forest models with ML walk-forward, cost-aware event-driven backtesting (spread, slippage, commission), a model registry with promotion gates, a BM25 knowledge base with human rule review, and a Persian single-page dashboard.

- **Execution is off by default:** `EXECUTION_MODE=SIGNAL_ONLY`, `DEMO_TRADING_ENABLED=false`. Live trading is out of scope.
- **Rules are not approved:** all 52 records in [`docs/strategy/rule_registry.json`](docs/strategy/rule_registry.json) are `UNAPPROVED`.

<a id="research-results-english"></a>
**Research results.** The Phase P2.1 purged walk-forward backtest ([`artifacts/reports/phase-p2.1-threshold-summary.csv`](artifacts/reports/phase-p2.1-threshold-summary.csv)) loses money after costs at every tested probability threshold (0.25, 0.45, 0.50, 0.55), with a 32 to 38% win rate and negative net P&L in all four runs.

---

## معماری و مسیر پردازش

```mermaid
flowchart TD
    MT5["MetaTrader 5 / Historical OHLC"] --> MDP["Market Data Provider<br/>(Freshness & Timestamp Validation)"]
    MDP --> DSP["Dataset Pipeline<br/>(Features, Barrier Labels, Purged Splits)"]
    DSP --> ML["ML Training & Walk-Forward<br/>(Baseline, Logistic Regression, Random Forest)"]
    ML --> REG["Model Registry<br/>(Promotion Gates & HMAC Metric Digest)"]

    KB["Knowledge Base (BM25)<br/>PDF / DOCX / CSV / XLSX"] --> HR["Human Review<br/>(52 Rules: UNAPPROVED)"]
    HR --> SIG

    REG --> SIG["Signal & Risk Engine<br/>(Position Sizing & Circuit Breaker)"]
    SIG --> WRK["Market Worker<br/>(Default: SIGNAL_ONLY)"]
    SIG --> BT["Event-Driven Backtester<br/>(Spread, Slippage, Commission)"]
```

*این نمودار نمای معماری است و به‌معنای فعال بودن اجرای سفارش در زمان اجرا نیست؛ مسیر پایش بازار به‌صورت سخت‌گیرانه روی `SIGNAL_ONLY` قفل شده است.*

---

## وضعیت و دامنه فعلی

| حوزه | وضعیت پیاده‌سازی |
|---|---|
| دریافت داده بازار | لایه Provider برای MT5 با کنترل هم‌زمانی، تازگی داده و اعتبارسنجی زمان |
| دیتاست و برچسب‌گذاری | اعتبارسنجی OHLC، مهندسی ویژگی، Barrier Labeling برای سناریوی BUY و تقسیم زمانی با Purge |
| یادگیری ماشین و حاکمیت | Baseline، Logistic Regression، Random Forest، ارزیابی ML Walk-Forward و Model Registry با گیت Promotion |
| بکتست هزینه‌محور | موتور رویدادمحور با Spread، Slippage و Commission به همراه Strategy Walk-Forward |
| دانش معاملاتی | Parser چندفرمتی، جست‌وجوی Okapi BM25 و رجیستری ۵۲ قاعده با وضعیت `UNAPPROVED` |
| API و داشبورد | بک‌اند FastAPI، Worker پس‌زمینه و داشبورد تک‌صفحه‌ای فارسی (بدون React/Next.js) |

---

## مدل ایمنی و مرزهای اجرا

| کنترل | مقدار پیش‌فرض |
|---|---|
| `EXECUTION_MODE` | `SIGNAL_ONLY` |
| `DEMO_TRADING_ENABLED` | `False` |
| `DEBUG` | `False` |
| اجرای LIVE | ممنوع و خارج از معماری مجاز |

درخواست‌های تغییردهنده وضعیت در API به هدر `X-API-TOKEN` (خوانده‌شده از `API_TOKEN`) نیاز دارند. داشبورد توکن واردشده را فقط در حافظهٔ همان صفحه نگه می‌دارد و پس از بارگذاری مجدد باید دوباره وارد شود.

---

## نصب و اجرای سریع (Windows / PowerShell)

پیش‌نیازها: Windows 10/11، Python 3.11 یا بالاتر (فایل قفل `requirements-lock.txt` و CI با Python 3.14 تأیید شده‌اند) و ترمینال MetaTrader 5 برای دریافت داده واقعی.

```powershell
git clone https://github.com/rezamxs/Adaptive-Trader-AI.git
cd Adaptive-Trader-AI
py -3.14 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements-lock.txt
Copy-Item .env.example .env
# مقادیر API_TOKEN، METRIC_SIGNING_KEY، DATABASE_URL، MT5_PATH و MT5_SERVER را تنظیم کنید
$env:ALEMBIC_DATABASE_URL = "sqlite:///C:/absolute/path/to/Adaptive-Trader-AI/adaptive_trader.db"
python -m alembic upgrade head
python -m backend.app.main
```

- داشبورد فارسی: `http://127.0.0.1:8000/dashboard`
- وضعیت سلامت و تفکیک Readiness: `http://127.0.0.1:8000/health`
- مستندات OpenAPI: `http://127.0.0.1:8000/docs`

نمونهٔ بررسی وضعیت سرویس پس از اجرا:

```powershell
Invoke-RestMethod http://127.0.0.1:8000/health
```

برای فراخوانی endpointهای تغییردهندهٔ وضعیت (مانند اجرای بکتست یا آموزش مدل)، هدر `X-API-TOKEN` را با مقدار `API_TOKEN` تنظیم‌شده در `.env` ارسال کنید.

اجرای تست‌های Backend:

```powershell
python -m pytest backend/tests -q
```

---

## نمایی از داشبورد

تصاویر اجرای واقعی داشبورد فارسی و نتایج بکتست در مسیر `docs/screenshots/` قرار می‌گیرند (مثلاً `docs/screenshots/dashboard-overview.png` و `docs/screenshots/backtest-results.png`).

<!-- پس از افزودن اسکرین‌شات‌های واقعی در docs/screenshots/ خط زیر را فعال کنید:
![داشبورد پژوهشی Adaptive Trader AI](docs/screenshots/dashboard-overview.png)
-->

---

## محدودیت‌های کلیدی و مستندات تکمیلی

- **عدم اثبات سودآوری:** بکتست فاز P2.1 در هر چهار آستانه آزموده‌شده پس از کسر هزینه‌ها زیان خالص داشته است (نرخ برد ۳۲ تا ۳۸ درصد).
- **محدوده برچسب‌گذاری و هزینه:** Barrier Labeling فعلی فقط برای سناریوی BUY است و بکتست OHLC معادل شبیه‌سازی Tick-by-Tick نیست.
- **تأیید انسانی قواعد:** هر ۵۲ قانون موجود در رجیستری `UNAPPROVED` هستند و نباید خودکار فعال شوند.

جزئیات کامل طراحی، خط لوله داده/ML، تنظیمات دقیق نصب، محدودیت‌ها و گزارش‌های ممیزی در اسناد زیر قرار دارند:

- [راهنمای کامل فنی (نسخه تفصیلی)](docs/project-guide.md)
- [معماری سامانه](docs/architecture.md)
- [پروتکل ارزیابی مدل](docs/core-model-evaluation-protocol.md)
- [ممیزی هدف و Label](docs/core-model-target-audit.md)
- [محدودیت‌های فنی](docs/limitations.md)
- [گزارش تست‌ها](docs/testing.md)
- [مشخصات استراتژی‌ها](docs/strategy/strategy_spec.md) و [رجیستری قواعد](docs/strategy/rule_registry.json)
- [حافظه مرجع پروژه](docs/PROJECT_MEMORY.md)

---

## مشارکت در توسعه

ارسال گزارش باگ و Pull Request با رعایت مرزهای ایمنی پروژه (`EXECUTION_MODE=SIGNAL_ONLY` و عدم تأیید خودکار قواعد) آزاد است. راهنمای کامل در [CONTRIBUTING.md](CONTRIBUTING.md) آمده است.

---

## منابع و مجوزهای شخص ثالث

فهرست کتابخانه‌ها و دارایی‌های شخص ثالث در [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md) قرار دارد. دو نکتهٔ مهم:

- داشبورد از فونت [Vazirmatn](https://github.com/rastikerdar/vazirmatn) (مجوز SIL OFL 1.1) از طریق Google Fonts استفاده می‌کند.
- بستهٔ `pymupdf` (و افزونهٔ اختیاری `pymupdf4llm`) تحت مجوز **GNU AGPL-3.0** (یا لایسنس تجاری Artifex) است؛ پیش از استقرار شبکه‌ای یا تجاری شرایط آن را بررسی کنید.

---

## مجوز

این پروژه تحت [مجوز MIT](LICENSE) و «همان‌گونه که هست» بدون هیچ ضمانتی منتشر شده است.
