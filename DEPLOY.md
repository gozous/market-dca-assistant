# 배포 가이드 — GitHub Free 보안 분리 구조

## 1. 배포 아키텍처

GitHub Free에서는 GitHub Pages를 **공개 저장소**에서만 사용할 수 있습니다. 따라서 전체 소스 저장소를 비공개로 전환하면서 Pages를 유지하려면 원본과 공개 배포물을 분리해야 합니다.

- 비공개 원본: `gozous/market-dca-assistant-source`
- 공개 Pages: `gozous/market-dca-assistant`
- 최종 사이트: `https://gozous.github.io/market-dca-assistant/`
- 임시 검증 저장소: `gozous/market-dca-assistant-pages-staging`

원본 저장소에는 Python 점수 엔진, API, 백테스트, 스크립트, 테스트, 전체 개발 이력과 Actions 설정을 보존합니다. 공개 Pages 저장소에는 다음 파일만 배포합니다.

```text
index.html
.nojekyll
data/latest.json
data/sell_rule_validation.json
data/buy_signal_validation.json
data/rule_recalibration.json
data/history_oos.csv
data/history_oos_runs.csv
```

전체 `docs/data` 폴더를 복사하지 않습니다. 레거시·아카이브 파일과 진단 파일은 공개 배포 대상이 아닙니다.

## 2. 보안 전환

저장소 생성, Pages 설정, 비공개 전환, 토큰 발급 및 최종 검증 순서는 `SECURITY_MIGRATION.md`를 따릅니다.

기존 사이트를 먼저 중단하지 않습니다. 스테이징 사이트에 허용된 파일만 올리고 화면·데이터 연결을 검증한 다음 기존 원본 저장소를 비공개로 전환합니다. 스테이징 검증 전에는 기존 저장소 이름이나 공개 여부를 변경하지 않습니다.

## 3. 자동 갱신과 배포

비공개 원본 저장소의 `.github/workflows/daily-update.yml`이 평일 자동 실행 또는 수동 실행으로 점수를 계산하고 기록을 갱신합니다.

- `FRED_API_KEY`는 비공개 원본 저장소의 Actions Secret으로만 보관합니다.
- 점수 계산과 기록 정합성 검사가 성공한 경우에만 공개 배포를 호출합니다.
- `publish-pages.yml`은 고정된 허용 목록의 파일만 공개 Pages 저장소로 복사합니다.
- 배포 대상이 원본 저장소와 같거나 공개 저장소가 아니면 배포를 중단합니다.
- 배포 토큰은 최종 공개 Pages 저장소 한 곳에만 Contents Read/Write 권한을 부여한 Fine-grained PAT를 사용합니다.

원본 저장소의 Actions 설정:

- Secret: `PAGES_DEPLOY_TOKEN`
- Variable: `PAGES_DEPLOY_REPO=gozous/market-dca-assistant`
- Variable: `PAGES_DEPLOY_ENABLED=true`

`PAGES_DEPLOY_ENABLED`는 스테이징·최종 배포 준비와 검증이 끝나기 전에는 설정하지 않습니다.

## 4. 공개 데이터 경계

GitHub Pages에 배포된 사이트는 인터넷에 공개됩니다. 저장소 URL을 공유하지 않거나 추측하기 어렵게 만드는 것은 접근 통제가 아닙니다.

- HTML·CSS·JavaScript는 방문자 브라우저에 전달되므로 누구나 확인할 수 있습니다.
- 허용 목록의 JSON/CSV 데이터도 누구나 다운로드할 수 있습니다.
- API 키, 비밀번호, 토큰, 개인정보, 사용자별 민감정보를 HTML이나 데이터 파일에 넣지 않습니다.
- 공개 데이터는 시장 지표와 전략 검증에 필요한 정보로 제한합니다.

로그인한 사용자만 사이트를 볼 수 있어야 한다면 GitHub Free의 공개 Pages 구조는 적합하지 않습니다. 인증·접근 통제를 제공하는 별도 호스팅 구조를 선택해야 합니다. 단순히 URL을 비공개로 취급하거나 프록시를 앞에 두는 것만으로 원본 Pages URL까지 보호된다고 가정하지 않습니다.

## 5. 운영 확인

배포 후 다음을 확인합니다.

1. 최종 URL이 HTTPS로 정상 접속되는지 확인합니다.
2. 모든 탭과 데이터 기반 영역이 렌더링되는지 확인합니다.
3. 여섯 데이터 파일 요청이 성공하고 날짜·생성 시각이 최신인지 확인합니다.
4. 공개 Pages 저장소에 허용 목록 외 파일이 없는지 확인합니다.
5. Daily Score Update의 성공 실행 후 공개 사이트 데이터가 갱신되는지 확인합니다.

배포 실패 시 비공개 원본 저장소를 공개로 되돌리지 않습니다. 공개 Pages 저장소의 마지막 정상 배포 커밋을 복구하거나 배포 워크플로를 수정합니다.
