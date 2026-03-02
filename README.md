# Kidsnote 추억보기 알림장 PDF 통합 스크립트

요청하신 흐름(1. 로그인 → 2. 날짜 지정 → 3. PDF 통합 출력)을 자동화한 Python 스크립트입니다.

## 1) 설치

```bash
pip install playwright pypdf
playwright install chromium
```

## 2) 실행

```bash
python kidsnote_memory_to_pdf.py \
  --user-id "YOUR_ID" \
  --password "YOUR_PASSWORD" \
  --start-date 2025-01-01 \
  --end-date 2025-01-31 \
  --output-pdf "output/jan_notices.pdf"
```

브라우저를 보면서 실행하려면 `--headed` 옵션을 추가하세요.

## 동작 방식

1. `https://www.kidsnote.com/service` 접속 후 로그인
2. `추억보기` 화면 이동
3. 시작/종료 날짜 입력 및 적용
4. 날짜별 항목의 `알림장` 진입 후 PDF 저장
5. 저장된 PDF를 하나의 파일로 병합

## 주의사항

- 사이트 UI가 변경되면 셀렉터 수정이 필요할 수 있습니다.
- `kidsnote_memory_to_pdf.py`의 `Selectors` dataclass에서 CSS 셀렉터를 조정하세요.
- 계정 정보는 환경 변수 또는 별도 시크릿 관리 도구를 활용해 안전하게 관리하세요.
