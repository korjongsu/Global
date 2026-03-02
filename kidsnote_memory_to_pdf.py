#!/usr/bin/env python3
"""Kidsnote 서비스의 추억보기 알림장을 날짜별로 수집하여 하나의 PDF로 병합하는 스크립트.

사용 전:
1) `pip install playwright pypdf`
2) `playwright install chromium`

주의:
- Kidsnote UI 변경에 따라 selector 수정이 필요할 수 있습니다.
- 본 스크립트는 개인 계정의 합법적/정상 접근 범위 내에서만 사용하세요.
"""

from __future__ import annotations

import argparse
import asyncio
import dataclasses
import datetime as dt
from pathlib import Path
from typing import Iterable, List

from pypdf import PdfMerger
from playwright.async_api import BrowserContext, Page, async_playwright


@dataclasses.dataclass(frozen=True)
class Selectors:
    """서비스 UI에 맞춰 필요한 셀렉터를 모아둡니다."""

    login_id_input: str = "input[type='email'], input[name='email'], input[name='id']"
    login_pw_input: str = "input[type='password']"
    login_button: str = "button:has-text('로그인'), button[type='submit']"

    memory_menu: str = "a:has-text('추억보기'), button:has-text('추억보기')"
    date_filter_button: str = "button:has-text('기간'), button:has-text('날짜')"
    start_date_input: str = "input[name='startDate'], input[placeholder*='시작']"
    end_date_input: str = "input[name='endDate'], input[placeholder*='종료']"
    apply_date_button: str = "button:has-text('적용'), button:has-text('확인')"

    day_card: str = "[data-testid='memory-item'], .memory-item, article"
    day_date_text: str = "time, .date, [data-testid='memory-date']"

    notice_link: str = "a:has-text('알림장'), button:has-text('알림장')"


async def login(page: Page, login_url: str, user_id: str, password: str, selectors: Selectors) -> None:
    await page.goto(login_url, wait_until="domcontentloaded")
    await page.locator(selectors.login_id_input).first.fill(user_id)
    await page.locator(selectors.login_pw_input).first.fill(password)
    await page.locator(selectors.login_button).first.click()
    await page.wait_for_load_state("networkidle")


async def open_memory_and_set_date(page: Page, start_date: str, end_date: str, selectors: Selectors) -> None:
    await page.locator(selectors.memory_menu).first.click()
    await page.wait_for_load_state("networkidle")

    await page.locator(selectors.date_filter_button).first.click()
    await page.locator(selectors.start_date_input).first.fill(start_date)
    await page.locator(selectors.end_date_input).first.fill(end_date)
    await page.locator(selectors.apply_date_button).first.click()
    await page.wait_for_load_state("networkidle")


async def export_day_notice_pdfs(
    context: BrowserContext,
    page: Page,
    output_dir: Path,
    selectors: Selectors,
) -> List[Path]:
    output_dir.mkdir(parents=True, exist_ok=True)

    cards = page.locator(selectors.day_card)
    count = await cards.count()
    pdfs: List[Path] = []

    for i in range(count):
        card = cards.nth(i)
        date_text = (await card.locator(selectors.day_date_text).first.text_content()) or f"day_{i+1}"
        safe_date = "".join(ch for ch in date_text if ch.isalnum() or ch in "-_ .").strip().replace(" ", "_")
        if not safe_date:
            safe_date = f"day_{i+1}"

        await card.scroll_into_view_if_needed()
        await card.locator(selectors.notice_link).first.click()
        await page.wait_for_load_state("networkidle")

        single_pdf = output_dir / f"{i+1:03d}_{safe_date}.pdf"
        await page.pdf(path=str(single_pdf), print_background=True, format="A4")
        pdfs.append(single_pdf)

        await page.go_back(wait_until="networkidle")

    return pdfs


def merge_pdfs(pdf_paths: Iterable[Path], output_file: Path) -> None:
    merger = PdfMerger()
    for path in pdf_paths:
        merger.append(str(path))
    output_file.parent.mkdir(parents=True, exist_ok=True)
    merger.write(str(output_file))
    merger.close()


def valid_date(value: str) -> str:
    try:
        dt.datetime.strptime(value, "%Y-%m-%d")
    except ValueError as exc:
        raise argparse.ArgumentTypeError("날짜 형식은 YYYY-MM-DD 이어야 합니다.") from exc
    return value


async def run(args: argparse.Namespace) -> None:
    selectors = Selectors()

    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=not args.headed)
        context = await browser.new_context(locale="ko-KR")
        page = await context.new_page()

        try:
            await login(page, args.login_url, args.user_id, args.password, selectors)
            await open_memory_and_set_date(page, args.start_date, args.end_date, selectors)

            tmp_dir = Path(args.tmp_dir)
            day_pdfs = await export_day_notice_pdfs(context, page, tmp_dir, selectors)
            if not day_pdfs:
                raise RuntimeError("선택한 날짜 범위에서 알림장을 찾지 못했습니다.")

            merge_pdfs(day_pdfs, Path(args.output_pdf))
            print(f"완료: {len(day_pdfs)}개 알림장을 '{args.output_pdf}'로 병합했습니다.")
        finally:
            await context.close()
            await browser.close()


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Kidsnote 추억보기 알림장 PDF 통합 도구")
    parser.add_argument("--login-url", default="https://www.kidsnote.com/service", help="로그인 URL")
    parser.add_argument("--user-id", required=True, help="Kidsnote 로그인 ID")
    parser.add_argument("--password", required=True, help="Kidsnote 로그인 비밀번호")
    parser.add_argument("--start-date", required=True, type=valid_date, help="시작 날짜(YYYY-MM-DD)")
    parser.add_argument("--end-date", required=True, type=valid_date, help="종료 날짜(YYYY-MM-DD)")
    parser.add_argument("--output-pdf", default="kidsnote_notices_merged.pdf", help="최종 통합 PDF 경로")
    parser.add_argument("--tmp-dir", default=".tmp/kidsnote_pdfs", help="일자별 PDF 임시 저장 폴더")
    parser.add_argument("--headed", action="store_true", help="브라우저를 화면에 표시하여 실행")
    return parser


if __name__ == "__main__":
    parser = build_parser()
    asyncio.run(run(parser.parse_args()))
