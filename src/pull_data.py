import csv
import json
import re
import time
from datetime import datetime, timezone
from urllib.parse import quote

import pandas as pd
import requests

import config as cfg

REQUEST_LOG = cfg.REPORTS / "request_log.csv"


def log_request(source: str, url: str, status: int | str, rows: int | str, note: str = "") -> None:
    cfg.REPORTS.mkdir(parents=True, exist_ok=True)
    is_new = not REQUEST_LOG.exists()
    with REQUEST_LOG.open("a", encoding="utf-8", newline="") as handle:
        writer = csv.writer(handle)
        if is_new:
            writer.writerow(["timestamp_utc", "source", "url", "status", "rows", "note"])
        writer.writerow(
            [datetime.now(timezone.utc).isoformat(), source, url, status, rows, note]
        )


def statsgh_url(dataset: str, fmt: str = "csv") -> str:
    encoded_dataset = quote(dataset, safe="")
    url = f"{cfg.STATSGH_BASE}{encoded_dataset}"
    if fmt:
        url = f"{url}?format={quote(fmt, safe='')}"
    return url


def make_session() -> requests.Session:
    session = requests.Session()
    session.headers.update({"User-Agent": cfg.USER_AGENT})
    return session


def pull_statsgh_dataset(name: str, dataset: str) -> pd.DataFrame:
    url = statsgh_url(dataset)
    session = make_session()
    response = session.get(url, timeout=cfg.REQUEST_TIMEOUT)
    response.raise_for_status()
    destination = cfg.DATA_RAW / f"{name}.csv"
    destination.write_text(response.text, encoding="utf-8")
    frame = pd.read_csv(destination)
    log_request("statsgh", url, response.status_code, len(frame), name)
    print(f"[ok] {name}: {len(frame)} rows, {len(frame.columns)} columns -> {destination}")
    return frame


def pull_cpi_monthly_tracker() -> pd.DataFrame:
    session = make_session()
    response = session.get(cfg.STATSGH_CPI_TRACKER, timeout=cfg.REQUEST_TIMEOUT)
    response.raise_for_status()
    page_path = cfg.DATA_RAW / "statsgh_cpi_tracker.html"
    page_path.write_text(response.text, encoding="utf-8")
    log_request(
        "statsgh_cpi_tracker",
        cfg.STATSGH_CPI_TRACKER,
        response.status_code,
        "page",
        "tracker HTML",
    )

    text = response.text.encode("utf-8").decode("unicode_escape", errors="ignore")
    pattern = re.compile(
        r'"series_key":"([^"]+)","period":"([^"]+)","value":([0-9.\-]+)'
    )
    records = []
    for series_key, period, value in pattern.findall(text):
        if series_key not in {"imf_cpi_m", "gss_cpi_m"}:
            continue
        if series_key == "gss_cpi_m":
            source = "Ghana Statistical Service"
            source_url = "https://statsghana.gov.gh/highlights/inflation-rate"
        else:
            source = "IMF CPI dataset (Ghana Statistical Service index)"
            source_url = "https://data.imf.org/en/datasets/IMF.STA:CPI"
        records.append(
            {
                "series_key": series_key,
                "period": period[:10],
                "value": float(value),
                "unit": "%",
                "source": source,
                "source_url": source_url,
            }
        )

    frame = pd.DataFrame(records).drop_duplicates()
    frame = frame.sort_values(["series_key", "period"]).reset_index(drop=True)
    destination = cfg.DATA_RAW / "cpi_monthly_statsgh_tracker.csv"
    frame.to_csv(destination, index=False)
    log_request(
        "statsgh_cpi_tracker",
        cfg.STATSGH_CPI_TRACKER,
        response.status_code,
        len(frame),
        "extracted monthly CPI rows",
    )
    print(
        f"[ok] cpi_monthly_statsgh_tracker: {len(frame)} rows -> {destination} "
        f"(source page saved to {page_path})"
    )
    return frame


def _bog_ajax_columns(date_filter: str, pair: str) -> list[tuple[str, str]]:
    columns = [
        ("dt_date", date_filter),
        ("ds_currency", ""),
        ("cd_currency_pair", pair),
        ("vl_bid", ""),
        ("vl_offer", ""),
        ("vl_mid", ""),
    ]
    payload = []
    for index, (name, search_value) in enumerate(columns):
        payload.extend(
            [
                (f"columns[{index}][data]", name),
                (f"columns[{index}][name]", name),
                (f"columns[{index}][searchable]", "true"),
                (f"columns[{index}][orderable]", "true"),
                (f"columns[{index}][search][value]", search_value),
                (f"columns[{index}][search][regex]", "false"),
            ]
        )
    return payload


def pull_bog_fx() -> pd.DataFrame:
    session = make_session()
    page = session.get(cfg.BOG_HISTORICAL_FX_PAGE, timeout=cfg.BOG_TIMEOUT)
    page.raise_for_status()
    page_path = cfg.DATA_RAW / "bog_historical_fx_page.html"
    page_path.write_text(page.text, encoding="utf-8")
    log_request(
        "bog_historical_fx",
        cfg.BOG_HISTORICAL_FX_PAGE,
        page.status_code,
        "page",
        "nonce source page",
    )

    nonce_match = re.search(
        r'name="wdtNonceFrontendServerSide_%d"\s+value="([^"]+)"' % cfg.BOG_FX_TABLE_ID,
        page.text,
    )
    if not nonce_match:
        raise RuntimeError("Could not find the BoG wpDataTables nonce on the page")
    nonce = nonce_match.group(1)

    date_filter = "01 Jan 2021 - 31 Dec 2025"
    payload = [
        ("draw", "1"),
        ("start", "0"),
        ("length", "5000"),
        ("wdtNonce", nonce),
        ("order[0][column]", "0"),
        ("order[0][dir]", "asc"),
        ("search[value]", ""),
        ("search[regex]", "false"),
    ]
    payload.extend(_bog_ajax_columns(date_filter, cfg.BOG_FX_PAIR))

    url = f"{cfg.BOG_AJAX_URL}?action=get_wdtable&table_id={cfg.BOG_FX_TABLE_ID}"
    response = session.post(url, data=payload, timeout=cfg.BOG_TIMEOUT)
    response.raise_for_status()
    json_path = cfg.DATA_RAW / "bog_usdghs_historical.json"
    json_path.write_text(response.text, encoding="utf-8")
    log_request(
        "bog_historical_fx",
        url,
        response.status_code,
        "json",
        f"table_id={cfg.BOG_FX_TABLE_ID}; date={date_filter}; pair={cfg.BOG_FX_PAIR}",
    )

    body = response.json()
    rows = body.get("data", [])
    frame = pd.DataFrame(
        rows, columns=["date", "currency", "pair", "buying", "selling", "mid"]
    )
    frame["date"] = pd.to_datetime(frame["date"], format="%d %b %Y", errors="coerce")
    for column in ("buying", "selling", "mid"):
        frame[column] = pd.to_numeric(
            frame[column].astype(str).str.replace(",", "", regex=False),
            errors="coerce",
        )
    frame = frame.dropna(subset=["date"]).sort_values("date").reset_index(drop=True)

    csv_path = cfg.DATA_RAW / "usd_ghs_bog.csv"
    frame.to_csv(csv_path, index=False)
    log_request(
        "bog_historical_fx",
        url,
        response.status_code,
        len(frame),
        "parsed USDGHS CSV",
    )
    print(
        f"[ok] usd_ghs_bog: {len(frame)} rows "
        f"({frame['date'].min().date()} to {frame['date'].max().date()}), "
        f"filtered count reported by server: {body.get('recordsFiltered')} -> {csv_path}"
    )
    return frame


def main() -> None:
    cfg.DATA_RAW.mkdir(parents=True, exist_ok=True)

    tasks = [
        ("policy_rate", lambda: pull_statsgh_dataset("policy_rate", cfg.STATSGH_DATASETS["policy_rate"])),
        ("cpi_inflation_annual", lambda: pull_statsgh_dataset("cpi_inflation_annual", cfg.STATSGH_DATASETS["cpi_inflation_annual"])),
        ("cpi_inflation_monthly_api", lambda: pull_statsgh_dataset("cpi_inflation_monthly_api", cfg.STATSGH_DATASETS["cpi_inflation_monthly"])),
        ("cpi_monthly_statsgh_tracker", pull_cpi_monthly_tracker),
        ("usd_ghs_bog", pull_bog_fx),
    ]

    failures = []
    for name, task in tasks:
        try:
            task()
        except Exception as exc:
            failures.append((name, str(exc)))
            log_request("pull_data", name, "error", "", str(exc))
            print(f"[fail] {name}: {exc}")
        time.sleep(cfg.REQUEST_PAUSE_SECONDS)

    if failures:
        print("\nCompleted with failures:")
        for name, message in failures:
            print(f"  - {name}: {message}")
        raise SystemExit(1)

    print("\nAll core datasets pulled successfully.")


if __name__ == "__main__":
    main()
