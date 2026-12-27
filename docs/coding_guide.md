# คู่มือเขียนโค้ด

ทำตามลำดับ **01 → 02 → 03 → 05 → 04 → 07 → 06 → 08** (09 เป็นบทเสริม ทำหลังสุดหรือข้ามได้) แต่ละข้อมีโค้ดหลัก ตัวเลขไว้เช็ก และส่วนที่ต้องเขียนเอง ถ้ายังไม่เข้าใจว่าทำไปทำไม อ่าน [CrisisMaii_detailed_guide.pdf](CrisisMaii_detailed_guide.pdf) ก่อน

**กติกา 4 ข้อ**

1. รัน cell แรกของ notebook ก่อนเสมอ จะได้ `config`, `weights`, `VALUE`, `load()`, `save()` และไฟล์ที่ต้องใช้มาให้เลย
2. ค่าสมมติทุกตัวอยู่ใน `src/config.py` อย่าพิมพ์ตัวเลขซ้ำใน notebook
3. ในโค้ดใช้หน่วย**บาท** ตอนแสดงผลค่อยหารด้วย `1e6`
4. กำไรเป็นบวก ขาดทุนเป็นลบ แต่ VaR กับ ES เก็บเป็น**เลขบวก**

ตัวเลขเช็กใช้ข้อมูลถึง 24 ธ.ค. 2026 (`config.END_DATE`) ถ้าต่างกันที่ทศนิยมท้ายๆ ไม่เป็นไร เพราะ Yahoo ปรับราคาย้อนหลังได้

---

## 01 Data

**1. โหลดราคา** `auto_adjust=True` คือปรับปันผลให้แล้ว ส่วน `threads=False` คือโหลดทีละตัว ถ้าโหลดพร้อมกันบางตัวอาจหลุดไปเงียบๆ ค่าเงินเอาบาทต่อยูโร หารด้วยดอลลาร์ต่อยูโร

```python
import yfinance as yf

names = {ticker: asset for asset, ticker in config.TICKERS.items()}
prices = yf.download(list(names), start=config.START_DATE, end=config.END_DATE, auto_adjust=True, threads=False)["Close"]
prices = prices.rename(columns=names)[list(config.TICKERS)]
assert prices.count().min() > 4000, "โหลดไม่ครบ ลองรันใหม่"


def ecb(currency):
    url = f"https://data-api.ecb.europa.eu/service/data/EXR/D.{currency}.EUR.SP00.A?startPeriod=2007-12-01&format=csvdata"
    return pd.read_csv(url, index_col="TIME_PERIOD", parse_dates=True)["OBS_VALUE"]


usd_thb = (ecb("THB") / ecb("USD")).rename("usd_thb")
raw = prices.join(usd_thb)
raw.to_csv(config.RAW_DIR / "prices.csv")
```

**2. ตรวจ** ดูจำนวนวัน วันแรก และเทียบค่าเงินสองแหล่ง

```python
coverage = pd.DataFrame({"days": raw.count(), "first": raw.apply(pd.Series.first_valid_index)})

yahoo_fx = yf.download(config.FX_TICKER, start=config.START_DATE, end=config.END_DATE, threads=False)["Close"].squeeze()
both = pd.DataFrame({"yahoo": yahoo_fx, "ecb": usd_thb}).dropna()
fx_check = both.pct_change().groupby(both.index.year).std() * np.sqrt(252) * 100  # % ต่อปี
```

**3. จัดวันให้ตรงกัน** เติมวันหยุดด้วยราคาล่าสุด ไม่เกิน 5 วัน

```python
aligned = raw.ffill(limit=5).dropna()
aligned.to_csv(config.PROCESSED_DIR / "prices_aligned.csv")
```

**เช็ก**

- `aligned` มี 4,931 แถว 5 คอลัมน์ ไม่มีช่องว่าง
- `coverage`: หุ้นไทย 4,616 วัน กองทุนสหรัฐ 4,776 วัน ทุกตัวเริ่ม 2 ม.ค. 2008
- `fx_check` ปี 2013: Yahoo 18.1% แต่ ECB 5.9% นี่คือเหตุผลที่ใช้ ECB

**เขียนเอง:** หาวันที่ราคาขยับแรงสุด 5 วันของแต่ละตัว แล้วดูว่าตรงกับเหตุการณ์จริงไหม

---

## 02 Portfolio

**1. ผลตอบแทนเป็นบาท** หุ้นไทยใช้ค่าเดิม ตัวที่เป็นดอลลาร์ต้องคูณค่าเงินด้วย ส่วนเงินดอลลาร์สดไม่มีราคาของตัวเอง จึงใส่ 0

```python
fx_return = aligned["usd_thb"].pct_change()
local = aligned[list(config.TICKERS)].pct_change()
local["usd_cash"] = 0.0
local = local[list(config.WEIGHTS)]

returns = local.copy()
usd = config.USD_ASSETS
returns[usd] = (1 + local[usd]).mul(1 + fx_return, axis=0) - 1

local, returns = local.iloc[1:], returns.iloc[1:]  # วันแรกไม่มีวันก่อนหน้าให้เทียบ
save(local, "returns_local.csv")
save(returns, "returns_thb.csv")
```

**2. กำไรขาดทุนรายวัน**

```python
pnl = returns * weights * VALUE
pnl["total"] = pnl.sum(axis=1)
save(pnl, "portfolio_pnl.csv")
```

**3. ใครแบกความเสี่ยง** ส่วนแบ่งความเสี่ยงของแต่ละตัว = น้ำหนัก × covariance กับพอร์ต ÷ variance ของพอร์ต รวมกันได้ 100% เสมอ

```python
cov = returns.cov()
risk = pd.DataFrame({
    "volatility": returns.std() * np.sqrt(252),
    "weight": weights,
    "risk_share": weights * (cov @ weights) / (weights @ cov @ weights),
})
```

**เช็ก**

- 12 มี.ค. 2020 `total` = −5.85 ล้าน และเป็นวันที่แย่ที่สุดในข้อมูล
- `risk_share`: หุ้นไทย 53%, หุ้นสหรัฐ 37%, พันธบัตร 4%, ทอง 6%, ดอลลาร์ 1%
- ความผันผวนพอร์ต `pnl["total"].std() * np.sqrt(252) / 1e6` ≈ 8.9 ล้านต่อปี

**เขียนเอง:** กราฟแท่งเทียบ `weight` กับ `risk_share` และคิดมือ 1 วันให้ตรงกับโค้ด

---

## 03 VaR Models

**1. Historical**

```python
def hist_var(pnl, level=config.CONFIDENCE):
    cut = pnl.quantile(1 - level)
    return -cut, -pnl[pnl <= cut].mean()  # VaR, ES
```

**2. Parametric** `z` ที่ 99% คือ 2.33

```python
from scipy.stats import norm


def param_var(pnl, level=config.CONFIDENCE):
    z, sigma = norm.ppf(level), pnl.std()
    return z * sigma, sigma * norm.pdf(z) / (1 - level)
```

**3. Monte Carlo** ถ้าใส่ `df` จะเปลี่ยนเป็นแบบหางหนา (Student-t) ตัวคูณ `(df - 2) / df` ทำให้ความผันผวนรวมเท่าเดิม

```python
def mc_var(returns, level=config.CONFIDENCE, n=200_000, df=None, seed=1):
    rng = np.random.default_rng(seed)
    sims = rng.multivariate_normal(np.zeros(returns.shape[1]), returns.cov(), size=n)
    if df:
        sims *= np.sqrt((df - 2) / rng.chisquare(df, size=(n, 1)))
    return hist_var(pd.Series(sims @ weights[returns.columns] * VALUE), level)
```

**4. เทียบกัน แล้วทำทุกวัน** `.shift(1)` สำคัญมาก ถ้าลืม VaR ของวันนี้จะรู้ผลของวันนี้ไปแล้ว

```python
last = returns.tail(config.VAR_WINDOW)
table = pd.DataFrame({
    "historical": hist_var(recent),
    "parametric": param_var(recent),
    "mc_normal": mc_var(last),
    "mc_fat_tail": mc_var(last, df=4),
}, index=["VaR", "ES"]).T / 1e6

rolling = total.rolling(config.VAR_WINDOW)
var = pd.DataFrame({
    "historical": -rolling.quantile(1 - config.CONFIDENCE),
    "parametric": norm.ppf(config.CONFIDENCE) * rolling.std(),
}).shift(1).dropna()
save(var, "var_estimates.csv")
```

**เช็ก**

| ล้านบาท | VaR | ES |
|---|---:|---:|
| historical | 1.51 | 1.76 |
| parametric | 1.16 | 1.33 |
| mc_normal | 1.16 | 1.33 |
| mc_fat_tail | 1.32 | 1.83 |

`var` มี 4,680 แถว และวันที่ 20 ก.พ. 2020 `historical` = 0.69 ล้าน

**เขียนเอง:** histogram ของ `recent` พร้อมเส้น VaR และย้าย `hist_var` กับ `param_var` ไปไว้ใน `src/var.py` แล้วเพิ่ม test นี้

```python
# tests/test_var.py
import pandas as pd
import pytest

from src.var import hist_var


def test_hist_var_by_hand():
    pnl = pd.Series(range(-100, 1))  # -100, -99, ..., 0
    var, es = hist_var(pnl, level=0.99)
    assert var == pytest.approx(99)
    assert es == pytest.approx(99.5)  # เฉลี่ยของ -100 กับ -99
```

---

## 05 Crisis Replay

**1. เดินพอร์ตผ่านวิกฤต** เริ่มจากราคาวันสุดท้าย**ก่อน**วิกฤต แล้วหาวันที่พอร์ตต่ำสุด

```python
index = (1 + returns).cumprod()


def replay(start, end):
    base = index[index.index < start].iloc[-1]
    path = (index.loc[start:end] / base - 1) * weights * VALUE
    low = path.sum(axis=1).idxmin()
    return path, low
```

**2. แยกตามสินทรัพย์**

```python
rows = {}
for name, (start, end) in config.CRISES.items():
    path, low = replay(start, end)
    rows[name] = path.loc[low]
    print(name, low.date(), round(path.sum(axis=1).min() / 1e6, 1))

crisis = pd.DataFrame(rows)
crisis.loc["total"] = crisis.sum()
crisis.to_csv(config.PROCESSED_DIR / "crisis_results.csv")
```

**เช็ก** (ล้านบาท)

| | 2008 | COVID-19 | 2022 |
|---|---:|---:|---:|
| หุ้นไทย | −15.7 | −10.7 | +0.7 |
| หุ้นสหรัฐ | −8.4 | −6.6 | −4.4 |
| พันธบัตร | +0.6 | +1.5 | −1.8 |
| ทอง | −1.0 | −0.4 | +0.6 |
| ดอลลาร์ | +0.1 | +0.2 | +0.3 |
| **รวม** | **−24.5** | **−15.9** | **−4.6** |
| วันที่ต่ำสุด | 27 ต.ค. 2008 | 18 มี.ค. 2020 | 17 มิ.ย. 2022 |

**เขียนเอง:** กราฟ `100 + path.sum(axis=1) / 1e6` ของทั้ง 3 วิกฤต หาวันเดียวที่แย่สุดในแต่ละช่วง และลองเลื่อนวันเริ่มดูว่าผลเปลี่ยนแค่ไหน

---

## 04 Backtest

**1. นับวันที่พลาด**

```python
actual = total.loc[var.index]
breaches = var.lt(-actual, axis=0)  # VaR น้อยกว่าที่เสียจริง
```

**2. ทดสอบ** p ต่ำกว่า 0.05 แปลว่าจำนวนวันที่พลาดผิดปกติ

```python
from scipy.stats import chi2


def kupiec(x, n, p=1 - config.CONFIDENCE):
    rate = x / n  # สูตรนี้ใช้ได้เมื่อ x มากกว่า 0
    lr = -2 * (x * np.log(p / rate) + (n - x) * np.log((1 - p) / (1 - rate)))
    return lr, chi2.sf(lr, 1)


results = pd.DataFrame({
    m: [breaches[m].sum(), len(breaches) * (1 - config.CONFIDENCE), *kupiec(breaches[m].sum(), len(breaches))]
    for m in breaches
}, index=["breaches", "expected", "LR", "p_value"]).T
save(results, "backtest_results.csv")

count_250 = breaches["historical"].rolling(250).sum().dropna()
zones = pd.cut(count_250, [-1, 4, 9, 250], labels=["green", "yellow", "red"]).value_counts(normalize=True)
```

**3. กระจุกกันไหม**

```python
by_year = breaches.groupby(breaches.index.year).sum()
covid = breaches.loc["2020-02-20":"2020-03-31"].sum()
```

**เช็ก**

| | พลาด | ควรพลาด | LR | p |
|---|---:|---:|---:|---:|
| historical | 56 | 46.8 | 1.72 | 0.19 |
| parametric | 74 | 46.8 | 13.57 | 0.0002 |

- `zones`: เขียว 75%, เหลือง 20%, แดง 5%
- ช่วงโควิด (`covid`) historical พลาด 9 วัน และทั้งปี 2020 พลาด 10 วัน

**เขียนเอง:** กราฟ `actual` กับเส้น `-var["historical"]` ช่วง ก.ค. 2019 ถึง มิ.ย. 2021 แล้วใส่จุดในวันที่พลาด

---

## 07 Correlation

**1. ปกติเทียบวิกฤต** ใช้รายสัปดาห์เพราะสองตลาดปิดคนละเวลา และใช้ `local` เพราะค่าเงินทำให้ของที่เป็นดอลลาร์ดูขยับพร้อมกันเกินจริง

```python
is_crisis = pd.Series(False, index=local.index)
for name in ["2008 financial crisis", "COVID-19"]:
    start, end = config.CRISES[name]
    is_crisis.loc[start:end] = True

weekly = (1 + local).resample("W-FRI").prod() - 1
crisis_week = is_crisis.resample("W-FRI").sum() > 0
calm, stress = weekly[~crisis_week], weekly[crisis_week]

pairs = [("thai_equity", "us_equity"), ("us_equity", "us_bond"), ("thai_equity", "us_bond")]
corr = pd.DataFrame({f"{a} / {b}": [calm[a].corr(calm[b]), stress[a].corr(stress[b])] for a, b in pairs},
                    index=["calm", "crisis"]).T
```

**2. ต่างจริงหรือบังเอิญ** สุ่มข้อมูลซ้ำ 2,000 รอบ ถ้าช่วงที่ได้คร่อม 0 แปลว่ายังสรุปไม่ได้

```python
def boot_diff(a, b, n=2000, seed=1):
    rng = np.random.default_rng(seed)

    def one(df):
        x = df[[a, b]].to_numpy()
        return np.corrcoef(x[rng.integers(0, len(x), len(x))].T)[0, 1]

    return np.percentile([one(stress) - one(calm) for _ in range(n)], [2.5, 97.5])


corr[["low", "high"]] = [boot_diff(a, b) for a, b in pairs]
save(corr, "correlation_results.csv")
```

**3. คิดเป็นเงิน** ให้ความผันผวนเท่าเดิม เปลี่ยนแค่ correlation

```python
vol = returns.std()


def var_with_corr(days):
    cov = returns[days].corr() * np.outer(vol, vol)
    return 2.326 * np.sqrt(weights @ cov @ weights) * VALUE


cost = var_with_corr(is_crisis) - var_with_corr(~is_crisis)
```

**เช็ก**

| | ปกติ | วิกฤต | ช่วง 95% ของความต่าง |
|---|---:|---:|---:|
| หุ้นไทย / หุ้นสหรัฐ | 0.39 | 0.55 | −0.25 ถึง 0.45 |
| หุ้นสหรัฐ / พันธบัตร | −0.24 | 0.06 | −0.35 ถึง 0.78 |
| หุ้นไทย / พันธบัตร | −0.09 | 0.38 | −0.32 ถึง 0.83 |

- ทุกช่วงคร่อม 0 จึง**ยังสรุปไม่ได้**ว่าความสัมพันธ์เปลี่ยนจริง เพราะช่วงวิกฤตมีแค่ 19 สัปดาห์ เขียนตามนี้ตรงๆ ได้เลย
- `cost` ≈ 0.09 ล้าน ถ้าความผันผวนเท่าเดิม correlation ที่เปลี่ยนไปแทบไม่กระทบ VaR

**เขียนเอง:** กราฟ correlation แบบ rolling 52 สัปดาห์ของหุ้นไทยกับหุ้นสหรัฐ

---

## 06 Custom Scenarios

**1. ใส่ shock** `fx` ติดลบแปลว่าดอลลาร์อ่อน หรือบาทแข็ง

```python
def scenario(moves, fx, scale=1.0):
    change = pd.Series(moves).reindex(weights.index, fill_value=0.0) * scale
    usd = config.USD_ASSETS
    change[usd] = (1 + change[usd]) * (1 + fx * scale) - 1
    return change * weights * VALUE


strong_baht = dict(moves={"thai_equity": -0.20, "us_equity": -0.20, "us_bond": 0.03, "gold": 0.05}, fx=-0.05)
```

**2. วางเทียบกับวิกฤตจริง**

```python
scenarios = crisis.copy()
result = scenario(**strong_baht)
scenarios["Strong baht"] = result
scenarios.loc["total", "Strong baht"] = result.sum()
scenarios.to_csv(config.PROCESSED_DIR / "scenario_results.csv")
```

**3. ถามกลับด้าน** เพิ่มความแรงทีละ 0.05 เท่าจนเสียเกิน 30 ล้าน

```python
scale = next(s for s in np.arange(1, 5, 0.05) if scenario(**strong_baht, scale=s).sum() <= -30e6)
```

**เช็ก**

- สถานการณ์บาทแข็งเสียรวม 13.8 ล้าน (หุ้นไทย 7.0, หุ้นสหรัฐ 6.0)
- `scale` = 2.25 คือหุ้นต้องตก 45% พร้อมดอลลาร์อ่อนลง 11% ถึงจะเสียเกิน 30 ล้าน

**เขียนเอง:** อีก 2 สถานการณ์ของคุณ พร้อมเหตุผลของตัวเลขทุกตัว เช่น เอาจากค่าที่เคยเกิดจริงใน notebook 05

---

## 08 Hedging

**1. ราคา forward** ดอกเบี้ยในตัวอย่างเป็นค่าสมมติ ของจริงต้องหาจาก ธปท. และ FRED

```python
def forward(spot, r_thb, r_usd, years):
    return spot * (1 + r_thb * years) / (1 + r_usd * years)


example = forward(34.00, 0.015, 0.04, 0.25)
```

**2. เทียบสัดส่วนที่ล็อก** ขายดอลลาร์ล่วงหน้าไว้ ถ้าดอลลาร์แข็งขึ้น ฝั่งที่ล็อกจะขาดทุน

```python
usd_value = weights[config.USD_ASSETS].sum() * VALUE
fx = aligned["usd_thb"]
fx_return = fx.pct_change().loc[total.index]
index = (1 + returns).cumprod()

hedge = pd.DataFrame(index=[0.0, 0.5, 1.0])
for h in hedge.index:
    daily = (total - h * usd_value * fx_return).tail(config.VAR_WINDOW)
    hedge.loc[h, "VaR 99%"] = -daily.quantile(1 - config.CONFIDENCE)

for name, (start, end) in config.CRISES.items():
    base = index[index.index < start].iloc[-1]
    path = ((index.loc[start:end] / base - 1) * weights * VALUE).sum(axis=1)
    low = path.idxmin()
    fx_move = fx[low] / fx[fx.index < start].iloc[-1] - 1
    hedge[name] = [-path[low] + h * usd_value * fx_move for h in hedge.index]

hedge.to_csv(config.PROCESSED_DIR / "hedge_results.csv")
```

**3. รายงาน Excel**

```python
sheets = ["var_estimates", "crisis_results", "backtest_results", "correlation_results", "scenario_results", "hedge_results"]
with pd.ExcelWriter(config.OUTPUT_DIR / "risk_report.xlsx") as book:
    for sheet in sheets:
        pd.read_csv(config.PROCESSED_DIR / f"{sheet}.csv", index_col=0).to_excel(book, sheet_name=sheet)
```

**เช็ก** (ล้านบาท ยังไม่รวมต้นทุนล็อก)

| ล็อก | VaR 99% | 2008 | COVID-19 | 2022 |
|---|---:|---:|---:|---:|
| 0% | 1.51 | 24.5 | 15.9 | 4.6 |
| 50% | 1.26 | 25.0 | 17.2 | 6.6 |
| 100% | 1.28 | 25.5 | 18.4 | 8.5 |

`example` = 33.79 บาท

**เขียนเอง:** หักต้นทุนล็อกจาก `forward()` แล้วเขียนข้อเสนอ 3 บรรทัด: ทำอะไร แลกกับอะไร เสี่ยงอะไร

---

## 09 What If: Bitcoin (บทเสริม)

**1. เพิ่ม Bitcoin** `join` กับ `aligned` จะเหลือเฉพาะวันที่กองทุนมีราคา เสาร์-อาทิตย์จึงหายไปเอง ส่วน `dropna()` ตัดช่วงก่อน ก.ย. 2014 ที่ยังไม่มีราคา

```python
import yfinance as yf

bitcoin = yf.download(config.BITCOIN_TICKER, start=config.START_DATE, end=config.END_DATE, auto_adjust=True, threads=False)["Close"].squeeze().rename("bitcoin")
bitcoin.to_csv(config.RAW_DIR / "bitcoin.csv")
with_btc = aligned.join(bitcoin).dropna()
```

**2. ปรับสัดส่วน** ตัวอื่นลดลงเท่ากันเป็นเปอร์เซ็นต์ เพื่อให้มีที่ว่างสำหรับ Bitcoin

```python
fx_return = with_btc["usd_thb"].pct_change()
local = with_btc.drop(columns="usd_thb").pct_change()
local["usd_cash"] = 0.0

returns = local.copy()
usd = config.USD_ASSETS + ["bitcoin"]
returns[usd] = (1 + local[usd]).mul(1 + fx_return, axis=0) - 1
returns = returns.iloc[1:]


def mix(share):
    new = weights * (1 - share)
    new["bitcoin"] = share
    return new


mixes = pd.DataFrame({f"{s:.0%}": mix(s) for s in config.BITCOIN_SHARES}).loc[returns.columns]
pnl = returns @ mixes * VALUE
```

**3. ส่วนแบ่งความเสี่ยง** สูตรเดียวกับ 02

```python
cov = returns.cov()
risk = pd.DataFrame({name: w * (cov @ w) / (w @ cov @ w) for name, w in mixes.items()})
```

**4. VaR เทียบกับวิกฤต** ข้ามวิกฤตที่เกิดก่อนมีราคา Bitcoin

```python
results = pd.DataFrame({
    "VaR 99%": -pnl.tail(config.VAR_WINDOW).quantile(1 - config.CONFIDENCE),
    "worst day": -pnl.min(),
})
growth = (1 + returns).cumprod()
for name, (start, end) in config.CRISES.items():
    if pd.Timestamp(start) <= growth.index[0]:
        continue
    base = growth[growth.index < start].iloc[-1]
    path = (growth.loc[start:end] / base - 1) @ mixes * VALUE
    results[name] = -path.min()

results["bitcoin risk share"] = risk.loc["bitcoin"]
save(results, "bitcoin_results.csv")
```

**เช็ก** (ล้านบาท)

| Bitcoin | VaR 99% | วันที่แย่สุด | COVID-19 | 2022 | ส่วนแบ่งความเสี่ยง |
|---|---:|---:|---:|---:|---:|
| 0% | 1.51 | 5.85 | 15.9 | 4.6 | 0% |
| 5% | 1.63 | 7.39 | 17.3 | 7.0 | 20% |
| 10% | 1.62 | 8.92 | 18.7 | 9.4 | 47% |

- `with_btc` มี 3,187 แถว 6 คอลัมน์ เริ่ม 17 ก.ย. 2014
- VaR แทบไม่ขยับ เพราะวันที่แย่สุดใน 250 วันล่าสุด (4 มี.ค. 2026) Bitcoin ขึ้น 5.5% พอดี

**เขียนเอง:** ลองเอาเงินจากทองอย่างเดียวแทนการลดทุกตัว แล้วดูว่าผลเปลี่ยนแค่ไหน

---

## ติดตรงนี้บ่อย

| อาการ | สาเหตุที่น่าจะใช่ |
|---|---|
| `FileNotFoundError` ตอน `load()` | ยังไม่ได้รัน notebook ก่อนหน้า |
| `database is locked` หรือบางคอลัมน์ว่างหมด | ลืม `threads=False` ใน `yf.download` |
| วันที่กลายเป็นข้อความ | อ่าน CSV เองโดยไม่ใส่ `index_col=0, parse_dates=True` |
| VaR ติดลบ | ลืมกลับเครื่องหมายจากขาดทุนเป็นเลขบวก |
| วันที่พลาดน้อยผิดปกติ | ลืม `.shift(1)` |
| ความผันผวนพอร์ตราว 11% ไม่ใช่ 9% | ใช้ค่าเงิน `THB=X` ของ Yahoo แทน ECB |
